import json
from pathlib import Path

_RESPONSES_FILE = Path(__file__).resolve().parent.parent / "data" / "responses.json"

RESPONSES: dict[str, str] = {}


def _load_responses():
    global RESPONSES
    if _RESPONSES_FILE.exists():
        with open(_RESPONSES_FILE) as f:
            RESPONSES = json.load(f)


def get_response(category: str) -> str | None:
    if not RESPONSES:
        _load_responses()
    return RESPONSES.get(category)
