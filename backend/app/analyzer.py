import time
import random
import logging
import os
from pathlib import Path
from typing import List

from dotenv import load_dotenv
from google import genai
from google.genai import types, errors
from pydantic import BaseModel, Field

from app.evidence import verify_evidence
from app.conflicts import retain_evidence_backed_conflicts

# =====================================================
# CONFIGURATION
# =====================================================

BASE_DIR = Path(__file__).resolve().parents[1]
load_dotenv(BASE_DIR / ".env", override=True)

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("briefready")

API_KEY = os.getenv("GEMINI_API_KEY")

PRIMARY_MODEL = os.getenv(
    "GEMINI_MODEL",
    "gemini-3.5-flash-lite"
)

FALLBACK_MODEL = os.getenv(
    "GEMINI_FALLBACK_MODEL",
    "gemini-3.8-flash"
)

client = genai.Client(api_key=API_KEY) if API_KEY else None


# =====================================================
# RESPONSE SCHEMAS
# =====================================================

class Requirement(BaseModel):
    category: str = Field(
        description="feature, user_role, platform, security, "
                    "payment, integration, deadline, constraint, "
                    "performance, reporting, data or design."
    )
    requirement: str = Field(
        description="One specific, independently testable requirement."
    )
    evidence: str = Field(
        description="The shortest exact continuous excerpt supporting "
                    "this requirement. Copy it from the original request."
    )


class ClarificationQuestion(BaseModel):
    question: str
    priority: str = Field(
        description="Priority must be exactly High, Medium or Low."
    )
    reason: str


class RequirementConflict(BaseModel):
    field: str = Field(description="The requirement area affected, such as payment, platform, access or deadline.")
    type: str = Field(description="The nature of the contradiction, such as mutually exclusive constraints.")
    severity: str = Field(description="High, Medium or Low based on likely scope, cost, security or delivery impact.")
    evidence: List[str] = Field(description="At least two short, exact excerpts from different parts of the original request that conflict.")
    text: str = Field(description="Explain the two incompatible expectations and why they cannot both be satisfied as written.")
    impact: str = Field(description="Concrete consequence if the conflict is not clarified.")
    question: str = Field(description="A neutral, specific question that asks the client to choose or clarify.")


class BriefReadyAnalysis(BaseModel):
    project_type: str
    project_summary: str
    confirmed: List[Requirement]
    unclear: List[str]
    missing: List[str]
    deliverables: List[str]
    questions: List[ClarificationQuestion]
    conflicts: List[RequirementConflict]
    brief: str


# =====================================================
# ANALYSIS INSTRUCTIONS
# =====================================================

