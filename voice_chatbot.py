

import asyncio
import json
import os
from datetime import datetime

import requests
import streamlit as st
from dotenv import load_dotenv

load_dotenv()

API_URL_DEFAULT = os.getenv("FASTAPI_URL", "http://127.0.0.1:8999").rstrip("/")

st.set_page_config(
    page_title="REAL-TIME VOICE INTELLIGENCE | Nova Voice AI",
    page_icon="🎙️",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown(
    """
    <style>
      .stApp {background: linear-gradient(145deg,#071222 0%,#101a31 48%,#0b2030 100%); color: #edf4ff;}
      [data-testid="stSidebar"] {background: #0b1528;}
      [data-testid="stMetric"] {background:#13243a;border:1px solid #244059;padding:15px;border-radius:15px;}
      div.stButton > button {border-radius:12px;border:1px solid #2d5369;background:#11283b;color:#e3f5ff;}
      div.stButton > button:hover {border-color:#40e0c4;color:#40e0c4;}
      .hero {border:1px solid #2a5a65;border-radius:22px;padding:27px 30px;
             background:linear-gradient(105deg,#13334a,#20254f);margin-bottom:16px;}
      .hero .eyebrow {color:#67ebd1;font-size:13px;font-weight:700;letter-spacing:2px;}
      .hero h1 {color:#fff;font-size:39px;margin:5px 0 8px;line-height:1.2;}
      .hero p {color:#b7ccdf;font-size:15px;margin-bottom:0;}
      .pill {display:inline-block;color:#aaf3e9;border:1px solid #357377;
             padding:5px 11px;border-radius:99px;font-size:12px;margin-top:12px;}
    </style>
    """,
    unsafe_allow_html=True,
)


def get_health(url: str):
    try:
        response = requests.get(f"{url}/health", timeout=3)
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
    api_url = st.text_input("FastAPI server URL", value=API_URL_DEFAULT)
    api_url = api_url.rstrip("/")
    mode = st.radio("Demo environment", ["Live API", "UI Preview"], horizontal=True)
    language = st.selectbox("Speech recognition language", ["auto", "en", "ur"],
                            format_func=lambda x: {"auto": "Auto detect", "en": "English", "ur": "Urdu"}[x])
    speaking = st.toggle("Read AI replies aloud", value=True)
    voice_name = st.selectbox("Voice", ["en-US-AriaNeural", "en-US-GuyNeural"])
    st.caption("The spoken reply uses optional online Edge TTS. Microphone transcription uses local open-source Whisper on the backend.")
    if st.button("🧹 Clear conversation", use_container_width=True):
        st.session_state.conversation = []
        st.session_state.last_result = {}
        st.session_state.last_audio = None
        st.rerun()

health = get_health(api_url) if mode == "Live API" else None

st.markdown(
    """<div class="hero">
        <div class="eyebrow">REAL-TIME VOICE INTELLIGENCE</div>
        <h1>Nova Voice AI <span style="color:#55e5d0;">✦</span></h1>
        <p>A premium customer-facing AI application powered by a separate FastAPI backend.</p>
        <span class="pill">VOICE IN → API → AI → VOICE OUT</span>
    </div>""",
    unsafe_allow_html=True,
)

cols = st.columns(3)
cols[0].metric("Backend", "Connected" if health else ("Preview" if mode == "UI Preview" else "Offline"))
cols[1].metric("Conversations", sum(turn["role"] == "user" for turn in st.session_state.conversation))
cols[2].metric("Speech engine", "Whisper / Local")

if mode == "Live API" and health is None:
    st.warning("FastAPI is not connected yet. Start `app.py` in another terminal, or select UI Preview to explore the existing client.")
elif health and not health.get("llm_configured"):
    st.warning("FastAPI is running, but GROQ_API_KEY is missing in the server's .env file.")

tab_chat, tab_voice, tab_api, tab_arch = st.tabs(
    ["💬 AI Chat", "🎙️ Voice Studio", "🔎 API Inspector", "🧠 Architecture"]
)

with tab_chat:
    st.subheader("Your AI conversation")
    st.caption("This is the CLIENT. It never calls Groq directly. It sends text to the FastAPI /chat endpoint.")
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
                    "reply": (
                        "This is a front-end preview. In Live API mode, your question "
                        "will travel to /chat, where the server calls the AI model "
                        "and sends back a JSON answer."
                    ),
                    "model": "preview",
                    "elapsed_seconds": 0,
                }
            else:
                with st.spinner("Calling FastAPI /chat..."):
                    result = call_chat(api_url, question, history)
            st.session_state.last_result = result
            st.session_state.conversation.append({"role": "assistant", "content": result["reply"]})
            st.rerun()
        except requests.RequestException as error:
            st.error(f"API call failed: {error}")

