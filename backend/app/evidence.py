"""Deterministic source-evidence verification for extracted requirements."""

def verify_evidence(request, data):
    """Attach auditable source spans without silently discarding claims.

    A requirement is verified only when its exact evidence excerpt occurs in
    the original request. Unverified claims remain visible for human review.
    Offsets are Python string offsets (start inclusive, end exclusive).
    """
    verified_count = 0
    unverified_count = 0

    for index, item in enumerate(data.get("confirmed", [])):
        evidence = str(item.get("evidence", "")).strip()
        start = request.find(evidence) if evidence else -1
        is_verified = start >= 0

        item["evidence_verified"] = is_verified
        item["evidence_status"] = "verified" if is_verified else "needs_review"
        item["evidence_start"] = start if is_verified else None
        item["evidence_end"] = start + len(evidence) if is_verified else None
        item["review_status"] = "pending"
        item["requirement_id"] = f"req-{index + 1}"

        if is_verified:
            verified_count += 1
        else:
            unverified_count += 1
            item["evidence_issue"] = (
                "The supplied evidence could not be found as an exact excerpt "
                "in the original request. Review, correct, or reject this item."
            )

    data["evidence_audit"] = {
        "total": len(data.get("confirmed", [])),
        "verified": verified_count,
        "needs_review": unverified_count,
        "all_verified": bool(data.get("confirmed")) and unverified_count == 0,
    }
    data["evidence_verified"] = unverified_count == 0 and verified_count > 0
    return data