SYSTEM_INSTRUCTIONS = """
You are BriefReady, a professional software requirements analyst.

Convert the client's complete informal request into a precise,
evidence-based software project analysis.

GENERAL RULES:
- Understand the entire request before extracting requirements.
- Use semantic reasoning, not hardcoded keyword matching.
- Do not invent features, roles, platforms or constraints.
- Preserve the client's intended meaning.
- Do not silently assume unspecified functionality.

1. ATOMIC REQUIREMENTS

Extract one requirement per item.

For example, if a client says:
"Students can register, log in and submit assignments."

Extract:
- Student registration.
- Student login.
- Assignment submission by students.

Do not combine independent actions.

2. USER ROLES

Identify each distinct user role separately.

Do not generate generic requirements such as:
"Patients can use the system"
or
"Teachers can use the system"

when their actual permissions are already listed.

Instead, extract the actual permissions of each role.

3. FEATURES

Extract every independently meaningful feature.

Do not merge:
- Product browsing and product search.
- UPI and credit card payments.
- Patient registration and appointment booking.
- Prescription management and treatment record updates.

4. PLATFORMS

Extract each platform independently.

For example:
- Web application.
- Android application.
- iOS application.

For each platform, provide the shortest exact phrase
that supports it.

A shared evidence phrase is allowed when one sentence
mentions multiple platforms.

5. EVIDENCE PRECISION

Every confirmed item must have evidence copied exactly
from the original client request.

Prefer the shortest continuous phrase that proves
the requirement.

Example:
Requirement: Student registration.
Evidence: "Students can register"

Do not copy the entire paragraph when a short phrase
is sufficient.

Never fabricate evidence.

6. UNCLEAR REQUIREMENTS

Only include genuinely ambiguous statements or decisions.

Do not list a detail as unclear merely because it is
not specified. Put unspecified decisions under missing.

7. MISSING DECISIONS

Identify important missing decisions relevant to this
specific project.

Consider:
- Target users and user scale.
- Budget.
- Acceptance criteria.
- Security and privacy requirements.
- Integrations.
- Data ownership.
- Deployment.
- Maintenance.
- Performance and accessibility.

Only include items that are genuinely unspecified
and relevant to the project.

Avoid repeating the same missing decision in different words.
Do not automatically include every possible item.

8. CLARIFICATION QUESTIONS

Generate up to 6 high-value questions.

Each question must:
- Address a real ambiguity or missing decision.
- Be specific to this project.
- Avoid repeating another question.
- Explain why the answer matters.
- Include priority exactly as High, Medium or Low.
- Sort questions from High to Medium to Low priority.

Use High for decisions that block scope, security, architecture
or delivery; Medium for important planning choices; Low for
useful details that do not block initial planning.

Prioritize decisions that affect scope, cost, security,
architecture and delivery.

9. CONTRADICTION AND CONFLICT ANALYSIS

Compare requirements against one another, not just against a keyword list.
Identify only genuine incompatibilities or constraints that cannot all be met
as written. Distinguish a true contradiction from a detail that is merely missing.
For every conflict return:
- field: the affected requirement area
- type: conflict category
- severity: High, Medium or Low based on impact
- evidence: at least TWO short, exact excerpts copied from different parts of the original request; each excerpt must be an exact substring
- text: explain the incompatible expectations
- impact: concrete delivery, cost, security or scope consequence if unresolved
- question: a neutral client question that resolves the choice
Do not report a conflict unless both sides are supported by exact source evidence.
If no genuine contradiction exists, return an empty conflicts array.

10. DELIVERABLES

List practical high-level deliverables supported by
the confirmed project scope.

Do not invent unrelated deliverables.

11. PROJECT BRIEF

Write a professional, readable brief containing:
- Project overview.
- User roles and their responsibilities.
- Functional scope.
- Platforms and constraints.
- Important unresolved decisions.

Do not turn assumptions into confirmed facts.

Return only structured data matching the supplied schema.
"""


# =====================================================
# HELPERS
# =====================================================

def remove_duplicates(items):
    result = []
    seen = set()

    for item in items:
        key = str(item).strip().casefold()

        if key and key not in seen:
            seen.add(key)
            result.append(item)

    return result


def detect_vague_terms(request: str) -> List[str]:
    """Add explicit clarification items for subjective or unbounded wording.

    These checks supplement Gemini's semantic analysis; they do not create
    confirmed requirements or infer functionality.
    """
    vague_patterns = {
        "modern": "The term 'modern' is subjective. Clarify the desired visual style, examples, or design standards.",
        "quickly": "The term 'quickly' does not define a measurable delivery date. Clarify the required deadline or timeline.",
        "fast": "The term 'fast' is not measurable. Clarify the expected response time or performance target.",
        "user-friendly": "The term 'user-friendly' is subjective. Clarify the usability expectations or accessibility standards.",
        "easy to use": "The phrase 'easy to use' is subjective. Clarify the key usability expectations and target users.",
        "attractive": "The term 'attractive' is subjective. Clarify the preferred visual style or provide design references.",
        "secure": "The term 'secure' is broad. Clarify required security controls, authentication, and data-protection expectations.",
        "scalable": "The term 'scalable' is unbounded. Clarify expected users, traffic, data volume, or growth targets.",
        "affordable": "The term 'affordable' has no defined budget. Clarify the project budget or cost limit.",
        "high quality": "The phrase 'high quality' is subjective. Clarify measurable quality or acceptance criteria.",
    }
    lowered = request.casefold()
    return [description for term, description in vague_patterns.items() if term in lowered]


