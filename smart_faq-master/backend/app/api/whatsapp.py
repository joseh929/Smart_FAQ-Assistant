from fastapi import APIRouter, Request, HTTPException, Query

from app.core.parser import classify_query
from app.core.responses import get_response
from app.services.whatsapp import send_message, send_audio, verify_token
from app.api.voice import save_audio_to_serve

whatsapp_router = APIRouter()


@whatsapp_router.get("/webhook")
async def verify_webhook(
    hub_mode: str = Query(None, alias="hub.mode"),
    hub_token: str = Query(None, alias="hub.token"),
    hub_challenge: str = Query(None, alias="hub.challenge"),
):
    if hub_mode == "subscribe" and verify_token(hub_token):
        return int(hub_challenge)
    raise HTTPException(status_code=403, detail="Verification failed")


@whatsapp_router.post("/webhook")
async def handle_message(request: Request):
    form = await request.form()
    from_raw = form.get("From", "")
    from_number = from_raw.replace("whatsapp:", "")
    msg_type = form.get("NumMedia", "0")
    is_audio = int(msg_type) > 0

    text = form.get("Body", "")

    if is_audio and not text:
        media_url = form.get("MediaUrl0", "")
        media_type = form.get("MediaContentType0", "")
        if media_url and media_type.startswith("audio"):
            text = _transcribe_audio_url(media_url)
            if not text:
                send_message(from_number, "Sorry, I could not understand the audio.")
                return {"status": "ok"}

    if text:
        category = classify_query(text)
        response = get_response(category) if category else get_response("general")
        if response:
            if is_audio:
                filename = await save_audio_to_serve(response)
                if filename:
                    base_url = str(request.base_url).rstrip("/")
                    audio_url = f"{base_url}/api/v1/audio/{filename}"
                    if send_audio(from_number, audio_url):
                        return {"status": "ok"}
            send_message(from_number, response)

    return {"status": "ok"}


def _transcribe_audio_url(media_url: str) -> str | None:
    import tempfile
    from pathlib import Path

    import httpx
    from app.config import settings
    from app.services.speech import transcribe_audio

    try:
        resp = httpx.get(
            media_url,
            auth=(settings.twilio_account_sid, settings.twilio_auth_token),
            timeout=30,
            follow_redirects=True,
        )
        resp.raise_for_status()
    except Exception as e:
        print(f"[WhatsApp] Failed to download audio: {e}")
        return None

    suffix = ".ogg"
    with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
        tmp.write(resp.content)
        tmp_path = tmp.name

    try:
        return transcribe_audio(tmp_path)
    finally:
        Path(tmp_path).unlink(missing_ok=True)
