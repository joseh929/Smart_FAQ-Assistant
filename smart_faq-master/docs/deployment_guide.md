# Deployment Guide — Smart Grammar FAQ Assistant

## Prerequisites

- Python 3.14+
- `uv` package manager (recommended) or `pip`
- ~2 GB disk space (Whisper model + PyTorch)
- ~1 GB RAM at runtime (Whisper tiny model)

## Quick Start (Local Development)

### 1. Backend

```bash
cd backend

# Create and activate venv
uv venv --python 3.14 .venv
source .venv/bin/activate

# Install dependencies
uv pip install -r requirements.txt

# Download NLTK data (required for grammar parser)
python -c "import nltk; nltk.download('punkt')"

# Copy and configure environment variables
cp .env.example .env
# Edit .env with your Twilio credentials (optional for local dev)

# Start the server
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

The backend is available at `http://localhost:8000`. Interactive API docs at `http://localhost:8000/docs`.

### 2. Frontend (Streamlit)

```bash
cd frontend

# Create and activate venv
uv venv --python 3.14 .venv
source .venv/bin/activate

# Install dependencies
uv pip install -r requirements.txt

# Start the app
streamlit run app.py --server.port 8501
```

The frontend is available at `http://localhost:8501`.

### 3. Verify

- Open `http://localhost:8501` in a browser
- The sidebar should show "Backend: Connected"
- Type a question (e.g. "What are the admission requirements?") and submit
- You should see the classified category, response text, and hear audio playback

---

## Architecture

```
┌─────────────────┐     HTTP      ┌─────────────────┐
│  Streamlit UI   │ ──────────── │  FastAPI Backend │
│  (port 8501)    │              │  (port 8000)     │
└─────────────────┘              └────────┬────────┘
                                          │
                              ┌───────────┼───────────┐
                              │           │           │
                         ┌────▼───┐  ┌────▼───┐  ┌───▼────┐
                         │ Parser │  │  STT   │  │  TTS   │
                         │ (NLTK) │  │(Whisper│  │ (gTTS) │
                         │        │  │  tiny) │  │        │
                         └────────┘  └────────┘  └────────┘
```

### Data Flow

| Input | Path |
|-------|------|
| **Text question** | Text → `/api/v1/query` (classify + respond) → text response → `/api/v1/synthesize` → audio playback |
| **Audio question** | Audio → `/api/v1/transcribe` (Whisper STT) → text → `/api/v1/query` → text + audio response |

---

## API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/health` | Health check |
| GET | `/api/v1/categories` | List supported query categories |
| POST | `/api/v1/query` | Classify a text query, returns category + response |
| POST | `/api/v1/transcribe` | Upload audio, returns transcription text |
| POST | `/api/v1/synthesize` | Send text, returns audio WAV bytes |
| GET | `/api/v1/webhook` | WhatsApp webhook verification (Twilio) |
| POST | `/api/v1/webhook` | WhatsApp message handler (Twilio) |

---

## Model Hosting Decision

**Local models are used** (no external API calls required):

| Component | Model | Size | Notes |
|-----------|-------|------|-------|
| STT | `openai/whisper-tiny` (HuggingFace Transformers) | ~150 MB | Runs on CPU, ~1-2s per transcription |
| TTS | gTTS (Google Text-to-Speech) | ~0 MB | Requires internet (Google API), free, no key needed |
| Parser | NLTK ChartParser + keyword fallback | ~5 MB | Rule-based, no ML model |

**Why local over OpenAI API:**
- No API key required for STT/TTS
- No per-request costs
- Works offline (except gTTS which calls Google)
- Whisper tiny is fast enough for real-time on CPU
- Simpler deployment — no secret management

**When to consider OpenAI API providers:**
- If you need better transcription quality (Whisper large)
- If server has <1 GB RAM available
- If you need languages other than English
- For production at scale where latency matters more than cost

---

## Twilio WhatsApp Integration

The WhatsApp sandbox is already configured. To use it:

1. Get your Twilio credentials from the [Twilio Console](https://console.twilio.com)
2. Set up the WhatsApp Sandbox in Twilio (send "join" to the sandbox number)
3. Configure `.env`:

```
WHATSAPP_API_TOKEN=your_twilio_auth_token
WHATSAPP_PHONE_NUMBER_ID=whatsapp:+14155238886
```

4. Expose your local server publicly to receive webhooks:

```bash
# Using ngrok (install: snap install ngrok)
ngrok http 8000
```

5. Set the ngrok URL as the Twilio webhook:
   - **Webhook URL**: `https://<your-ngrok-url>/api/v1/webhook`
   - **Method**: POST
   - **Verify URL**: `https://<your-ngrok-url>/api/v1/webhook` (GET, for challenge)

6. Send a WhatsApp message to the sandbox number — the bot will classify and respond.

---

## Production Deployment

### Option A: Single Server (Docker)

```dockerfile
# Dockerfile
FROM python:3.14-slim

WORKDIR /app
COPY backend/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY backend/ .

EXPOSE 8000
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
```

```bash
docker build -t smart-faq-backend .
docker run -p 8000:8000 -e WHATSAPP_API_TOKEN=xxx smart-faq-backend
```

For the Streamlit frontend, either:
- Run it on the same server with a different port
- Serve it behind nginx as a reverse proxy

### Option B: Cloud Platforms

| Platform | Backend | Frontend | Notes |
|----------|---------|----------|-------|
| **Railway** | Deploy from repo | Separate service | Easy, has free tier |
| **Render** | Web Service | Static Site or Web Service | Free tier available |
| **Fly.io** | Machines | Machines | Good for GPU if needed |
| **AWS EC2** | SSH + systemd | SSH + systemd | Full control, t3.medium+ recommended |

### Option C: University Server

If deploying on a DeKUT lab server:

```bash
# Backend (as systemd service)
sudo tee /etc/systemd/system/smart-faq.service << 'EOF'
[Unit]
Description=Smart FAQ Backend
After=network.target

[Service]
User=deploy
WorkingDirectory=/opt/smart_faq/backend
ExecStart=/opt/smart_faq/backend/.venv/bin/uvicorn app.main:app --host 0.0.0.0 --port 8000
Restart=always
Environment=PATH=/opt/smart_faq/backend/.venv/bin

[Install]
WantedBy=multi-user.target
EOF

sudo systemctl enable smart-faq
sudo systemctl start smart-faq
```

---

## Environment Variables

| Variable | Required | Default | Description |
|----------|----------|---------|-------------|
| `WHISPER_MODEL` | No | `tiny` | Whisper model size |
| `DEBUG` | No | `true` | Enable debug mode |
| `OPENAI_API_KEY` | No | (empty) | For future GenAI features |
| `WHATSAPP_API_TOKEN` | For WhatsApp | (empty) | Twilio auth token |
| `WHATSAPP_PHONE_NUMBER_ID` | For WhatsApp | (empty) | Twilio WhatsApp number |

---

## Troubleshooting

| Issue | Fix |
|-------|-----|
| Backend won't start | Check Python version: `python --version` (need 3.14+) |
| `ModuleNotFoundError: gtts` | Run `pip install gtts` in the backend venv |
| `NLTK data not found` | Run `python -c "import nltk; nltk.download('punkt')"` |
| Streamlit can't connect | Ensure backend is running on port 8000 |
| Whisper is slow | First run downloads the model (~150MB). Subsequent runs are fast. |
| gTTS fails | gTTS requires internet access (calls Google TTS API) |
| WhatsApp not responding | Check Twilio credentials in `.env`, verify ngrok tunnel is active |