with tab_voice:
    left, right = st.columns([1.1, 0.9], gap="large")
    with left:
        st.subheader("Record your voice")
        st.write("Speak naturally. Streamlit records a WAV file, and your FastAPI backend sends it to Whisper.")
        audio_input = st.audio_input("Record a voice question", sample_rate=16000)
        if audio_input:
            st.audio(audio_input)
        button_disabled = not audio_input or (mode == "Live API" and not health)
        if st.button("✨ Transcribe and ask Nova", disabled=button_disabled, type="primary", use_container_width=True):
            history = st.session_state.conversation[-6:]
            if mode == "UI Preview":
                result = {
                    "transcript": "Example: Can AI help my school?",
                    "reply": "This is the sample client preview. Start FastAPI to get a real Whisper transcription and live AI reply.",
                    "detected_language": "en",
                    "speech_model": "preview",
                    "elapsed_seconds": 0,
                    "model": "preview",
                }
            else:
                try:
                    with st.spinner("Whisper is transcribing, then the LLM will answer..."):
                        result = call_voice(api_url, audio_input.getvalue(), language, history)
                except requests.RequestException as error:
                    st.error(f"Voice API request failed: {error}")
                    st.stop()
            st.session_state.last_result = result
            st.session_state.conversation.append({"role": "user", "content": result["transcript"]})
            st.session_state.conversation.append({"role": "assistant", "content": result["reply"]})
            st.session_state.last_audio = None
            if speaking:
                try:
                    with st.spinner("Generating spoken reply..."):
                        st.session_state.last_audio = asyncio.run(create_speech(result["reply"], voice_name))
                except Exception as error:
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
    st.caption("Try the live server's automatically generated API testing page.")
    st.link_button("Open FastAPI Interactive Docs ↗", f"{api_url}/docs")
    st.code(f"GET  {api_url}/health\nPOST {api_url}/chat\nPOST {api_url}/voice", language="http")
    if health:
        st.write("**Latest /health JSON response**")
        st.json(health)
    if st.session_state.last_result:
        st.write("**Latest AI API response (JSON)**")
        st.json(st.session_state.last_result)
    st.markdown("**Example /chat request body:**")
    st.code('''{
  "message": "What is FastAPI?",
  "history": []
}''', language="json")

with tab_arch:
    st.subheader("One AI backend, many future client applications")
    st.code(
        "CLIENT: Streamlit / Website / Android\n"
        "           | HTTP request\n"
        "           v\n"
        "SERVER: FastAPI app.py\n"
        "           | /voice -> local Whisper STT\n"
        "           | /chat  -> Groq AI\n"
        "           v\n"
        "        JSON response\n"
        "           |\n"
        "           v\n"
        "CLIENT: Text + optional spoken audio",
        language="text",
    )
    st.info("The backend is a separate reusable service. A mobile app or another company's website can call the same endpoints if networking, authentication, and permissions are configured correctly.")
    st.warning("For classroom use, the API stays on localhost. Before internet deployment add authentication, rate limits, HTTPS, privacy controls and proper production hosting.")

st.divider()
st.caption(f"Nova Voice AI ✦ | Educational prototype | {datetime.now().year} | Local Whisper + FastAPI + Groq + optional online speech synthesis")
