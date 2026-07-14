# Smart Grammar-Based FAQ Assistant — Architecture Overview

## Project Goal

A voice- and text-based FAQ assistant for DeKUT's School of Computer Science & IT that
parses student queries using a Context-Free Grammar (CFG), classifies them into categories,
and returns simulated Dean/COD responses. Accessible via REST API, voice, and WhatsApp.

---

## Directory Structure

```
smart_faq/
├── backend/
│   ├── app/
│   │   ├── __init__.py
│   │   ├── main.py              # FastAPI app factory, router registration, health check
│   │   ├── config.py            # Pydantic-based settings (env vars)
│   │   ├── api/
│   │   │   ├── __init__.py
│   │   │   ├── routes.py        # REST endpoints: /query, /categories
│   │   │   ├── voice.py         # Voice endpoints: /transcribe, /synthesize
│   │   │   └── whatsapp.py      # WhatsApp webhook: GET/POST /webhook
│   │   ├── core/
│   │   │   ├── __init__.py
│   │   │   ├── grammar.py       # CFG definitions (≥20 rules), load_grammar()
│   │   │   ├── parser.py        # ParseResult dataclass, parse_query(), classify_query()
│   │   │   └── responses.py     # Response lookup dict, get_response()
│   │   ├── schemas/
│   │   │   ├── __init__.py
│   │   │   ├── query.py         # QueryRequest, QueryResponse (Pydantic models)
│   │   │   └── response.py      # VoiceTranscription, SynthesisRequest, WhatsAppMessage
│   │   ├── services/
│   │   │   ├── __init__.py
│   │   │   ├── speech.py        # Whisper STT, TTS synthesis
│   │   │   └── whatsapp.py      # Twilio/template-based WhatsApp send + verify
│   │   └── data/
│   │       ├── queries.json     # ≥40 real collected student queries (raw dataset)
│   │       └── responses.json   # Simulated Dean/COD responses per category
│   ├── main.py                  # (legacy entry point, not used — app/main.py is the real one)
│   ├── pyproject.toml           # Project metadata, Python ≥3.14, deps (datasets, librosa, etc.)
│   ├── requirements.txt         # Exact pinned deps (fastapi, uvicorn, pydantic, whisper, nltk, twilio…)
│   ├── .env.example             # Template for environment variables
│   └── README.md                # Setup & usage instructions
├── data/                        # (empty — app/data/ is the active data directory)
├── tests/
│   ├── __init__.py
│   ├── test_api.py              # Tests for /health, /query, /categories endpoints
│   ├── test_parser.py           # Tests for parse_query(), classify_query(), edge cases
│   └── test_grammar.py          # Tests for grammar rules, no left recursion, no ambiguity
└── Smart_Grammar_FAQ_Assistant_DeKUT-1.pdf  # Project brief
```

---

## File-by-File Explanation

### `backend/app/main.py` — Application Entry Point

Creates the `FastAPI` instance with title, description, and version matching the project
brief. Includes three routers from the `api/` package under the `/api/v1` prefix. Exposes a
`GET /health` endpoint for readiness probes.

- **Responsibility**: Wire up all routes, configure CORS/middleware, set lifespan events
  (e.g., load grammar on startup).
- **Dependencies**: `app.api.routes.router`, `app.api.voice.voice_router`,
  `app.api.whatsapp.whatsapp_router`.

### `backend/app/config.py` — Environment & Settings

Uses `pydantic-settings.BaseSettings` to load configuration from `.env`:

| Variable                 | Purpose                        |
|--------------------------|--------------------------------|
| `app_name`               | Application display name       |
| `debug`                  | Enable debug mode              |
| `whisper_model`          | Whisper model size (tiny, base, etc.) |
| `openai_api_key`         | For optional GenAI integration |
| `whatsapp_api_token`     | Twilio WhatsApp API token      |
| `whatsapp_phone_number_id` | Twilio sandbox/number ID     |

A module-level `settings = Settings()` singleton is created for import elsewhere.

### `backend/app/api/routes.py` — REST Query Endpoints

Two endpoints:

- **`GET /categories`** — Returns the list of supported query categories (e.g.,
  `"admission"`, `"fees"`, `"timetable"`, `"graduation"`, etc.). These categories correspond
  to the CFG start symbol alternatives.
- **`POST /query`** — Accepts a `QueryRequest` (text + optional session_id). Calls the
  parser to classify the query, looks up a simulated response, and returns a `QueryResponse`
  (category, response text, confidence score).

### `backend/app/api/voice.py` — Voice Input/Output Endpoints

