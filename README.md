# Smart Grammar-Based FAQ Assistant — Report

## Introduction

The Smart Grammar-Based FAQ Assistant is an automated student inquiry system built for DeKUT's School of Computer Science & IT. It parses natural language student queries using a formal Context-Free Grammar (NLTK CFG), classifies them into one of 17 FAQ categories (admission, fees, exams, graduation, etc.), and returns pre-configured responses simulating a Dean or Head of Department.

The system supports three input channels: a web-based text/voice interface (Streamlit), direct REST API calls, and WhatsApp messaging via Twilio.

## How the Application Works

### Core Technologies

| Technology | Role |
|---|---|
| **FastAPI** | Serves as the backend framework. Exposes REST endpoints for query classification, speech-to-text, text-to-speech, and the WhatsApp webhook handler. |
| **NLTK (ChartParser + CFG)** | Defines a formal grammar with ~89 production rules covering 17 query categories. Parses student input into a parse tree and extracts the matched category. |
| **Whisper (openai/whisper-tiny)** | Speech-to-text engine loaded locally via HuggingFace Transformers. Transcribes uploaded or recorded audio files (and WhatsApp voice notes) into text. |
| **edge-tts** | Text-to-speech service using Microsoft Edge's neural voices (en-US-AriaNeural). Synthesizes text responses into MP3 audio for playback in the web UI and as WhatsApp audio messages. |
| **gTTS** | Google Text-to-Speech is included as an alternative TTS backend, available as a fallback if edge-tts is unavailable. |
| **Twilio** | Provides the WhatsApp messaging integration. Twilio's WhatsApp Sandbox allows the bot to send and receive WhatsApp messages via a webhook callback URL. |
| **ngrok** | Exposes the local FastAPI server to the internet, giving Twilio a publicly reachable callback URL during development. This avoids the cost and complexity of deploying to a cloud server while still allowing the Twilio webhook to reach the local backend. |
| **Streamlit** | Powers the web frontend with two tabs: a text query interface and a voice query interface (upload or record audio). Communicates with the backend entirely via HTTP. |
| **Pydantic / pydantic-settings** | Handles request/response validation and loads configuration from environment variables (Twilio credentials, Whisper model choice, etc.). |

## Logic Flow

### Text Query Flow (Web UI or API)

```
User types a message (e.g. "what are the admission requirements")
        |
        v
Frontend sends POST /api/v1/query  { "text": "..." }
        |
        v
FastAPI receives the request (routes.py)
        |
        v
classify_query(text) is called (parser.py)
   |-- Tokenizes input, lowercases
   |-- Runs NLTK ChartParser against the CFG grammar
   |-- If a parse tree matches → extracts category + confidence from tree depth
   |-- If no parse → falls back to keyword matching (lower confidence)
   |-- If nothing matches → returns category="general" with confidence 0.1
        |
        v
get_response(category) looks up responses.json
        |
        v
Response returned to frontend: { "category": "admission", "response": "...", "confidence": 0.85 }
        |
        v
Frontend sends POST /api/v1/synthesize  { "text": "..." }
        |
        v
edge-tts generates MP3 audio, returned as audio/mpeg
        |
        v
Frontend plays the audio with st.audio()
```

### Voice Query Flow (Web UI)

```
User uploads/records audio (wav, mp3, ogg, etc.)
        |
        v
Frontend sends POST /api/v1/transcribe  (multipart file upload)
        |
        v
Audio saved to temp file → librosa loads at 16kHz
        |
        v
Whisper (whisper-tiny) transcribes audio → text
        |
        v
Transcription returned to frontend
        |
        v
Same text query flow as above (classify → respond → synthesize → play)
```

### WhatsApp Flow

```
User sends a WhatsApp message (text or voice note) to the Twilio Sandbox number
        |
        v
Twilio receives the message and sends an HTTP POST to the configured webhook URL
   (webhook URL points to ngrok, which tunnels to localhost:8000)
        |
        v
ngrok forwards the request to the local FastAPI server
        |
        v
POST /api/v1/webhook receives the Twilio form payload
   |-- Extracts "From" (sender phone), "Body" (text), "NumMedia" (media count)
   |
   |-- If audio message (NumMedia > 0):
   |      |-- Downloads audio from Twilio's MediaUrl0 (with HTTP Basic Auth)
   |      |-- Saves to temp .ogg file
   |      |-- Transcribes via Whisper
   |      |-- Classifies transcribed text
   |      |-- Synthesizes response to MP3 via edge-tts
   |      |-- Saves MP3 to temp directory, builds public URL
   |      |-- Sends audio back via Twilio (media_url parameter)
   |
   |-- If text message:
   |      |-- Classifies the text directly
   |      |-- Sends text response back via Twilio
        |
        v
User receives the reply on WhatsApp (text or audio, matching their input mode)
```

### Why ngrok?

During development, the FastAPI server runs on `localhost:8000`. Twilio needs a publicly reachable HTTPS URL to deliver webhook callbacks. ngrok tunnels a public URL (e.g., `https://abc123.ngrok.io`) to the local server, eliminating the need to deploy to a cloud instance just for webhook testing. This saves on deployment compute costs and simplifies the development loop.

### Why Twilio?

Twilio provides a managed WhatsApp Business API integration. Rather than applying for and maintaining a Meta WhatsApp Business API account (which requires business verification, phone number registration, and message template approval), Twilio's WhatsApp Sandbox allows immediate testing and development. Twilio handles message delivery, media hosting, and webhook delivery — the application only needs to handle the HTTP callbacks and use the Twilio SDK to send replies.

## Setup

### Prerequisites

- Python 3.14+
- [uv](https://docs.astral.sh/uv/) (Python package manager)
- ngrok account (free tier works)
- Twilio account with WhatsApp Sandbox configured

### 1. Backend

```bash
cd smart_faq/backend

# Install dependencies
uv sync

# Configure environment
cp .env.example .env   # or edit .env directly
```

Edit `.env` with your credentials:

```
WHISPER_MODEL=tiny
TWILIO_ACCOUNT_SID=your_account_sid
TWILIO_AUTH_TOKEN=your_auth_token
TWILIO_WHATSAPP_NUMBER=+14155238886
DEBUG=true
```

Run the server:

```bash
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

### 2. Frontend

```bash
cd smart_faq/frontend

pip install -r requirements.txt

streamlit run app.py
```

The Streamlit app opens at `http://localhost:8501`. Set the backend URL in the sidebar to `http://localhost:8000`.

### 3. WhatsApp Integration (ngrok + Twilio)

```bash
# Start ngrok tunnel
ngrok http 8000
```

Copy the public HTTPS URL (e.g., `https://abc123.ngrok.io`).

In the Twilio Console (Messaging > WhatsApp Sandbox Settings):
1. Set the **"When a message comes in"** webhook to:
   ```
   https://your-ngrok-url.ngrok.io/api/v1/webhook
   ```
   Method: `POST`
2. Set the **"Status callback URL"** (optional) if you want delivery receipts.

### 4. Running Tests

```bash
cd smart_faq
python -m pytest tests/ -v
```a
