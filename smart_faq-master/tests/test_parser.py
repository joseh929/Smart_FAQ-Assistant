from app.core.parser import parse_query, classify_query
from app.core.grammar import load_grammar

load_grammar()


def test_parse_valid_query():
    result = parse_query("What are the admission requirements?")
    assert result is not None
    assert result.matched is True
    assert result.category == "admission"
    assert 0 <= result.confidence <= 1


def test_parse_multiple_categories():
    tests = {
        "how much are the fees": "fees",
        "when is the timetable released": "timetable",
        "who is the dean": "dean",
        "how do I apply for graduation": "graduation",
        "how to check results": "results",
        "where is the hostel located": "accommodation",
    }
    for query, expected in tests.items():
        result = parse_query(query)
        assert result is not None and result.matched, f"Failed for: {query}"
        assert result.category == expected, f"Expected {expected}, got {result.category} for: {query}"


def test_parse_invalid_query():
    result = parse_query("xyzzy flurbo garblex")
    assert result is not None
    assert result.matched is False


def test_parse_empty():
    result = parse_query("")
    assert result is None


def test_classify_query():
    cat = classify_query("tell me about computer science")
    assert cat is not None
    assert cat == "general"


def test_classify_query_unknown():
    cat = classify_query("asdfghjkl")
    assert cat is None