- **`POST /transcribe`** — Accepts an audio file upload (`UploadFile`). Saves it
  temporarily, calls `services.speech.transcribe_audio()` (Whisper), and returns the
  transcription text with confidence.
- **`POST /synthesize`** — Accepts a `SynthesisRequest` (text, optional voice). Calls
  `services.speech.synthesize_speech()` and returns audio bytes (e.g., WAV/MP3).

### `backend/app/api/whatsapp.py` — WhatsApp Webhook Handlers

- **`GET /webhook`** — Verification challenge for Twilio/Meta webhook setup (echoes back
  `hub.challenge`).
- **`POST /webhook`** — Receives incoming WhatsApp messages from Twilio. Extracts the
  message body, runs it through the parser, generates a response, and sends it back via
  `services.whatsapp.send_message()`.

### `backend/app/core/grammar.py` — Context-Free Grammar Definitions

Defines the CFG using NLTK's `CFG` class. Must contain **at least 20 production rules**
that model the syntax of real student queries. Example rule structure:

```
S       -> GREETING QUERY | QUERY
QUERY   -> ADMISSION_Q | FEE_Q | TIMETABLE_Q | EXAM_Q | GRAD_Q | ...
QUERY   -> ABOUT_TOPIC | REQUEST_INFO
```

Rules are defined as a single string literal and loaded into an `nltk.CFG` object via
`load_grammar()`. The grammar must be:

- **Free of left recursion** — No rule of the form `A -> A α`.
- **Free of ambiguity** — Each valid input should have exactly one parse tree (or ambiguity
  is explicitly handled).

`load_grammar()` instantiates the CFG from the rule string and stores it in the module-level
`grammar` variable. It should be called once at app startup (e.g., in a FastAPI lifespan
handler).

### `backend/app/core/parser.py` — Grammar-Based Query Parser

Contains the core parsing logic:

| Component           | Description |
|---------------------|-------------|
| `ParseResult`       | Dataclass: `category` (str), `confidence` (float 0-1), `matched` (bool) |
| `parse_query(text)` | Tokenizes input text, runs it through the NLTG `ChartParser` or `RecursiveDescentParser` with the loaded CFG. Returns a `ParseResult` with the matched category and confidence (based on parse tree depth or rule match quality). Returns `None` if no parse found. |
| `classify_query(text)` | Lightweight wrapper — returns just the category string or `None`. Used internally by the API routes and WhatsApp handler. |

The parser should handle:
- Exact matches to grammar rules (high confidence)
- Partial/near-matches (lower confidence) using fallback heuristics
- Unknown queries (return `None` / `ParseResult(matched=False)`)

### `backend/app/core/responses.py` — Simulated Office Responses

A `dict[str, str]` mapping each query category to a realistic simulated response as if
written by the Dean or Chair of Department. Example categories and responses:

| Category      | Sample Response |
|---------------|----------------|
| `"admission"` | "Thank you for your interest in the School of Computer Science & IT. Admission requirements are a minimum grade of C+ in Mathematics and English in KCSE. Please visit the DeKUT admissions portal for the full list." |
| `"fees"`      | "The current tuition fee for the BSc. Computer Science programme is KES 65,000 per semester. Additional levies apply for lab and library access." |
| `"timetable"` | "The semester timetable is available on the school noticeboard and the student portal. Please check both locations regularly for updates." |

`get_response(category)` looks up the category in the dict and returns the canned response
string, or `None` if the category is unknown. Responses can also be loaded from
`data/responses.json` on startup.

### `backend/app/schemas/query.py` — Query Pydantic Models

- **`QueryRequest`** — `text: str` (the raw query), `session_id: str | None` (for future
  conversation tracking).
- **`QueryResponse`** — `category: str` (parsed category), `response: str` (simulated
  reply), `confidence: float` (parser confidence).

### `backend/app/schemas/response.py` — Voice/WhatsApp Pydantic Models

- **`VoiceTranscription`** — `transcript: str`, `confidence: float`.
- **`SynthesisRequest`** — `text: str`, `voice: str` (defaults to `"default"`).
- **`WhatsAppMessage`** — `from_number: str`, `body: str`, `message_id: str`.

### `backend/app/services/speech.py` — Speech Processing Service

- **`transcribe_audio(audio_path)`** — Uses OpenAI Whisper (via the `whisper` package) to
  convert audio to text. Loads the model specified in `config.settings.whisper_model`.
  Returns the transcribed text or `None` on failure.
- **`synthesize_speech(text)`** — Converts text to speech using a TTS engine (e.g.,
  `gTTS`, `pyttsx3`, or a transformer-based model). Returns raw audio bytes or `None`.

### `backend/app/services/whatsapp.py` — WhatsApp Integration Service

