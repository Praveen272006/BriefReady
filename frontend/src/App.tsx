import { useMemo, useState } from "react";
import {
  AlertCircle, ArrowRight, Check, CheckCircle2, ClipboardCheck, Copy,
  Download, FileCheck2, FileText, HelpCircle, Lightbulb, Loader2,
  MessageCircleQuestion, RefreshCw, ShieldCheck, Sparkles,
  TriangleAlert, WandSparkles, Moon, Sun, History, Save, GitCompareArrows, RotateCcw
} from "lucide-react";
import "./App.css";

type Finding = {
  text: string;
  evidence?: string;
  category?: string;
  evidence_verified?: boolean;
  evidence_status?: "verified" | "needs_review";
  evidence_start?: number | null;
  evidence_end?: number | null;
  review_status?: "pending" | "accepted" | "rejected";
  requirement_id?: string;
  evidence_issue?: string;
};
type MissingItem = Finding & { field?: string };
type Question = { text: string; priority: string; reason: string };
type Deliverable = { text: string; status: string };
type Conflict = {
  field: string;
  type: string;
  severity: string;
  evidence: string[];
  text: string;
  impact: string;
  question: string;
};
type ProjectVersion = { id: number; version_number: number; brief: string; snapshot: any; change_note: string; created_at: string };
type Project = { id: string; title: string; original_request: string; approval_status: string; current_version: number; updated_at: string; version_count?: number; versions?: ProjectVersion[] };
type Result = {
  original_request: string;
  project_type?: string;
  project_summary?: string;
  confirmed: Finding[];
  unclear: Finding[];
  missing: MissingItem[];
  deliverables: Deliverable[];
  questions: Question[];
  conflicts?: Conflict[];
  brief: string;
  disclaimer: string;
  evidence_audit?: { total: number; verified: number; needs_review: number; all_verified: boolean };
};

const API_URL = import.meta.env.VITE_API_URL || "http://127.0.0.1:8000";

const sampleRequest =
  "Build an e-commerce website with customer registration, product search, shopping cart, payment gateway and order tracking. Deliver by 20 January.";