def normalize_analysis(data):
    for field in [
        "unclear",
        "missing",
        "deliverables",
        "conflicts"
    ]:
        data[field] = remove_duplicates(data.get(field, []))

    # Remove generic role statements when the same role
    # already has specific permissions extracted.
    generic_phrases = [
        "can use the system",
        "can access the system",
        "use the system"
    ]

    role_specific = [
        item["requirement"].casefold()
        for item in data["confirmed"]
        if item["category"].casefold() != "user_role"
    ]

    filtered = []

    for item in data["confirmed"]:
        requirement = item["requirement"].casefold()

        is_generic = any(
            phrase in requirement for phrase in generic_phrases
        )

        if is_generic:
            role_name = requirement.split()[0] if requirement else ""

            if any(role_name in specific for specific in role_specific):
                continue

        filtered.append(item)

    data["confirmed"] = filtered

    # Normalize and consistently order clarification priorities.
    priority_rank = {"High": 0, "Medium": 1, "Low": 2}
    for question in data.get("questions", []):
        priority = str(question.get("priority", "Medium")).title()
        question["priority"] = (
            priority if priority in priority_rank else "Medium"
        )
    data["questions"] = sorted(
        data.get("questions", []),
        key=lambda question: priority_rank[question["priority"]]
    )

    return data


# =====================================================
# GEMINI MODEL EXECUTION WITH FALLBACK
# =====================================================


def generate_analysis(prompt):

    if client is None:
        raise RuntimeError(
            "GEMINI_API_KEY is missing. Check backend/.env."
        )

    models = list(dict.fromkeys([
        PRIMARY_MODEL,
        FALLBACK_MODEL
    ]))

    last_error = None

    for model_name in models:

        # Retry temporary service errors with increasing delays.
        for attempt in range(3):

            try:
                logger.info(
                    "Trying %s (attempt %d/3)",
                    model_name,
                    attempt + 1
                )

                response = client.models.generate_content(
                    model=model_name,
                    contents=prompt,
                    config=types.GenerateContentConfig(
                        response_mime_type="application/json",
                        response_schema=BriefReadyAnalysis,
                        temperature=0.2
                    )
                )

                if not response.text:
                    raise RuntimeError(
                        "Gemini returned an empty response."
                    )

                logger.info(
                    "Analysis succeeded using %s",
                    model_name
                )

                return response.text

            except errors.APIError as exc:

                last_error = exc

                logger.warning(
                    "%s returned HTTP %s",
                    model_name,
                    exc.code
                )

                if exc.code not in (429, 500, 502, 503, 504):
                    raise

                if attempt < 2:
                    delay = (2 ** attempt) + random.uniform(0, 1)

                    logger.warning(
                        "Retrying after %.1f seconds",
                        delay
                    )

                    time.sleep(delay)

    raise RuntimeError(
        f"Gemini service unavailable after retries: {last_error}"
    )


# =====================================================
# MAIN ANALYZER
# =====================================================

def analyze_request(request: str) -> dict:

    request = request.strip()

    if len(request) < 10:
        raise ValueError(
            "Please enter a project request of at least 10 characters."
        )

    if client is None:
        raise RuntimeError(
            f"GEMINI_API_KEY is missing. Expected file: {BASE_DIR / '.env'}"
        )

    prompt = f"""
{SYSTEM_INSTRUCTIONS}

Analyze the complete client request below.

Read every sentence carefully. Extract all distinct
requirements, roles, platforms and constraints.

ORIGINAL CLIENT REQUEST:
--------------------------------
{request}
--------------------------------

Return the complete structured analysis.
"""

    try:
        logger.info("Starting BriefReady analysis")

        output = generate_analysis(prompt)

        result = BriefReadyAnalysis.model_validate_json(output)

        data = result.model_dump()

        # Keep commonly used subjective/unbounded wording visible even when
        # the language model omits it from the structured unclear list.
        data.setdefault("unclear", [])
        data["unclear"].extend(detect_vague_terms(request))

        data = normalize_analysis(data)
        data = verify_evidence(request, data)

        data["conflicts"] = retain_evidence_backed_conflicts(
            request, data.get("conflicts", [])
        )

        data["original_request"] = request

        data["disclaimer"] = (
            "AI-generated analysis. Review the extracted "
            "requirements and confirm unresolved decisions "
            "with the client."
        )

        logger.info(
            "Analysis completed: %d confirmed, %d unclear, "
            "%d missing, %d conflicts",
            len(data["confirmed"]),
            len(data["unclear"]),
            len(data["missing"]),
            len(data["conflicts"])
        )

        return data

    except Exception:
        logger.exception("BriefReady analysis failed")
        raise
