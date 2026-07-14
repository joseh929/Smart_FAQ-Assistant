import io
import streamlit as st
import httpx

BACKEND_URL = st.sidebar.text_input("Backend URL", value="http://localhost:8000")

st.title("Smart Grammar FAQ Assistant")
st.caption("DeKUT School of Computer Science & IT")

tab_text, tab_voice = st.tabs(["Text Query", "Voice Query"])

with tab_text:
    st.subheader("Ask a question")
    text_query = st.text_input("Type your question", key="text_input", placeholder="e.g. What are the admission requirements?")

    if st.button("Submit", key="submit_text"):
        if not text_query.strip():
            st.warning("Please enter a question.")
        else:
            with st.spinner("Classifying your query..."):
                try:
                    resp = httpx.post(f"{BACKEND_URL}/api/v1/query", json={"text": text_query}, timeout=30)
                    if resp.status_code == 200:
                        data = resp.json()
                        st.success(f"**Category:** {data['category']}  |  **Confidence:** {data['confidence']:.0%}")
                        st.markdown(f"### Response\n{data['response']}")

                        with st.spinner("Generating audio..."):
                            tts_resp = httpx.post(
                                f"{BACKEND_URL}/api/v1/synthesize",
                                json={"text": data["response"], "voice": "default"},
                                timeout=60,
                            )
                            if tts_resp.status_code == 200:
                                st.audio(tts_resp.content, format="audio/mpeg", autoplay=True)
                            else:
                                st.error("TTS synthesis failed.")
                    elif resp.status_code == 404:
                        st.error("Could not classify your query. Try rephrasing.")
                    else:
                        st.error(f"Backend error: {resp.status_code} - {resp.text}")
                except httpx.ConnectError:
                    st.error(f"Cannot connect to backend at {BACKEND_URL}. Is it running?")
                except Exception as e:
                    st.error(f"Error: {e}")

with tab_voice:
    st.subheader("Upload an audio question")
    st.caption("Record or upload an audio file with your question. We will transcribe it and answer.")

    audio_file = st.file_uploader("Upload audio", type=["wav", "mp3", "m4a", "ogg", "webm"], key="audio_upload")

    if audio_file is not None:
        st.audio(audio_file, format=f"audio/{audio_file.type.split('/')[-1]}")

        if st.button("Process Audio", key="process_audio"):
            with st.spinner("Transcribing audio..."):
                try:
                    files = {"file": (audio_file.name, audio_file.getvalue(), audio_file.type)}
                    transcribe_resp = httpx.post(
                        f"{BACKEND_URL}/api/v1/transcribe",
                        files=files,
                        timeout=60,
                    )
                    if transcribe_resp.status_code == 200:
                        transcript = transcribe_resp.json()
                        st.info(f"**Transcribed:** {transcript['transcript']}")

                        with st.spinner("Looking up answer..."):
                            query_resp = httpx.post(
                                f"{BACKEND_URL}/api/v1/query",
                                json={"text": transcript["transcript"]},
                                timeout=30,
                            )
                            if query_resp.status_code == 200:
                                data = query_resp.json()
                                st.success(f"**Category:** {data['category']}  |  **Confidence:** {data['confidence']:.0%}")
                                st.markdown(f"### Response\n{data['response']}")

                                with st.spinner("Generating audio response..."):
                                    tts_resp = httpx.post(
                                        f"{BACKEND_URL}/api/v1/synthesize",
                                        json={"text": data["response"], "voice": "default"},
                                        timeout=60,
                                    )
                                    if tts_resp.status_code == 200:
                                        st.audio(tts_resp.content, format="audio/mpeg", autoplay=True)
                                    else:
                                        st.error("TTS synthesis failed.")
                            elif query_resp.status_code == 404:
                                st.warning("Could not classify the transcribed query.")
                            else:
                                st.error(f"Query error: {query_resp.status_code}")
                    else:
                        st.error(f"Transcription failed: {transcribe_resp.status_code} - {transcribe_resp.text}")
                except httpx.ConnectError:
                    st.error(f"Cannot connect to backend at {BACKEND_URL}. Is it running?")
                except Exception as e:
                    st.error(f"Error: {e}")

    st.divider()
    st.subheader("Record audio")
    st.caption("Use your microphone to record a question directly.")
    recorded_audio = st.audio_input("Record your question")

    if recorded_audio is not None:
        st.audio(recorded_audio, format="audio/wav")

        if st.button("Process Recording", key="process_recording"):
            with st.spinner("Transcribing recording..."):
                try:
                    files = {"file": ("recording.wav", recorded_audio.getvalue(), "audio/wav")}
                    transcribe_resp = httpx.post(
                        f"{BACKEND_URL}/api/v1/transcribe",
                        files=files,
                        timeout=60,
                    )
                    if transcribe_resp.status_code == 200:
                        transcript = transcribe_resp.json()
                        st.info(f"**Transcribed:** {transcript['transcript']}")

                        with st.spinner("Looking up answer..."):
                            query_resp = httpx.post(
                                f"{BACKEND_URL}/api/v1/query",
                                json={"text": transcript["transcript"]},
                                timeout=30,
                            )
                            if query_resp.status_code == 200:
                                data = query_resp.json()
                                st.success(f"**Category:** {data['category']}  |  **Confidence:** {data['confidence']:.0%}")
                                st.markdown(f"### Response\n{data['response']}")

                                with st.spinner("Generating audio response..."):
                                    tts_resp = httpx.post(
                                        f"{BACKEND_URL}/api/v1/synthesize",
                                        json={"text": data["response"], "voice": "default"},
                                        timeout=60,
                                    )
                                    if tts_resp.status_code == 200:
                                        st.audio(tts_resp.content, format="audio/mpeg", autoplay=True)
                                    else:
                                        st.error("TTS synthesis failed.")
                            elif query_resp.status_code == 404:
                                st.warning("Could not classify the transcribed query.")
                            else:
                                st.error(f"Query error: {query_resp.status_code}")
                    else:
                        st.error(f"Transcription failed: {transcribe_resp.status_code} - {transcribe_resp.text}")
                except httpx.ConnectError:
                    st.error(f"Cannot connect to backend at {BACKEND_URL}. Is it running?")
                except Exception as e:
                    st.error(f"Error: {e}")

with st.sidebar:
    st.header("Status")
    try:
        health = httpx.get(f"{BACKEND_URL}/health", timeout=5)
        if health.status_code == 200:
            st.success("Backend: Connected")
        else:
            st.error(f"Backend: Error {health.status_code}")
    except Exception:
        st.error("Backend: Unreachable")

    st.divider()
    try:
        cats = httpx.get(f"{BACKEND_URL}/api/v1/categories", timeout=5)
        if cats.status_code == 200:
            st.subheader("Categories")
            for cat in cats.json():
                st.code(cat)
    except Exception:
        pass