export default function App() {
  const [request, setRequest] = useState("");
  const [result, setResult] = useState<Result | null>(null);
  const [brief, setBrief] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [checked, setChecked] = useState<number[]>([]);
  const [copied, setCopied] = useState(false);
  const [theme, setTheme] = useState<"light" | "dark">(() => {
    try {
      return window.localStorage.getItem("briefready-theme") === "dark" ? "dark" : "light";
    } catch {
      return "light";
    }
  });
  const [helpOpen, setHelpOpen] = useState(false);
  const [project, setProject] = useState<Project | null>(null);
  const [projects, setProjects] = useState<Project[]>([]);
  const [historyOpen, setHistoryOpen] = useState(false);
  const [historyMessage, setHistoryMessage] = useState("");
  const [compareVersion, setCompareVersion] = useState<number | null>(null);
  const [savingProject, setSavingProject] = useState(false);

  function toggleTheme() {
    setTheme(current => {
      const next = current === "light" ? "dark" : "light";
      try {
        window.localStorage.setItem("briefready-theme", next);
      } catch {
        // Theme still changes for this session if storage is unavailable.
      }
      return next;
    });
  }

  async function refreshProjects() {
    try {
      const response = await fetch(`${API_URL}/api/projects`);
      if (response.ok) {
        const data = await response.json();
        setProjects(Array.isArray(data.projects) ? data.projects : []);
      }
    } catch { /* History remains available when the API reconnects. */ }
  }

  async function saveBaseline() {
    if (!result || !brief.trim()) return;
    setSavingProject(true); setHistoryMessage("");
    try {
      const title = result.project_type?.trim() || result.project_summary?.slice(0, 70) || "Untitled project";
      const response = await fetch(`${API_URL}/api/projects`, {
        method: "POST", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ title, original_request: result.original_request, brief,
          snapshot: { result, deliverables: result.deliverables, checked } })
      });
      if (!response.ok) throw new Error("Could not save the project baseline.");
      const saved = await response.json(); setProject(saved);
      setHistoryMessage("Project baseline saved as Version 1."); await refreshProjects();
    } catch (e) { setHistoryMessage(e instanceof Error ? e.message : "Save failed."); }
    finally { setSavingProject(false); }
  }

  async function saveVersion(note = "Updated requirements and project brief") {
    if (!project || !result) return;
    setSavingProject(true); setHistoryMessage("");
    try {
      const response = await fetch(`${API_URL}/api/projects/${project.id}/versions`, {
        method: "POST", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ brief, snapshot: { result, deliverables: result.deliverables, checked }, change_note: note })
      });
      if (!response.ok) throw new Error("Could not save this version.");
      const saved = await response.json(); setProject(saved);
      setHistoryMessage(`Saved Version ${saved.current_version}.`); await refreshProjects();
    } catch (e) { setHistoryMessage(e instanceof Error ? e.message : "Save failed."); }
    finally { setSavingProject(false); }
  }

  async function loadProject(projectId: string) {
    try {
      const response = await fetch(`${API_URL}/api/projects/${projectId}`);
      if (!response.ok) throw new Error("Could not load project history.");
      const loaded: Project = await response.json();
      const latest = loaded.versions?.[0];
      if (!latest) throw new Error("No saved version found.");
      setProject(loaded); setBrief(latest.brief);
      if (latest.snapshot?.result) setResult(latest.snapshot.result);
      if (Array.isArray(latest.snapshot?.checked)) setChecked(latest.snapshot.checked);
      setRequest(loaded.original_request); setHistoryOpen(false);
      setHistoryMessage(`Loaded ${loaded.title}, Version ${latest.version_number}.`);
    } catch (e) { setHistoryMessage(e instanceof Error ? e.message : "Load failed."); }
  }

  async function changeApproval(status: string) {
    if (!project) return;
    const response = await fetch(`${API_URL}/api/projects/${project.id}/approval`, {
      method: "PATCH", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ status })
    });
    if (response.ok) { setProject(await response.json()); await refreshProjects(); }
  }

  function restoreVersion(version: ProjectVersion) {
    setBrief(version.brief);
    if (version.snapshot?.result) setResult(version.snapshot.result);
    if (Array.isArray(version.snapshot?.checked)) setChecked(version.snapshot.checked);
    setHistoryMessage(`Restored the content of Version ${version.version_number} in the editor. Save as a new version to preserve this restore.`);
  }

  async function analyze() {
    if (request.trim().length < 10) {
      setError("Add a little more detail. Your request must contain at least 10 characters.");
      return;
    }

    setLoading(true);
    setError("");
    setResult(null);
    setChecked([]);

    try {
      const response = await fetch(`${API_URL}/api/analyze`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ request: request.trim() })
      });

      if (!response.ok) {
        const body = await response.json().catch(() => null);
        throw new Error(body?.detail || "Analysis failed. Please check that the API is running.");
      }

      const raw: any = await response.json();

      // Adapt the Gemini API response to the UI's existing data model.
      // The backend returns requirement/question strings and objects,
      // while this UI renders normalized Finding/Deliverable/Question items.
      const toFinding = (item: any): Finding => {
        if (typeof item === "string") return { text: item };
        return {
          text: item?.requirement ?? item?.text ?? item?.question ?? "",
          evidence: item?.evidence ?? "",
          category: item?.category ?? "",
          evidence_verified: item?.evidence_verified,
          evidence_status: item?.evidence_status,
          evidence_start: item?.evidence_start,
          evidence_end: item?.evidence_end,
          review_status: item?.review_status ?? "pending",
          requirement_id: item?.requirement_id,
          evidence_issue: item?.evidence_issue
        };
      };

      const data: Result = {
        original_request: raw.original_request ?? request.trim(),
        project_type: raw.project_type ?? "",
        project_summary: raw.project_summary ?? "",
        confirmed: (Array.isArray(raw.confirmed) ? raw.confirmed : [])
          .map(toFinding)
          .filter((item: Finding) => item.text.trim().length > 0),
        unclear: (Array.isArray(raw.unclear) ? raw.unclear : [])
          .map(toFinding)
          .filter((item: Finding) => item.text.trim().length > 0),
        missing: (Array.isArray(raw.missing) ? raw.missing : [])
          .map((item: any) => ({
            ...toFinding(item),
            field: typeof item === "object" && item !== null ? item.field ?? "" : ""
          }))
          .filter((item: MissingItem) => item.text.trim().length > 0),
        deliverables: (Array.isArray(raw.deliverables) ? raw.deliverables : [])
          .map((item: any) => ({
            text: typeof item === "string" ? item : item?.text ?? item?.name ?? "",
            status: typeof item === "object" && item !== null
              ? item.status ?? "To be reviewed"
              : "To be reviewed"
          }))
          .filter((item: Deliverable) => item.text.trim().length > 0),
        questions: (Array.isArray(raw.questions) ? raw.questions : [])
          .map((item: any) => ({
            text: typeof item === "string" ? item : item?.question ?? item?.text ?? "",
            priority: typeof item === "object" && item !== null
              ? item.priority ?? "Medium"
              : "Medium",
            reason: typeof item === "object" && item !== null ? item.reason ?? "" : ""
          }))
          .filter((item: Question) => item.text.trim().length > 0),
        conflicts: (Array.isArray(raw.conflicts) ? raw.conflicts : [])
          .map((item: any) => typeof item === "string"
            ? {
                field: "Requirement",
                type: "Potential conflict",
                severity: "Review",
                evidence: [],
                text: item,
                impact: "Unresolved expectations may affect scope or delivery.",
                question: "Please clarify this potential conflict."
              }
            : {
                field: item?.field ?? "Requirement",
                type: item?.type ?? "Potential conflict",
                severity: item?.severity ?? "Review",
                evidence: Array.isArray(item?.evidence) ? item.evidence : [],
                text: item?.text ?? item?.description ?? "",
                impact: item?.impact ?? "Unresolved expectations may affect scope or delivery.",
                question: item?.question ?? "Please clarify this potential conflict."
              })
          .filter((item: Conflict) => item.text.trim().length > 0),
        brief: raw.brief ?? "",
        disclaimer: raw.disclaimer ?? "AI-generated analysis. Review and confirm the findings."
      };

      setResult(data);
      setBrief(data.brief);
      setProject(null); setHistoryMessage("");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Unable to connect to BriefReady. Check your backend.");
    } finally {
      setLoading(false);
    }
  }

  async function copyText(value: string) {
    try {
      await navigator.clipboard.writeText(value);
      setCopied(true);
      window.setTimeout(() => setCopied(false), 1800);
    } catch {
      setError("Clipboard access failed. You can still select and copy the text manually.");
    }
  }

  function downloadBrief() {
    const blob = new Blob([brief], { type: "text/plain;charset=utf-8" });
    const url = URL.createObjectURL(blob);
    const anchor = document.createElement("a");
    anchor.href = url;
    anchor.download = "BriefReady-Project-Brief.txt";
    anchor.click();
    URL.revokeObjectURL(url);
  }

  function reset() {
    setResult(null);
    setBrief("");
    setRequest("");
    setError("");
    setChecked([]);
  }

  const conflicts = result?.conflicts ?? [];
  const completion = useMemo(
    () => result?.deliverables.length
      ? Math.round((checked.length / result.deliverables.length) * 100)
      : 0,
    [checked, result]
  );

  const metrics = result ? [
    { label: "Confirmed", value: result.confirmed.length, icon: CheckCircle2, tone: "mint" },
    { label: "Needs clarity", value: result.unclear.length, icon: AlertCircle, tone: "amber" },
    { label: "Missing decisions", value: result.missing.length, icon: HelpCircle, tone: "rose" },
    { label: "Conflicts", value: conflicts.length, icon: TriangleAlert, tone: "violet" }
  ] : [];

  return (
    <div className="app-shell" data-theme={theme}>
      <header className="topbar">
        <a className="brand" href="#" aria-label="BriefReady home">
          <span className="brand-mark"><FileCheck2 size={21} strokeWidth={2.3} /></span>
          <span>brief<span className="brand-accent">ready</span></span>
        </a>
        <div className="topbar-center"><span className="status-dot" /> REQUIREMENTS WORKSPACE</div>
        <div className="topbar-right">
          <button
            className="theme-toggle"
            type="button"
            onClick={toggleTheme}
            aria-label={`Switch to ${theme === "light" ? "dark" : "light"} theme`}
            title={`Switch to ${theme === "light" ? "dark" : "light"} theme`}
          >
            {theme === "light" ? <Moon size={16} /> : <Sun size={16} />}
            <span>{theme === "light" ? "Dark mode" : "Light mode"}</span>
          </button>
          <span className="session-label"><ShieldCheck size={15} /> Private session</span>
        </div>
      </header>

      <main className="page">
        <div className="history-toolbar">
          <button className="outline-button" onClick={() => { setHistoryOpen(v => !v); refreshProjects(); }}><History size={15} /> Project history</button>
          {project && <span className="history-current">{project.title} · V{project.current_version} · {project.approval_status.replace("_", " ")}</span>}
        </div>
        {historyOpen && <section className="content-panel history-panel">
          <div className="content-heading"><div className="heading-icon blue"><History size={18} /></div><div><h3>Saved projects</h3><p>Open a saved project to review its latest brief and version history.</p></div></div>
          {projects.length === 0 ? <p className="empty-state">No saved projects yet. Analyse a request and save its baseline.</p> : projects.map(item => <button className="history-project-row" key={item.id} onClick={() => loadProject(item.id)}><span><strong>{item.title}</strong><small>{item.version_count} version(s) · {new Date(item.updated_at).toLocaleString()}</small></span><span>Open <ArrowRight size={14} /></span></button>)}
        </section>}
        <section className="hero">
          <div className="hero-copy">
            <div className="eyebrow"><WandSparkles size={14} /> FROM REQUEST TO READY</div>
            <h1>Make every project<br /><span>start with clarity.</span></h1>
            <p>Turn scattered client requests into structured briefs. Find what’s clear, surface what’s missing, and ask better questions before the work begins.</p>
            <div className="hero-points">
              <span><Check size={14} /> Evidence-backed findings</span>
              <span><Check size={14} /> Editable project brief</span>
              <span><Check size={14} /> Client-ready questions</span>
            </div>
          </div>
          <div className="hero-art" aria-hidden="true">
            <div className="art-orbit orbit-one" />
            <div className="art-orbit orbit-two" />
            <div className="art-card art-card-back"><span className="art-line short" /><span className="art-line" /><span className="art-line medium" /></div>
            <div className="art-card art-card-front">
              <div className="art-card-head"><span className="art-file"><FileText size={18} /></span><span className="art-tag">DRAFT BRIEF</span></div>
              <div className="art-title-line" />
              <div className="art-line" /><div className="art-line medium" />
              <div className="art-check"><span><Check size={11} /></span> Requirements captured</div>
              <div className="art-check"><span><Check size={11} /></span> Questions prepared</div>
            </div>
            <div className="art-spark"><Sparkles size={22} /></div>
          </div>
        </section>

        <section className="workspace">
          <div className="section-kicker"><span>01</span> START WITH THE REQUEST</div>
          <div className="input-panel">
            <div className="panel-heading">
              <div>
                <h2>What does the client need?</h2>
                <p>Paste the original request. Keep the wording exactly as you received it.</p>
              </div>
              <div className={`help-wrap ${helpOpen ? "is-open" : ""}`}>
                <button
                  className="input-icon help-trigger"
                  type="button"
                  aria-label="Help: what should I enter?"
                  aria-expanded={helpOpen}
                  aria-describedby="request-help-tooltip"
                  onClick={() => setHelpOpen(open => !open)}
                >
                  <MessageCircleQuestion size={21} />
                </button>
                <span className="help-tooltip" id="request-help-tooltip" role="tooltip">
                  <strong>What should I enter here?</strong>
                  Paste the original project request exactly as the client provided it. Include requested features, deadlines, platforms and other details. BriefReady will identify confirmed requirements, unclear wording and missing decisions.
                </span>
              </div>
            </div>
            <textarea
              className="request-input"
              value={request}
              onChange={e => setRequest(e.target.value)}
              placeholder="Example: Build a modern website quickly for my bakery with five pages and online payments..."
              maxLength={10000}
            />
            <div className="input-bottom">
              <div className="input-meta">
                <span>{request.length.toLocaleString()} / 10,000 characters</span>
                <button className="text-button" onClick={() => setRequest(sampleRequest)}>Use sample request</button>
              </div>
              <button className="analyze-button" onClick={analyze} disabled={loading}>
                {loading ? <><Loader2 className="spin" size={17} /> Analysing request</> : <><Sparkles size={17} /> Analyse request <ArrowRight size={16} /></>}
              </button>
            </div>
            {error && <div className="error-banner"><AlertCircle size={17} /> {error}</div>}
          </div>
        </section>

        {result && (
          <section className="results-section">
            <div className="results-title-row">
              <div>
                <div className="section-kicker"><span>02</span> YOUR ANALYSIS</div>
                <h2 className="results-title">Here’s what we found.</h2>
                <p className="results-subtitle">Review the findings, resolve open questions, then refine your brief.</p>
              </div>
              <button className="reset-button" onClick={reset}><RefreshCw size={15} /> New analysis</button>
            </div>

            <div className="metric-grid">
              {metrics.map(metric => {
                const Icon = metric.icon;
                return <div className="metric-card" key={metric.label}>
                  <span className={`metric-icon ${metric.tone}`}><Icon size={18} /></span>
                  <div><strong>{metric.value}</strong><span>{metric.label}</span></div>
                </div>;
              })}
            </div>

            <div className="source-strip">
              <div className="source-icon"><FileText size={18} /></div>
              <div><span className="mini-label">ORIGINAL CLIENT REQUEST</span><p>“{result.original_request}”</p></div>
            </div>

            <div className="analysis-grid">
              <EvidenceReviewCard
                items={result.confirmed}
                originalRequest={result.original_request}
                audit={result.evidence_audit}
                onApply={() => {
                  const accepted = result.confirmed.filter(item => item.review_status === "accepted");
                  const rejected = result.confirmed.filter(item => item.review_status === "rejected");
                  const section = [
                    "HUMAN-REVIEWED REQUIREMENTS",
                    ...(accepted.length ? accepted.map((item, i) => `${i + 1}. ${item.text} [Evidence: ${item.evidence || "Not supplied"}]`) : ["No requirements have been accepted yet."]),
                    ...(rejected.length ? ["", "REJECTED REQUIREMENTS (excluded from confirmed scope)", ...rejected.map(item => `- ${item.text}`)] : [])
                  ].join("\n");
                  setBrief(current => `${current.split("\n\nHUMAN-REVIEWED REQUIREMENTS")[0]}\n\n${section}`);
                }}
                onChange={(index, patch) => setResult(current => current ? {
                  ...current,
                  confirmed: current.confirmed.map((item, i) => i === index ? { ...item, ...patch } : item)
                } : current)}
              />
              <FindingCard title="Unclear wording" subtitle="Terms that need interpretation" icon={<AlertCircle size={18} />} tone="amber" items={result.unclear} />
              <FindingCard title="Missing decisions" subtitle="Details to agree before work starts" icon={<HelpCircle size={18} />} tone="rose" items={result.missing} />
            </div>

            {conflicts.length > 0 && <section className="content-panel conflict-panel">
              <div className="content-heading"><div className="heading-icon violet"><TriangleAlert size={18} /></div><div><h3>Contradictions to resolve</h3><p>These details appear to conflict in the original request.</p></div></div>
              {conflicts.map((conflict, i) => <div className="conflict-item" key={i}>
                <strong>{conflict.field} · {conflict.severity}</strong><p>{conflict.text}</p>
                <small>Evidence: {conflict.evidence.join(" / ")}</small>
                <p><strong>Potential impact:</strong> {conflict.impact}</p>
                <div className="suggested-question">Suggested client question: {conflict.question}</div>
              </div>)}
            </section>}

            <section className="content-panel brief-panel">
              <div className="content-heading brief-heading">
                <div className="heading-icon blue"><FileText size={18} /></div>
                <div><h3>Your project brief</h3><p>Make changes directly. Your edits stay in this workspace.</p></div>
                <span className="draft-pill">DRAFT · EDITABLE</span>
              </div>
              <textarea className="brief-editor" value={brief} onChange={e => setBrief(e.target.value)} spellCheck />
              <div className="brief-actions">
                <span className="edit-hint"><Lightbulb size={14} /> Review and confirm details before sharing.</span>
                <div>
                  {!project ? <button className="outline-button" onClick={saveBaseline} disabled={savingProject}><Save size={15} /> {savingProject ? "Saving…" : "Save baseline"}</button> : <button className="outline-button" onClick={() => saveVersion()} disabled={savingProject}><Save size={15} /> {savingProject ? "Saving…" : "Save new version"}</button>}
                  <button className="outline-button" onClick={downloadBrief}><Download size={15} /> Download .txt</button>
                  <button className="dark-button" onClick={() => copyText(brief)}>{copied ? <Check size={15} /> : <Copy size={15} />}{copied ? "Copied" : "Copy brief"}</button>
                </div>
              </div>
            </section>
            {historyMessage && <p className="history-message">{historyMessage}</p>}
            {project && <section className="content-panel history-panel">
              <div className="content-heading"><div className="heading-icon violet"><GitCompareArrows size={18} /></div><div><h3>Scope & version management</h3><p>Every saved change creates a new version. Previous versions remain available.</p></div></div>
              <div className="approval-row"><label>Approval status</label><select value={project.approval_status} onChange={e => changeApproval(e.target.value)}><option value="draft">Draft</option><option value="pending_approval">Pending approval</option><option value="approved">Approved</option></select></div>
              <div className="version-list">{(project.versions || []).map(version => <div className="version-row" key={version.id}><div><strong>Version {version.version_number}</strong><small>{version.change_note} · {new Date(version.created_at).toLocaleString()}</small></div><div><button className="text-button" onClick={() => restoreVersion(version)}><RotateCcw size={14} /> Restore</button>{project.versions && project.versions.length > 1 && <button className="text-button" onClick={() => setCompareVersion(compareVersion === version.version_number ? null : version.version_number)}>Compare</button>}</div>{compareVersion === version.version_number && <div className="version-preview">{(() => { const latest = project.versions?.[0]; const diff = diffBriefs(version.brief, latest?.brief || ""); return <><strong>Compared with latest version ({latest?.version_number ?? "—"})</strong><p className="diff-added">+ {diff.added.length} added line(s)</p>{diff.added.map((line, i) => <p className="diff-added" key={`a${i}`}>+ {line}</p>)}<p className="diff-removed">− {diff.removed.length} removed line(s)</p>{diff.removed.map((line, i) => <p className="diff-removed" key={`r${i}`}>− {line}</p>)}{!diff.added.length && !diff.removed.length && <p>No text differences from the latest version.</p>}</>; })()}</div>}</div>)}</div>
            </section>}

            <div className="lower-grid">
              <section className="content-panel checklist-panel">
                <div className="content-heading">
                  <div className="heading-icon mint"><ClipboardCheck size={18} /></div>
                  <div><h3>Deliverables checklist</h3><p>Track what you have reviewed.</p></div>
                </div>
                <div className="progress-row"><span>{checked.length} of {result.deliverables.length} reviewed</span><strong>{completion}%</strong></div>
                <div className="progress-track"><span style={{ width: `${completion}%` }} /></div>
                <div className="checklist">
                  {result.deliverables.map((item, i) => <label className={`check-row ${checked.includes(i) ? "is-checked" : ""}`} key={`${item.text}-${i}`}>
                    <input type="checkbox" checked={checked.includes(i)} onChange={e => setChecked(old => e.target.checked ? [...old, i] : old.filter(x => x !== i))} />
                    <span className="custom-check">{checked.includes(i) && <Check size={12} />}</span>
                    <span className="check-copy"><strong>{item.text}</strong><small>{item.status}</small></span>
                  </label>)}
                </div>
              </section>

              <section className="content-panel questions-panel">
                <div className="content-heading">
                  <div className="heading-icon amber"><MessageCircleQuestion size={18} /></div>
                  <div><h3>Ask your client</h3><p>Questions that close the information gaps.</p></div>
                </div>
                <div className="question-list">
                  {result.questions.map((q, i) => <div className="question-row" key={`${q.text}-${i}`}>
                    <span className={`priority-badge ${q.priority.toLowerCase()}`}>{q.priority}</span>
                    <div><strong>{q.text}</strong><p>{q.reason}</p></div>
                  </div>)}
                  {result.questions.length === 0 && <p className="empty-state">No clarification questions were generated.</p>}
                </div>
                <button className="copy-questions" onClick={() => copyText(result.questions.map((q, i) => `${i + 1}. ${q.text}`).join("\n"))}>
                  <Copy size={15} /> Copy client questions
                </button>
              </section>
            </div>
            <p className="disclaimer"><ShieldCheck size={14} /> {result.disclaimer}</p>
          </section>
        )}

        <footer className="footer"><a className="brand footer-brand" href="#"><span className="brand-mark"><FileCheck2 size={17} /></span><span>brief<span className="brand-accent">ready</span></span></a><span>Clear requirements. Better project starts.</span><span>Built for better collaboration.</span></footer>
      </main>
    </div>
  );
}

