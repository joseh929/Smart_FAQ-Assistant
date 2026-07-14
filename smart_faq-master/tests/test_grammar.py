import pytest
from nltk.parse import ChartParser

from app.core.grammar import get_grammar


def test_grammar_rules():
    g = get_grammar()
    productions = g.productions()
    assert len(productions) >= 20, f"Only {len(productions)} productions"


def test_grammar_no_left_recursion():
    g = get_grammar()
    prods = g.productions()

    for prod in prods:
        lhs = str(prod.lhs())
        rhs = prod.rhs()
        if rhs:
            first = str(rhs[0])
            if first == lhs:
                pytest.fail(f"Left recursion found: {prod}")


def test_grammar_parses_known_queries():
    g = get_grammar()
    parser = ChartParser(g)

    test_inputs = [
        "what are the admission requirements".split(),
        "how much are the school fees".split(),
        "when is the timetable released".split(),
        "who is the dean".split(),
        "how to apply for graduation".split(),
    ]
    for tokens in test_inputs:
        parses = list(parser.parse(tokens))
        assert len(parses) >= 1, f"No parse found for: {' '.join(tokens)}"
