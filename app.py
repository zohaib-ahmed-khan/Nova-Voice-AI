"""Aicademy 360 | FastAPI backend for the Voice AI classroom demo.

Start with: python -m uvicorn app:app --reload --host 127.0.0.1 --port 8999
Try the API at: http://127.0.0.1:8999/docs
"""

import os
import json
import tempfile
from functools import lru_cache
from pathlib import Path
from time import perf_counter

from dotenv import load_dotenv
from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from pydantic import BaseModel, Field


# STEP 1: Load configuration from a .env file.
# Why? API keys belong on the SERVER, never in the Streamlit client.
load_dotenv()

GROQ_MODEL = os.getenv("GROQ_MODEL", "openai/gpt-oss-120b")
WHISPER_MODEL = os.getenv("WHISPER_MODEL", "tiny")
MAX_AUDIO_BYTES = 12 * 1024 * 1024


# STEP 2: Create the FastAPI application.
# The automatic interactive API documentation is available at /docs.
app = FastAPI(
    title="REAL-TIME VOICE INTELLIGENCE | Voice AI API",
    description="A simple REST API that connects a client app to Whisper and a Groq-powered LLM.",
    version="1.0.0",
)


# STEP 3: Describe the JSON that the /chat endpoint expects.
# Pydantic checks types and generates an example schema for /docs.
class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=1500)
    history: list[dict[str, str]] = Field(default_factory=list)


# STEP 4: Keep the AI model call in one reusable function.
# Both /chat and /voice use this SAME function: reuse is the benefit of an API.
def generate_reply(message: str, history: list[dict[str, str]] | None = None) -> dict:
    api_key = os.getenv("GROQ_API_KEY")
    if not api_key:
        raise HTTPException(status_code=503, detail="GROQ_API_KEY is missing on the server. Add it to .env.")

    # Import on first use so /health and /docs work before model setup.
    from groq import Groq

    messages = [
        {
            "role": "system",
            "content": (
                "You are Aicademy 360's friendly, accurate, educational voice assistant. "
                "Answer clearly and briefly, using simple words. "
                "You can respond in English or Roman Urdu if the user chooses. "
                "Do not pretend that you searched the internet or accessed private files."
            ),
        }
    ]

    # Only a few previous turns are sent to avoid an endlessly growing prompt.
    for turn in (history or [])[-6:]:
        role = turn.get("role")
        content = turn.get("content")
        if role in ("user", "assistant") and isinstance(content, str):
            messages.append({"role": role, "content": content[:1500]})

    messages.append({"role": "user", "content": message})

    try:
        client = Groq(api_key=api_key)
        response = client.chat.completions.create(
            model=GROQ_MODEL,
            messages=messages,
            temperature=0.3,
            max_completion_tokens=500,
        )
    except Exception as exc:
        # Do not expose API keys or full SDK request details in client errors.
        raise HTTPException(status_code=502, detail="AI provider failed. Check the server terminal and API settings.") from exc

    answer = response.choices[0].message.content or "I could not generate an answer."
    usage = getattr(response, "usage", None)
    return {
        "reply": answer,
        "model": GROQ_MODEL,
        "input_tokens": getattr(usage, "prompt_tokens", None),
        "output_tokens": getattr(usage, "completion_tokens", None),
    }


# STEP 5: Open-source speech recognition using faster-whisper.
# First use downloads model files once, then local transcription runs on CPU.
@lru_cache(maxsize=1)
def load_whisper_model():
    from faster_whisper import WhisperModel
    return WhisperModel(WHISPER_MODEL, device="cpu", compute_type="int8")


def speech_to_text(audio_bytes: bytes, suffix: str, language: str) -> tuple[str, str]:
    temporary_path = None
    try:
        with tempfile.NamedTemporaryFile(suffix=suffix, delete=False) as temporary_file:
            temporary_file.write(audio_bytes)
            temporary_path = temporary_file.name

        whisper = load_whisper_model()
        segments, info = whisper.transcribe(
            temporary_path,
            beam_size=2,
            language=None if language == "auto" else language,
        )
        # segments is a generator. We must loop to actually transcribe audio.
        transcript = " ".join(segment.text.strip() for segment in segments).strip()
        return transcript, info.language
    finally:
        if temporary_path:
            Path(temporary_path).unlink(missing_ok=True)


# STEP 6: GET is commonly used to READ information.
# This endpoint is the first, easiest test students can run in a browser.
@app.get("/health")
def health():
    return {
        "status": "ok",
        "service": "Aicademy 360 Voice AI API",
        "llm_configured": bool(os.getenv("GROQ_API_KEY")),
        "speech_model": f"Whisper {WHISPER_MODEL} (local CPU, downloaded on first use)",
    }


# STEP 7: POST sends new data to the server in JSON form.
# It validates the input, asks Groq, and returns a JSON response.
@app.post("/chat")
def chat(request: ChatRequest):
    start = perf_counter()
    result = generate_reply(request.message, request.history)
    result["elapsed_seconds"] = round(perf_counter() - start, 2)
    return result


# STEP 8: POST /voice accepts an actual microphone recording.
# Client WAV audio -> Whisper transcript -> Groq answer -> JSON response.
@app.post("/voice")
def voice(
    file: UploadFile = File(...),
    language: str = Form("auto"),
    history_json: str = Form("[]"),
):
    start = perf_counter()

    if language not in ("auto", "en", "ur"):
        raise HTTPException(status_code=422, detail="language must be auto, en, or ur")

    supported_types = {"audio/wav", "audio/x-wav", "audio/wave", "audio/mpeg", "audio/mp3"}
    if file.content_type not in supported_types:
        raise HTTPException(status_code=415, detail="Send a WAV or MP3 audio file.")

    # Reject large uploads before transcription to protect local resources.
    audio_bytes = file.file.read(MAX_AUDIO_BYTES + 1)
    if not audio_bytes:
        raise HTTPException(status_code=400, detail="The audio recording was empty.")
    if len(audio_bytes) > MAX_AUDIO_BYTES:
        raise HTTPException(status_code=413, detail="Audio is too large. Keep it below 12 MB.")

    try:
        history = json.loads(history_json)
        if not isinstance(history, list):
            raise ValueError("history must be a list")
    except (json.JSONDecodeError, ValueError):
        raise HTTPException(status_code=422, detail="history_json must be a JSON list.")

    suffix = ".mp3" if file.content_type in ("audio/mpeg", "audio/mp3") else ".wav"
    try:
        transcript, detected_language = speech_to_text(audio_bytes, suffix, language)
    except Exception as exc:
        raise HTTPException(status_code=500, detail="Speech recognition failed. See backend terminal.") from exc

    if not transcript:
        raise HTTPException(status_code=422, detail="No speech was detected. Please try a clearer recording.")

    result = generate_reply(transcript[:1500], history)
    result.update(
        {
            "transcript": transcript,
            "detected_language": detected_language,
            "speech_model": WHISPER_MODEL,
            "elapsed_seconds": round(perf_counter() - start, 2),
        }
    )
    return result


# The FastAPI development server is started from the terminal using uvicorn.
# This file intentionally does not start Streamlit. They are separate programs.