function diffBriefs(oldText: string, newText: string) {
  const oldLines = new Set(oldText.split("\n").map(x => x.trim()).filter(Boolean));
  const newLines = new Set(newText.split("\n").map(x => x.trim()).filter(Boolean));
  return {
    added: [...newLines].filter(line => !oldLines.has(line)),
    removed: [...oldLines].filter(line => !newLines.has(line))
  };
}

function EvidenceReviewCard({ items, originalRequest, audit, onApply, onChange }: {
  items: Finding[];
  originalRequest: string;
  audit?: { total: number; verified: number; needs_review: number; all_verified: boolean };
  onApply: () => void;
  onChange: (index: number, patch: Partial<Finding>) => void;
}) {
  const accepted = items.filter(item => item.review_status === "accepted").length;
  return <section className="finding-panel evidence-review-panel">
    <div className="finding-heading">
      <span className="heading-icon mint"><CheckCircle2 size={18} /></span>
      <div><h3>Evidence-linked requirements</h3><p>Verify each requirement against the client's exact words.</p></div>
      <span className="count-badge">{items.length}</span>
    </div>
    <div className="evidence-audit-summary" role="status">
      <strong>{audit?.verified ?? items.filter(item => item.evidence_verified).length} / {audit?.total ?? items.length}</strong>
      <span>have exact source evidence</span>
      <span className="evidence-reviewed-count">{accepted} accepted</span>
    </div>
    <div className="finding-list">
      {items.length === 0 ? <p className="empty-state">No requirements were extracted.</p> : items.map((item, index) => {
        const valid = Boolean(item.evidence_verified);
        const start = item.evidence ? originalRequest.indexOf(item.evidence) : -1;
        const end = start >= 0 ? start + item.evidence!.length : -1;
        const sourceContext = valid && typeof start === "number" && typeof end === "number"
          ? originalRequest.slice(Math.max(0, start - 65), Math.min(originalRequest.length, end + 65))
          : "";
        return <article className="evidence-review-item" key={item.requirement_id ?? `${item.text}-${index}`}>
          <div className="evidence-item-top">
            <span className={`evidence-status ${valid ? "is-verified" : "needs-review"}`}>{valid ? "Exact evidence found" : "Evidence needs review"}</span>
            <span className="evidence-review-state">{item.review_status === "accepted" ? "Accepted" : item.review_status === "rejected" ? "Rejected" : "Awaiting review"}</span>
          </div>
          <label className="evidence-edit-label">Extracted requirement</label>
          <input className="evidence-requirement-input" value={item.text} onChange={event => onChange(index, { text: event.target.value, review_status: "pending" })} />
          <label className="evidence-edit-label">Evidence from original request</label>
          <blockquote className="evidence-quote">{item.evidence ? `“${item.evidence}”` : "No evidence excerpt supplied."}</blockquote>
          {sourceContext && <p className="evidence-context">Source context: …{sourceContext}…</p>}
          {!valid && <p className="evidence-warning">{item.evidence_issue ?? "This evidence does not exactly match the original request. Do not treat it as confirmed until reviewed."}</p>}
          <div className="evidence-review-actions">
            <button type="button" className="evidence-accept-button" onClick={() => onChange(index, { review_status: "accepted" })} disabled={!valid || !item.text.trim()}>Accept requirement</button>
            <button type="button" className="evidence-reject-button" onClick={() => onChange(index, { review_status: "rejected" })}>Reject requirement</button>
          </div>
        </article>;
      })}
    </div>
    <div className="evidence-apply-row">
      <button type="button" className="dark-button" onClick={onApply}>Apply review decisions to project brief</button>
    </div>
  </section>;
}

function FindingCard({ title, subtitle, icon, tone, items }: {
  title: string; subtitle: string; icon: React.ReactNode; tone: string; items: Finding[];
}) {
  return <section className="finding-panel">
    <div className="finding-heading"><span className={`heading-icon ${tone}`}>{icon}</span><div><h3>{title}</h3><p>{subtitle}</p></div><span className="count-badge">{items.length}</span></div>
    <div className="finding-list">
      {items.length === 0 ? <p className="empty-state">Nothing to flag here.</p> : items.map((item, i) => <div className="finding-row" key={`${item.text}-${i}`}>
        <span className={`tiny-bullet ${tone}`} />
        <div><strong>{item.text}</strong>{item.evidence && <small>Evidence: “{item.evidence}”</small>}</div>
      </div>)}
    </div>
  </section>;
}
