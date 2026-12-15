from app.evidence import verify_evidence


def test_exact_evidence_gets_source_offsets_and_verification_status():
    request = "Build a website with online payments."
    result = verify_evidence(request, {
        "confirmed": [{
            "category": "payment",
            "requirement": "Online payments",
            "evidence": "online payments",
        }],
        "unclear": [],
    })
    item = result["confirmed"][0]
    assert item["evidence_verified"] is True
    assert item["evidence_status"] == "verified"
    assert request[item["evidence_start"]:item["evidence_end"]] == "online payments"
    assert result["evidence_audit"] == {
        "total": 1,
        "verified": 1,
        "needs_review": 0,
        "all_verified": True,
    }


def test_unsupported_claim_is_preserved_and_flagged_for_human_review():
    result = verify_evidence("Build a website.", {
        "confirmed": [{
            "category": "feature",
            "requirement": "Admin dashboard",
            "evidence": "admin dashboard",
        }],
        "unclear": [],
    })
    item = result["confirmed"][0]
    assert item["requirement"] == "Admin dashboard"
    assert item["evidence_verified"] is False
    assert item["evidence_status"] == "needs_review"
    assert item["evidence_start"] is None
    assert result["evidence_audit"]["needs_review"] == 1
