from pydantic import BaseModel


class VoiceTranscription(BaseModel):
    transcript: str
    confidence: float


class SynthesisRequest(BaseModel):
    text: str
    voice: str = "default"


class WhatsAppMessage(BaseModel):
    from_number: str
    body: str
    message_id: str
