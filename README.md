# ✦ Nova Voice AI — Real-Time Conversational Voice Agent

A decoupled, low-latency AI voice assistant engineered with a **FastAPI** backend and a **Streamlit** frontend. **Nova Voice AI** captures spoken or typed queries, transcribes speech via **Faster-Whisper**, generates contextual responses using **Groq LLM inference**, and synthesizes natural-sounding voice replies through **Edge-TTS**.

---

## 🏗️ System Architecture

The application separates the inference engine from the user interface so the backend API can independently power web apps, mobile clients, or telephony integrations.

```text
[ Streamlit UI ]  ──(Audio/Text)──▶  [ FastAPI Backend ]
                                           │
                      ┌────────────────────┼────────────────────┐
                      ▼                    ▼                    ▼
              [ Faster-Whisper ]     [ Groq LLM API ]     [ Edge-TTS ]
              (Speech-to-Text)      (Reasoning Engine)   (Text-to-Speech)

```

---

## ✨ Key Features

* **Real-Time Voice & Text Modes:** Supports live microphone audio recording (`WAV`) alongside standard text chat.
* **High-Speed Speech Transcription:** Powered by **Faster-Whisper** for accurate local speech-to-text conversion with language detection.
* **Ultra-Low Latency Reasoning:** Integrates the **Groq API** for near-instant conversational responses.
* **Neural Voice Synthesis:** Converts assistant replies back into natural audio playback using **Edge-TTS**.
* **Decoupled REST API:** Built on **FastAPI** with interactive Swagger documentation (`/docs`), built-in API inspection, and architecture diagnostics.

---

## 🛠️ Tech Stack

| Layer | Technology |
| --- | --- |
| **Backend Framework** | FastAPI, Uvicorn |
| **Frontend Interface** | Streamlit |
| **Speech-to-Text (STT)** | Faster-Whisper |
| **LLM Inference** | Groq API |
| **Text-to-Speech (TTS)** | Edge-TTS |
| **Language & Environment** | Python 3.11, `python-dotenv` |

---

## 📁 Project Structure

```text
nova-voice-ai/
├── app.py                 # FastAPI backend server (STT, LLM, TTS endpoints)
├── voice_chatbot.py       # Streamlit frontend interface (Voice Studio & AI Chat)
├── requirements.txt       # Python dependencies
├── .gitignore             # Excludes .env, venv/, and cache files
└── README.md              # Project documentation

```

---

## 🚀 Getting Started

### 1. Clone the Repository

```bash
git clone [https://github.com/zohaib-ahmed-khan/Nova-Voice-AI.git](https://github.com/zohaib-ahmed-khan/Nova-Voice-AI.git)
cd nova-voice-ai

```

### 2. Create & Activate a Virtual Environment

```bash
# Windows
python -m venv venv
venv\Scripts\activate

# macOS / Linux
python3 -m venv venv
source venv/bin/activate

```

### 3. Install Dependencies

```bash
pip install -r requirements.txt

```

### 4. Configure Environment Variables

Create a `.env` file in the root directory and add your Groq API key:

```env
GROQ_API_KEY=your_groq_api_key_here

```

### 5. Run the Application

Open **two separate terminals** with your virtual environment activated:

**Terminal 1 — Start the FastAPI Backend:**

```bash
python -m uvicorn app:app --reload --host 127.0.0.1 --port 8999

```

*API Docs available at:* `http://127.0.0.1:8999/docs`

**Terminal 2 — Start the Streamlit Frontend:**

```bash
streamlit run voice_chatbot.py

```

---

## 💡 Real-World Use Cases

* **E-Commerce Voice Shopping Assistant:** Hands-free product discovery, size/budget filtering, and catalog recommendations.
* **Automated B2B Lead Qualification & Receptionist:** 24/7 inbound voice screening, FAQ handling, and client intake.
* **Customer Support Automation:** Instant spoken technical assistance for service agencies and SaaS platforms.

---

## 👨‍💻 Author

**Zohaib Ahmed Khan**

Data Science | AI Engineer
