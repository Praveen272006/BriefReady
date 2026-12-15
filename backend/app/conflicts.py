"""Evidence validation helpers for requirement conflict findings."""

def retain_evidence_backed_conflicts(request: str, conflicts: list[dict]) -> list[dict]:
    """Keep conflicts only when two distinct exact source excerpts support them."""
    verified = []
    for conflict in conflicts or []:
        excerpts = conflict.get("evidence", []) if isinstance(conflict, dict) else []
        exact = []
        for excerpt in excerpts:
            if isinstance(excerpt, str) and excerpt.strip() and excerpt.strip() in request and excerpt.strip() not in exact:
                exact.append(excerpt.strip())
        if len(exact) < 2:
            continue
        item = dict(conflict)
        item["evidence"] = exact[:4]
        severity = str(item.get("severity", "Medium")).capitalize()
        item["severity"] = severity if severity in {"High", "Medium", "Low"} else "Medium"
        verified.append(item)
    return verified
