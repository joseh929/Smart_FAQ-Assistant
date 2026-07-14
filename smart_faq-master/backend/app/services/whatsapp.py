from app.config import settings


def send_message(to: str, text: str) -> bool:
    if not settings.twilio_account_sid or not settings.twilio_auth_token:
        print(f"[WhatsApp] Would send to {to}: {text[:60]}...")
        return True

    from twilio.rest import Client
    try:
        client = Client(settings.twilio_account_sid, settings.twilio_auth_token)
        client.messages.create(
            body=text,
            from_=f"whatsapp:{settings.twilio_whatsapp_number}",
            to=f"whatsapp:{to}",
        )
        return True
    except Exception as e:
        print(f"[WhatsApp] Error sending message: {e}")
        return False


def send_audio(to: str, audio_url: str) -> bool:
    if not settings.twilio_account_sid or not settings.twilio_auth_token:
        print(f"[WhatsApp] Would send audio to {to}: {audio_url}")
        return True

    from twilio.rest import Client
    try:
        client = Client(settings.twilio_account_sid, settings.twilio_auth_token)
        client.messages.create(
            from_=f"whatsapp:{settings.twilio_whatsapp_number}",
            to=f"whatsapp:{to}",
            media_url=[audio_url],
        )
        return True
    except Exception as e:
        print(f"[WhatsApp] Error sending audio: {e}")
        return False


def verify_token(token: str) -> bool:
    return token == settings.twilio_auth_token
