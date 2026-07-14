from dataclasses import dataclass

from nltk import CFG
from nltk.parse import ChartParser

from app.core.grammar import get_grammar, get_category_map

_FALLBACK_KEYWORDS: dict[str, list[str]] = {
    "admission": ["admission", "apply", "join", "enroll", "cutoff", "entry", "requirements"],
    "fees": ["fee", "fees", "tuition", "payment", "cost", "money", "levy", "levies", "pay"],
    "timetable": ["timetable", "schedule", "class", "lecture", "time", "when"],
    "exams": ["exam", "exams", "examination", "retake", "test", "cat"],
    "graduation": ["graduate", "graduation", "graduat", "ceremony", "convocation"],
    "accommodation": ["hostel", "accommodation", "dorm", "room", "boarding"],
    "library": ["library", "book", "borrow", "reading", "study"],
    "portal": ["portal", "login", "password", "student portal", "url"],
    "dean": ["dean", "chair", "chairman", "head", "hod"],
    "transfer": ["transfer", "change course"],
    "internship": ["intern", "internship", "attachment", "industrial"],
    "courses": ["course", "courses", "unit", "units", "program", "programme"],
    "registration": ["register", "registration", "add", "drop"],
    "transcripts": ["transcript", "transcripts", "academic record"],
    "results": ["result", "results", "grade", "grades", "marks", "performance"],
}


@dataclass
class ParseResult:
    category: str
    confidence: float
    matched: bool


def _extract_category(tree) -> str | None:
    for production in tree.productions():
        lhs = str(production.lhs())
        if lhs in get_category_map():
            return get_category_map()[lhs]
    return None


def parse_query(text: str) -> ParseResult | None:
    grammar = get_grammar()
    tokens = text.lower().split()

    if not tokens:
        return None

    parser = ChartParser(grammar)
    try:
        parses = list(parser.parse(tokens))
    except ValueError:
        parses = []

    if parses:
        tree = parses[0]
        category = _extract_category(tree)
        if category:
            depth = tree.height()
            confidence = min(1.0, 0.6 + depth * 0.05)
            return ParseResult(category=category, confidence=confidence, matched=True)

    return _fallback_parse(tokens)


def _fallback_parse(tokens: list[str]) -> ParseResult | None:
    text = " ".join(tokens)
    best_category = None
    best_score = 0

    for category, keywords in _FALLBACK_KEYWORDS.items():
        score = 0
        for keyword in keywords:
            if keyword in text:
                score += 1
        if score > best_score:
            best_score = score
            best_category = category

    if best_category and best_score > 0:
        confidence = min(1.0, best_score / 4.0)
        return ParseResult(category=best_category, confidence=confidence, matched=True)

    return ParseResult(category="general", confidence=0.1, matched=False)


def classify_query(text: str) -> str | None:
    result = parse_query(text)
    if result and result.matched:
        return result.category
    return None
