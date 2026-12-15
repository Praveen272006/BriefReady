
from app.analyzer import analyze_request

def test_original_request_is_preserved():
    request = "Build a modern website for my bakery."
    result = analyze_request(request)

    assert result["original_request"] == request

def test_vague_terms_are_detected():
    result = analyze_request(
        "Build a modern website quickly for my bakery."
    )

    assert len(result["unclear"]) >= 2

def test_confirmed_items_have_evidence():
    result = analyze_request(
        "Build a website with 5 pages and online payments."
    )

    for item in result["confirmed"]:
        assert item["evidence"]
        assert item["evidence"].lower() in result["original_request"].lower()

def test_missing_details_are_identified():
    result = analyze_request("Build a website for my bakery.")

    assert len(result["missing"]) > 0

def test_questions_are_prioritised():
    result = analyze_request(
        "Build a modern website quickly."
    )

    priorities = {"High": 0, "Medium": 1, "Low": 2}
    values = [priorities[q["priority"]] for q in result["questions"]]

    assert values == sorted(values)
