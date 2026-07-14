_whisper_processor = None
_whisper_model = None


def load_whisper(model_id: str = "openai/whisper-tiny") -> bool:
    global _whisper_processor, _whisper_model
    if _whisper_processor is not None and _whisper_model is not None:
        return True
    try:
        from transformers import WhisperProcessor, WhisperForConditionalGeneration
        print(f"[Speech] Loading Whisper model: {model_id}")
        _whisper_processor = WhisperProcessor.from_pretrained(model_id)
        _whisper_model = WhisperForConditionalGeneration.from_pretrained(model_id)
        print("[Speech] Whisper model loaded")
        return True
    except Exception as e:
        print(f"[Speech] Failed to load Whisper model: {e}")
        return False


def transcribe_audio(audio_path: str) -> str | None:
    if _whisper_processor is None or _whisper_model is None:
        print("[Speech] Whisper model not loaded")
        return None

    try:
        import torch
        import librosa
    except ImportError:
        print("[Speech] torch/librosa not available")
        return None

    audio_array, sampling_rate = librosa.load(audio_path, sr=16000)

    input_features = _whisper_processor(
        audio_array,
        sampling_rate=sampling_rate,
        return_tensors="pt",
    ).input_features

    with torch.no_grad():
        predicted_ids = _whisper_model.generate(input_features)

    transcription = _whisper_processor.batch_decode(predicted_ids, skip_special_tokens=True)
    print(f"Transcription: {transcription[0]}")

    return transcription[0]


async def synthesize_speech(text: str) -> bytes | None:
    try:
        import edge_tts
        import io

        fp = io.BytesIO()
        communicate = edge_tts.Communicate(text, voice="en-US-AriaNeural")
        async for chunk in communicate.stream():
            if chunk["type"] == "audio":
                fp.write(chunk["data"])
        fp.seek(0)
        return fp.read()
    except ImportError:
        print("[Speech] edge-tts not available, install with: uv add edge-tts")
        return None
    except Exception as e:
        print(f"[Speech] TTS error: {e}")
        return None
