from app.conflicts import retain_evidence_backed_conflicts


def test_keeps_conflict_with_two_exact_source_excerpts():
    request = "Use only cash payments. Customers must pay by card."
    conflicts = [{"field": "Payment", "type": "Mutually exclusive payment methods", "severity": "high", "evidence": ["Use only cash payments", "Customers must pay by card"], "text": "Cash-only and card-only payment expectations conflict.", "impact": "Payment implementation cannot satisfy both constraints.", "question": "Which payment method should the product support?"}]
    result = retain_evidence_backed_conflicts(request, conflicts)
    assert len(result) == 1
    assert result[0]["severity"] == "High"
    assert len(result[0]["evidence"]) == 2


def test_discards_conflict_without_two_exact_source_excerpts():
    request = "Build a website with customer registration."
    conflicts = [{"evidence": ["customer registration", "must support payments"]}]
    assert retain_evidence_backed_conflicts(request, conflicts) == []


def test_discards_duplicate_excerpt_as_single_side():
    request = "Cash payments only."
    conflicts = [{"evidence": ["Cash payments", "Cash payments"]}]
    assert retain_evidence_backed_conflicts(request, conflicts) == []
