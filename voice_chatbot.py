import asyncio
import json
import os
import time
from datetime import datetime

import requests
import streamlit as st
from dotenv import load_dotenv

load_dotenv()


def get_secret(key: str, default: str = "") -> str:
    val = os.getenv(key)
    if val:
        return val
    try:
        if key in st.secrets:
            return str(st.secrets[key])
    except Exception:
        pass
    return default


API_URL_DEFAULT = get_secret("FASTAPI_URL", "http://127.0.0.1:8999").rstrip("/")
GROQ_API_KEY = get_secret("GROQ_API_KEY", "")
GROQ_CHAT_MODEL = get_secret("GROQ_CHAT_MODEL", "llama-3.3-70b-versatile")
GROQ_WHISPER_MODEL = get_secret("GROQ_WHISPER_MODEL", "whisper-large-v3-turbo")

st.set_page_config(
    page_title="REAL-TIME VOICE INTELLIGENCE | Nova Voice AI",
    page_icon="🎙️",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown(
    """
    <style>
      @keyframes emeraldGlow {
        0% { background-position: 0% 50%; }
        50% { background-position: 100% 50%; }
        100% { background-position: 0% 50%; }
      }

      .stApp {
        background:
          radial-gradient(circle at 12% 18%, rgba(52, 211, 153, 0.18), transparent 36%),
          radial-gradient(circle at 88% 12%, rgba(163, 230, 53, 0.14), transparent 38%),
          radial-gradient(circle at 50% 95%, rgba(16, 185, 129, 0.16), transparent 42%),
          linear-gradient(155deg, #06140f 0%, #0b2119 52%, #071914 100%);
        color: #ecfdf5;
      }

      [data-testid="stSidebar"] {
        background: rgba(7, 23, 17, 0.86);
        backdrop-filter: blur(16px);
        border-right: 1px solid rgba(110, 231, 183, 0.18);
      }

      [data-testid="stMetric"] {
        background: rgba(13, 38, 29, 0.72);
        backdrop-filter: blur(14px);
        border: 1px solid rgba(110, 231, 183, 0.30);
        padding: 16px 18px;
        border-radius: 18px;
        box-shadow: 0 12px 28px rgba(0, 0, 0, 0.35), inset 0 1px 0 rgba(167, 243, 208, 0.10);
        transition: transform 0.22s ease, border-color 0.22s ease, box-shadow 0.22s ease;
      }

      [data-testid="stMetric"]:hover {
        transform: translateY(-3px);
        border-color: rgba(110, 231, 183, 0.75);
        box-shadow: 0 16px 34px rgba(52, 211, 153, 0.20);
      }

      div.stButton > button {
        border-radius: 14px;
        border: 1px solid rgba(110, 231, 183, 0.35);
        background: linear-gradient(135deg, rgba(16, 46, 35, 0.88), rgba(22, 61, 45, 0.88));
        color: #d1fae5;
        font-weight: 500;
        backdrop-filter: blur(10px);
        box-shadow: 0 6px 18px rgba(0, 0, 0, 0.28);
        transition: all 0.22s ease;
      }

      div.stButton > button:hover {
        transform: translateY(-2px);
        border-color: #6ee7b7;
        color: #a7f3d0;
        box-shadow: 0 0 18px rgba(110, 231, 183, 0.35);
      }

      div.stButton > button[kind="primary"] {
        background: linear-gradient(135deg, #10b981 0%, #34d399 55%, #84cc16 100%);
        background-size: 200% 200%;
        animation: emeraldGlow 6s ease infinite;
        border: 1px solid rgba(209, 250, 229, 0.35);
        color: #042014;
        font-weight: 700;
        box-shadow: 0 10px 26px rgba(52, 211, 153, 0.34);
      }

      .hero {
        position: relative;
        border: 1.5px solid transparent;
        border-radius: 24px;
        padding: 28px 32px;
        background:
          linear-gradient(125deg, rgba(9, 29, 22, 0.94), rgba(17, 46, 35, 0.92)) padding-box,
          linear-gradient(120deg, #6ee7b7, #34d399, #a3e635, #6ee7b7) border-box;
        background-size: 100% 100%, 300% 300%;
        animation: emeraldGlow 8s ease infinite;
        backdrop-filter: blur(20px);
        box-shadow: 0 20px 45px rgba(0, 0, 0, 0.45);
        margin-bottom: 18px;
      }

      .hero .eyebrow {
        color: #6ee7b7;
        font-size: 12px;
        font-weight: 700;
        letter-spacing: 2.4px;
        text-transform: uppercase;
      }

      .hero h1 {
        color: #f0fdf4;
        font-size: 40px;
        font-weight: 700;
        margin: 6px 0 10px;
        line-height: 1.15;
        text-shadow: 0 4px 20px rgba(110, 231, 183, 0.25);
      }

      .hero p {
        color: #bbf7d0;
        font-size: 15.5px;
        margin-bottom: 0;
      }

      .pill {
        display: inline-block;
        color: #a7f3d0;
        background: rgba(52, 211, 153, 0.15);
        border: 1px solid rgba(110, 231, 183, 0.38);
        padding: 6px 14px;
        border-radius: 999px;
        font-size: 12px;
        font-weight: 600;
        letter-spacing: 0.6px;
        margin-top: 14px;
      }

      .stTabs [data-baseweb="tab-list"] {
        gap: 8px;
        background: rgba(8, 25, 19, 0.72);
        padding: 6px;
        border-radius: 16px;
        border: 1px solid rgba(110, 231, 183, 0.18);
      }

      .stTabs [data-baseweb="tab"] {
        border-radius: 12px;
        padding: 8px 16px;
        color: #bbf7d0;
        font-weight: 500;
      }

      .stTabs [aria-selected="true"] {
        background: linear-gradient(135deg, rgba(16, 185, 129, 0.28), rgba(110, 231, 183, 0.22)) !important;
        color: #ffffff !important;
        border: 1px solid rgba(110, 231, 183, 0.50) !important;
      }
    </style>
    """,
    unsafe_allow_html=True,
)

def get_health(url: str):
    try:
        response = requests.get(f"{url}/health", timeout=2)
        response.raise_for_status()
        return response.json()
    except requests.RequestException:
        return None


def call_chat(url: str, message: str, history: list):
    response = requests.post(
        f"{url}/chat",
        json={"message": message, "history": history},
        timeout=90,
    )
    response.raise_for_status()
    return response.json()


def call_voice(url: str, audio_bytes: bytes, language: str, history: list):
    response = requests.post(
        f"{url}/voice",
        files={"file": ("recording.wav", audio_bytes, "audio/wav")},
        data={"language": language, "history_json": json.dumps(history)},
        timeout=240,
    )
    response.raise_for_status()
    return response.json()


def call_groq_chat_direct(message: str, history: list):
    if not GROQ_API_KEY:
        raise RuntimeError("GROQ_API_KEY missing in Streamlit Secrets or .env")
    start = time.time()
    messages = [
        {
            "role": "system",
            "content": (
                "You are Nova Voice AI, a helpful, concise, and natural conversational voice assistant. "
                "Keep answers clear, structured, and easy to listen to aloud."
            ),
        }
    ]
    for turn in history:
        if turn.get("role") in ("user", "assistant") and turn.get("content"):
            messages.append({"role": turn["role"], "content": turn["content"]})
    messages.append({"role": "user", "content": message})

    resp = requests.post(
        "https://api.groq.com/openai/v1/chat/completions",
        headers={
            "Authorization": f"Bearer {GROQ_API_KEY}",
            "Content-Type": "application/json",
        },
        json={
            "model": GROQ_CHAT_MODEL,
            "messages": messages,
            "temperature": 0.6,
            "max_tokens": 512,
        },
        timeout=60,
    )
    resp.raise_for_status()
    data = resp.json()
    reply = data["choices"][0]["message"]["content"].strip()
    return {
        "reply": reply,
        "model": GROQ_CHAT_MODEL,
        "elapsed_seconds": round(time.time() - start, 2),
    }


def call_groq_voice_direct(audio_bytes: bytes, language: str, history: list):
    if not GROQ_API_KEY:
        raise RuntimeError("GROQ_API_KEY missing in Streamlit Secrets or .env")
    start = time.time()
    form_data = {
        "model": GROQ_WHISPER_MODEL,
        "response_format": "verbose_json",
    }
    if language in ("en", "ur"):
        form_data["language"] = language

    stt_resp = requests.post(
        "https://api.groq.com/openai/v1/audio/transcriptions",
        headers={"Authorization": f"Bearer {GROQ_API_KEY}"},
        files={"file": ("recording.wav", audio_bytes, "audio/wav")},
        data=form_data,
        timeout=120,
    )
    stt_resp.raise_for_status()
    stt_data = stt_resp.json()
    transcript = stt_data.get("text", "").strip()
    detected_lang = stt_data.get("language", language)

    hallucinations = {"you", "you.", "thank you", "thank you.", "thanks for watching", ""}
    if transcript.lower() in hallucinations or len(transcript) < 2:
        return {
            "transcript": transcript or "(No clear speech detected)",
            "reply": "I couldn't hear clear speech. Please check your microphone and speak again.",
            "detected_language": detected_lang,
            "speech_model": GROQ_WHISPER_MODEL,
            "model": GROQ_CHAT_MODEL,
            "elapsed_seconds": round(time.time() - start, 2),
        }

    chat_res = call_groq_chat_direct(transcript, history)
    return {
        "transcript": transcript,
        "reply": chat_res["reply"],
        "detected_language": detected_lang,
        "speech_model": GROQ_WHISPER_MODEL,
        "model": GROQ_CHAT_MODEL,
        "elapsed_seconds": round(time.time() - start, 2),
    }


async def create_speech(text: str, voice: str):
    import edge_tts

    communicate = edge_tts.Communicate(text[:2500], voice)
    chunks = []
    async for item in communicate.stream():
        if item["type"] == "audio":
            chunks.append(item["data"])
    return b"".join(chunks)


if "conversation" not in st.session_state:
    st.session_state.conversation = []
if "last_result" not in st.session_state:
    st.session_state.last_result = {}
if "last_audio" not in st.session_state:
    st.session_state.last_audio = None

with st.sidebar:
    st.markdown("### 🎛️ Mission Control")
    api_url = st.text_input("FastAPI server URL", value=API_URL_DEFAULT).rstrip("/")
    mode = st.radio(
        "Execution Engine",
        ["Auto (Cloud / FastAPI)", "FastAPI Only", "UI Preview"],
        index=0,
    )
    language = st.selectbox(
        "Speech recognition language",
        ["auto", "en", "ur"],
        format_func=lambda x: {"auto": "Auto detect", "en": "English", "ur": "Urdu"}[x],
    )
    speaking = st.toggle("Read AI replies aloud", value=True)
    voice_name = st.selectbox("Voice", ["en-US-AriaNeural", "en-US-GuyNeural"])
    st.caption("Uses local FastAPI when available, or switches seamlessly to Groq Cloud Inference when deployed online.")
    if st.button("🧹 Clear conversation", use_container_width=True):
        st.session_state.conversation = []
        st.session_state.last_result = {}
        st.session_state.last_audio = None
        st.rerun()

health = get_health(api_url) if mode != "UI Preview" else None
use_direct_cloud = (mode == "Auto (Cloud / FastAPI)" and health is None and bool(GROQ_API_KEY))

if health:
    backend_status = "FastAPI Live"
    speech_status = "Whisper (FastAPI)"
elif use_direct_cloud:
    backend_status = "Cloud Engine Live"
    speech_status = "Groq Whisper v3"
elif mode == "UI Preview":
    backend_status = "Preview"
    speech_status = "Preview"
else:
    backend_status = "Offline"
    speech_status = "Unavailable"

st.markdown(
    """<div class="hero">
        <div class="eyebrow">REAL-TIME VOICE INTELLIGENCE</div>
        <h1>Nova Voice AI <span style="color:#55e5d0;">✦</span></h1>
        <p>A real-time conversational voice & text assistant powered by FastAPI, Whisper, Groq LLM, and Edge-TTS.</p>
        <span class="pill">VOICE IN → STT → LLM → VOICE OUT</span>
    </div>""",
    unsafe_allow_html=True,
)

cols = st.columns(3)
cols[0].metric("Backend", backend_status)
cols[1].metric("Conversations", sum(turn["role"] == "user" for turn in st.session_state.conversation))
cols[2].metric("Speech engine", speech_status)

if mode == "FastAPI Only" and health is None:
    st.warning("FastAPI is not connected. Start `app.py` locally or switch Execution Engine to `Auto (Cloud / FastAPI)`.")
elif mode == "Auto (Cloud / FastAPI)" and health is None and not GROQ_API_KEY:
    st.warning("Neither FastAPI nor `GROQ_API_KEY` was detected. Add `GROQ_API_KEY` in `.env` or Streamlit Secrets.")
elif health and not health.get("llm_configured"):
    st.warning("FastAPI is running, but GROQ_API_KEY is missing in the server's .env file.")

tab_chat, tab_voice, tab_api, tab_arch = st.tabs(
    ["💬 AI Chat", "🎙️ Voice Studio", "🔎 API Inspector", "🧠 Architecture"]
)

with tab_chat:
    st.subheader("Your AI conversation")
    st.caption("Ask via text or switch to Voice Studio for hands-free audio interaction.")
    for turn in st.session_state.conversation:
        with st.chat_message(turn["role"]):
            st.markdown(turn["content"])

    samples = st.columns(3)
    prompts = [
        "Explain FastAPI to a 10-year-old.",
        "How can a company use a voice AI assistant?",
        "What is the difference between client and server?",
    ]
    pressed = None
    for col, prompt in zip(samples, prompts):
        if col.button(prompt, use_container_width=True):
            pressed = prompt

    typed = st.chat_input("Ask Nova something interesting...")
    question = typed or pressed
    if question:
        history = st.session_state.conversation[-6:]
        st.session_state.conversation.append({"role": "user", "content": question})
        try:
            if mode == "UI Preview":
                result = {
                    "reply": "This is a front-end preview mode.",
                    "model": "preview",
                    "elapsed_seconds": 0,
                }
            elif health:
                with st.spinner("Calling FastAPI /chat..."):
                    result = call_chat(api_url, question, history)
            elif use_direct_cloud:
                with st.spinner("Nova is thinking..."):
                    result = call_groq_chat_direct(question, history)
            else:
                raise RuntimeError("No active backend or GROQ_API_KEY configured.")

            st.session_state.last_result = result
            st.session_state.conversation.append({"role": "assistant", "content": result["reply"]})
            st.rerun()
        except Exception as error:
            st.error(f"Request failed: {error}")

with tab_voice:
    left, right = st.columns([1.1, 0.9], gap="large")
    with left:
        st.subheader("Record your voice")
        st.write("Speak naturally. Nova records WAV audio, transcribes it with Whisper, and responds with voice.")
        audio_input = st.audio_input("Record a voice question", sample_rate=16000)
        if audio_input:
            st.audio(audio_input)

        can_run_voice = (mode == "UI Preview") or bool(health) or use_direct_cloud
        button_disabled = (not audio_input) or (not can_run_voice)

        if st.button("✨ Transcribe and ask Nova", disabled=button_disabled, type="primary", use_container_width=True):
            history = st.session_state.conversation[-6:]
            try:
                if mode == "UI Preview":
                    result = {
                        "transcript": "Example: Can AI help my business?",
                        "reply": "This is the sample preview.",
                        "detected_language": "en",
                        "speech_model": "preview",
                        "elapsed_seconds": 0,
                        "model": "preview",
                    }
                elif health:
                    with st.spinner("FastAPI Whisper is transcribing, then the LLM will answer..."):
                        result = call_voice(api_url, audio_input.getvalue(), language, history)
                elif use_direct_cloud:
                    with st.spinner("Transcribing audio & generating response..."):
                        result = call_groq_voice_direct(audio_input.getvalue(), language, history)
                else:
                    raise RuntimeError("No active backend or GROQ_API_KEY configured.")
            except Exception as error:
                st.error(f"Voice request failed: {error}")
                st.stop()

            st.session_state.last_result = result
            st.session_state.conversation.append({"role": "user", "content": result["transcript"]})
            st.session_state.conversation.append({"role": "assistant", "content": result["reply"]})
            st.session_state.last_audio = None
            if speaking:
                try:
                    with st.spinner("Generating spoken reply..."):
                        st.session_state.last_audio = asyncio.run(create_speech(result["reply"], voice_name))
                except Exception:
                    st.info("Online voice playback was unavailable. The text answer still works.")

    with right:
        st.subheader("Latest voice result")
        latest = st.session_state.last_result
        if latest.get("transcript"):
            st.markdown("**Whisper heard:**")
            st.info(latest["transcript"])
            st.markdown("**Nova replied:**")
            st.success(latest.get("reply", ""))
            if st.session_state.last_audio:
                st.audio(st.session_state.last_audio, format="audio/mp3")
            st.caption(f"Detected: {latest.get('detected_language')} | Duration: {latest.get('elapsed_seconds')} sec")
        else:
            st.info("Record a short question and submit it to see transcription and an AI reply here.")

with tab_api:
    st.subheader("Watch the integration")
    st.caption("Inspect the live FastAPI endpoints or latest JSON payload.")
    st.link_button("Open FastAPI Interactive Docs ↗", f"{api_url}/docs")
    st.code(f"GET  {api_url}/health\nPOST {api_url}/chat\nPOST {api_url}/voice", language="http")

    if health:
        st.markdown("**Latest `/health` JSON response**")
        st.json(health)
    else:
        st.caption("FastAPI `/health` status will appear here when connected to the backend.")

    if st.session_state.last_result:
        st.markdown("**Latest AI API response (JSON)**")
        st.json(st.session_state.last_result)

    st.markdown("**Example `/chat` request body:**")
    st.code(
        """{
  "message": "What is FastAPI?",
  "history": []
}""",
        language="json",
    )

with tab_arch:
    st.subheader("One AI architecture, local or cloud deployment")
    st.code(
        "CLIENT: Streamlit Web App\n"
        "           │\n"
        "           ├──▶ [Local Mode] FastAPI (app.py) -> Faster-Whisper + Groq + Edge-TTS\n"
        "           └──▶ [Cloud Mode] Groq Whisper v3 + Groq LLM + Edge-TTS",
        language="text",
    )
    st.info(
        "In local development, Streamlit routes requests through the decoupled FastAPI backend. "
        "When deployed online, it can switch to cloud inference while keeping the same UI."
    )
    st.info("In local development, Streamlit routes requests through the decoupled FastAPI backend. When deployed to Streamlit Community Cloud, it seamlessly switches to direct Groq cloud inference.")

st.divider()
st.caption(f"Nova Voice AI ✦ | {datetime.now().year} | FastAPI + Whisper + Groq + Edge-TTS")
