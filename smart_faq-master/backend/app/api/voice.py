import tempfile
import uuid
from pathlib import Path

from fastapi import APIRouter, UploadFile, File, HTTPException
from fastapi.responses import Response

from app.schemas.response import VoiceTranscription, SynthesisRequest
from app.services.speech import transcribe_audio as do_transcribe
from app.services.speech import synthesize_speech as do_synthesize

voice_router = APIRouter()

_AUDIO_DIR = Path(tempfile.gettempdir()) / "smartfaq_audio"
_AUDIO_DIR.mkdir(exist_ok=True)


@voice_router.post("/transcribe", response_model=VoiceTranscription)
async def transcribe_audio(file: UploadFile = File(...)):
    suffix = Path(file.filename or "audio.wav").suffix
    with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
        content = await file.read()
        tmp.write(content)
        tmp_path = tmp.name

    try:
        transcript = do_transcribe(tmp_path)
    finally:
        Path(tmp_path).unlink(missing_ok=True)

    if transcript is None:
        raise HTTPException(status_code=500, detail="Transcription failed")

    return VoiceTranscription(transcript=transcript, confidence=0.9)


@voice_router.post("/synthesize")
async def synthesize_speech(req: SynthesisRequest):
    audio = await do_synthesize(req.text)
    if audio is None:
        raise HTTPException(status_code=500, detail="Speech synthesis failed")
    return Response(content=audio, media_type="audio/mpeg")


@voice_router.get("/audio/{filename}")
async def serve_audio(filename: str):
    from fastapi.responses import FileResponse
    file_path = _AUDIO_DIR / filename
    if not file_path.exists():
        raise HTTPException(status_code=404, detail="Audio not found")
    return FileResponse(file_path, media_type="audio/mpeg")


async def save_audio_to_serve(text: str) -> str | None:
    audio = await do_synthesize(text)
    if audio is None:
        return None
    filename = f"{uuid.uuid4().hex}.mp3"
    (_AUDIO_DIR / filename).write_bytes(audio)
    return filename