- **`send_message(to, text)`** — Sends a WhatsApp message via the Twilio API. Uses
  `config.settings.whatsapp_api_token` and `whatsapp_phone_number_id`. Returns `True` on
  success, `False` on failure.
- **`verify_token(token)`** — Verifies the incoming webhook token against
  `config.settings.whatsapp_api_token` for webhook security.

### `backend/app/data/queries.json` — Collected Student Queries

A JSON array of **at least 40 real or realistic student queries** collected from interviews
and notice board reviews. Each entry should be a raw query string:

```json
[
  "What are the admission requirements for Computer Science?",
  "When is the fee payment deadline for this semester?",
  "Who is the current Dean of the School of Computer Science?",
  ...
]
```

This file serves as the source dataset for designing and testing the CFG rules.

### `backend/app/data/responses.json` — Categorized Simulated Responses

A JSON object mapping category names to their simulated response strings:

```json
{
  "admission": "Thank you for your interest...",
  "fees": "The current tuition fee...",
  "timetable": "The semester timetable...",
  ...
}
```

Categories should match the start symbol alternatives in the CFG.

### `tests/test_api.py` — API Tests

Tests for the FastAPI routes:

- `test_health_check` — `GET /health` returns `{"status": "ok"}`.
- `test_submit_query` — `POST /api/v1/query` with a valid query returns a 200 with
  `QueryResponse` shape; invalid query returns 404 or 422.
- `test_get_categories` — `GET /api/v1/categories` returns a list of strings.

Uses `httpx.AsyncClient` or `TestClient` to make requests against the app.

### `tests/test_parser.py` — Parser Tests

- `test_parse_valid_query` — Known-good queries (from `queries.json`) are correctly parsed
  and return a `ParseResult` with `matched=True`.
- `test_parse_invalid_query` — Gibberish/unrelated input returns `None` or
  `ParseResult(matched=False)`.
- `test_classify_query` — Verifies `classify_query()` returns the expected category for
  each tested query.

### `tests/test_grammar.py` — Grammar Validation Tests

- `test_grammar_rules` — The CFG has at least 20 production rules. Counts the number of
  productions and asserts `>= 20`.
- `test_grammar_no_left_recursion` — Walks the CFG productions and asserts no rule has the
  form `A -> A ...` (direct or indirect left recursion).
- `test_grammar_no_ambiguity` — For a set of test inputs, verifies that each input produces
  exactly one parse tree (or handles ambiguity gracefully). Uses NLTK's parser to count
  parse trees.

### `backend/pyproject.toml` — Project Metadata

- `name = "backend"`, `version = "0.1.0"`
- `requires-python = ">=3.14"`
- Dependencies include `datasets>=5.0.0`, `librosa>=0.11.0`, `soundfile>=0.14.0`,
  `transformers>=5.13.0` (for optional GenAI features like grammar generation and NL
  refinement).

### `backend/requirements.txt` — Pinned Dependencies

Exact versions used for reproducible builds:

| Package               | Purpose                        |
|-----------------------|--------------------------------|
| `fastapi==0.115.6`    | REST framework                 |
| `uvicorn[standard]`   | ASGI server                    |
| `pydantic==2.13.4`    | Data validation                |
| `pydantic-settings`   | Env config                     |
| `python-multipart`    | File upload support            |
| `openai-whisper`      | Speech-to-text                 |
| `nltk==3.9.1`         | CFG parsing                    |
| `httpx==0.28.1`       | HTTP client (testing)          |
| `python-dotenv`       | Env file loading               |
| `twilio==9.5.2`       | WhatsApp messaging             |

### `backend/.env.example` — Environment Template

Lists the required environment variables with placeholder values:

```
WHISPER_MODEL=tiny
OPENAI_API_KEY=
WHATSAPP_API_TOKEN=
WHATSAPP_PHONE_NUMBER_ID=
DEBUG=true
```

---

## Data Flow

```
User (Text/Voice/WhatsApp)
        │
        ▼
┌──────────────────┐
│  API Layer        │  routes.py / voice.py / whatsapp.py
│  (FastAPI)        │
└───────┬──────────┘
        │ text query
        ▼
┌──────────────────┐
│  Parser           │  core/parser.py  ────  core/grammar.py (CFG)
│  parse_query()    │
│  classify_query() │
└───────┬──────────┘
        │ category string
        ▼
┌──────────────────┐
│  Response Lookup  │  core/responses.py  ────  data/responses.json
│  get_response()   │
└───────┬──────────┘
        │ response text
        ▼
┌──────────────────┐
│  Output           │  JSON response / audio bytes / WhatsApp message
│  (Text/Voice/SMS) │
└──────────────────┘
```
