# VOXAI — Intelligent Voice Assistant

> **Your Voice. Your Intelligence.**

![VOXAI Logo](assets/logo.png)

## 1. Project Title & Introduction

**VOXAI** is an end-to-end, voice-in, voice-out AI assistant built with Python 3.12, Streamlit, and the official OpenAI API. Speak into your microphone or upload a real audio clip—VOXAI transcribes your speech, generates a context-aware answer with a real LLM, synthesizes natural spoken audio, plays it directly in the browser, and measures per-stage pipeline latency in real time.

## 2. Project Overview

VOXAI implements a modular, production-structured 3-stage AI voice pipeline designed for an AI internship assignment and portfolio demonstration:

- **Zero fake data or mocked AI responses in runtime paths.** Every transcription, LLM answer, and spoken reply is produced by real OpenAI API calls.
- **Full transparency on latency.** STT, LLM, and TTS durations are timed independently alongside total wall-clock end-to-end latency and non-API overhead.
- **Resilient failure handling.** Invalid/empty/corrupted audio fails cleanly before hitting any API; STT or LLM failures halt the pipeline safely; TTS failures preserve and display the real LLM text response.
- **Future-ready TTS provider abstraction.** Includes both REST `/v1/audio/speech` (`gpt-4o-mini-tts`) and the WebSocket **Realtime API** replacement path (`gpt-realtime-2.1-mini`) ahead of OpenAI's scheduled **January 6, 2027** shutdown of legacy `/v1/audio/speech` models.

## 3. Features

- **Home Dashboard**: VOXAI branding, live API configuration badge, KPI cards (total conversations, total processing time, average response time, successful requests), active pipeline architecture view, and quick-start navigation button.
- **Voice Assistant**:
  - Real audio file upload with format, size, duration, and container-header validation (`WAV`, `MP3`, `M4A`, `OGG`, `WebM`, `FLAC`, `MPEG`, `MPGA`, `MP4`).
  - Live browser microphone recording (`st.audio_input`, 16 kHz mono WAV).
  - Input preview player and real RMS amplitude waveform visualization for WAV audio.
  - Step-by-step live processing status (`Validate → STT → LLM → TTS`).
  - Styled transcription and AI response cards.
  - Built-in audio player and downloadable generated speech reply.
  - Runtime controls for TTS voice (all 13 built-in voices), LLM model, reasoning effort, and TTS provider (`speech` vs `realtime`).
- **Conversation History**: Session-scoped turn history showing user transcript, AI reply, timestamp, input source, latency pills, audio playback, download button, and clear history control.
- **Performance Analytics**: Plotly charts comparing STT, LLM, TTS, summed stage latency, and wall-clock end-to-end latency per turn, average stage share donut chart, raw timing table, and automated bottleneck analysis with practical optimization tips.

## 4. Technology Stack

- **Language:** Python 3.12 (`.venv` isolated environment)
- **Web UI:** Streamlit (`>=1.50.0`) with custom dark navy / violet / electric-blue SaaS theme
- **AI APIs:** Official `openai` Python SDK (`3.76.1` installed):
  - **STT:** `gpt-transcribe` via `POST /v1/audio/transcriptions`
  - **LLM:** `gpt-6-luna` via `POST /v1/responses` (Responses API)
  - **TTS (Default today):** `gpt-4o-mini-tts` via `POST /v1/audio/speech` *(scheduled shutdown: 2027-01-06)*
  - **TTS (Replacement path):** `gpt-realtime-2.1-mini` via `wss://api.openai.com/v1/realtime` (`websockets`)
- **Analytics & Data:** Plotly, Pandas, NumPy
- **Configuration & Logging:** `python-dotenv`, Python `logging`
- **Testing:** `pytest`, Streamlit `AppTest`

## 5. Architecture Diagram

```mermaid
flowchart LR
    U[User Voice / Audio File] --> V[audio_utils.py<br/>Validation & Waveform]
    V -->|Valid Audio| STT[speech_to_text.py<br/>OpenAI gpt-transcribe]
    STT -->|Real Transcript| LLM[llm_engine.py<br/>OpenAI Responses API<br/>gpt-6-luna]
    CTX[(ConversationManager<br/>Session Context)] --> LLM
    LLM -->|Real Text Reply| TTS[text_to_speech.py<br/>REST /v1/audio/speech<br/>or Realtime WebSocket]
    TTS -->|Playable Audio| OUT[Streamlit Player + Download<br/>generated_audio/]
    V -.-> PERF[performance.py<br/>Stage & Wall-Clock Metrics]
    STT -.-> PERF
    LLM -.-> PERF
    TTS -.-> PERF
    PERF --> ANA[Plotly Analytics Dashboard]
```

## 6. Complete STT → LLM → TTS Workflow

1. **Input & Validation:** Accepts microphone recording (`st.audio_input`) or uploaded file. Validates non-empty payload, allowlisted extension, size limits, container magic bytes, and WAV header/minimum duration before making any API call.
2. **Speech-to-Text (`src/speech_to_text.py`):** Writes audio to a safe temporary file, calls `client.audio.transcriptions.create(model=stt_model, file=...)`, cleans up the temp file immediately in a `finally` block, rejects empty/punctuation-only transcripts, and records `stt_ms`.
3. **LLM Processing (`src/llm_engine.py`):** Sends recent conversation history plus the real transcript to `client.responses.create(model=llm_model, instructions=..., input=..., reasoning=...)` and records `llm_ms`.
4. **Text-to-Speech (`src/text_to_speech.py`):**
   - When `OPENAI_TTS_PROVIDER=speech`, calls `client.audio.speech.create(...)` with `gpt-4o-mini-tts` and returns MP3 bytes.
   - When `OPENAI_TTS_PROVIDER=realtime`, connects to `wss://api.openai.com/v1/realtime?model=gpt-realtime-2.1-mini`, collects streamed 24 kHz PCM16 audio deltas, converts them to playable WAV bytes using `pcm16_to_wav_bytes()`, and saves safely to `generated_audio/`.
   - Records `tts_ms`. If TTS fails, the real LLM text response is still preserved and displayed.
5. **Central Orchestration (`src/voice_pipeline.py`):** Executes the full pipeline, enforces stage short-circuiting on errors, and returns a structured `PipelineResult` containing transcripts, replies, audio bytes, and independent `StageTiming` metrics.

## 7. Project Folder Structure

```text
VOXAI/
├── app.py                        # Streamlit entry point, sidebar nav, session init
├── config.py                     # Env-driven Settings, model defaults, logging setup
├── pyproject.toml                # pytest configuration
├── requirements.txt              # Project dependencies
├── .env.example                  # Safe placeholder environment template
├── .gitignore                    # Excludes .env, .venv, caches, generated audio
├── README.md
│
├── src/
│   ├── __init__.py
│   ├── audio_utils.py            # Validation, magic bytes, waveform, PCM->WAV, temp files
│   ├── conversation_manager.py   # Session history & LLM multi-turn context builder
│   ├── llm_engine.py             # OpenAI Responses API integration
│   ├── performance.py            # StageTiming, bottleneck logic, DataFrame helpers
│   ├── speech_to_text.py         # OpenAI Transcription API & error mapping
│   ├── text_to_speech.py         # Speech API + Realtime API WebSocket TTS providers
│   └── voice_pipeline.py         # Central STT -> LLM -> TTS orchestrator
│
├── components/
│   ├── __init__.py
│   ├── styles.py                 # Midnight-navy / cyan / blue / violet CSS & Plotly theme
│   ├── orb.py                    # Animated glowing HTML5 Canvas AI orb (5 real states)
│   ├── dashboard.py              # Home page
│   ├── voice_interface.py        # Primary orb-centric Voice Assistant chat screen
│   ├── history.py                # Conversation History page
│   ├── analytics.py              # Performance Analytics page
│   └── settings_view.py          # Runtime Voice, Model, Provider & Env Status page
│
├── assets/
│   └── logo.png                  # VOXAI vector-style waveform icon
│
├── tests/
│   ├── test_audio_utils.py       # Audio validation, waveform & file-handling tests
│   ├── test_performance.py       # Latency math, bottleneck & history tests
│   └── test_pipeline.py          # Mocked STT/LLM/TTS & error-handling tests
│
├── generated_audio/
│   └── .gitkeep                  # Runtime TTS outputs (git-ignored)
│
└── docs/
    └── screenshots/
        └── .gitkeep              # Capture UI screenshots here for portfolio
```

## 8. Installation Instructions (macOS / Python 3.12)

```bash
cd /Users/mallimpallilohith/Documents/Intern/VOXAI

# Create isolated Python 3.12 virtual environment
/opt/homebrew/bin/python3.12 -m venv .venv

# Activate virtual environment
source .venv/bin/activate

# Install dependencies
pip install -r requirements.txt
```

## 9. API Key Configuration

1. Copy `.env.example` to `.env`:
   ```bash
   cp .env.example .env
   ```
2. Open `.env` and set your real key:
   ```env
   OPENAI_API_KEY=sk-...
   ```
3. **Security Guarantees:**
   - API keys are never hardcoded, logged, printed, or displayed in the UI.
   - `.env` and `generated_audio/*` (except `.gitkeep`) are excluded in `.gitignore`.
   - Error details are sanitized to redact any `sk-...` tokens.

### Switching to the Realtime API TTS Replacement (Required by Jan 6, 2027)

When you want to stop using `/v1/audio/speech` (`gpt-4o-mini-tts`), simply update `.env`:

```env
OPENAI_TTS_PROVIDER=realtime
OPENAI_TTS_REALTIME_MODEL=gpt-realtime-2.1-mini
```

You can also toggle between `speech` and `realtime` live inside the **Voice & Model Settings** expander on the Voice Assistant page.

## 10. How to Run the Application

```bash
source .venv/bin/activate
streamlit run app.py
```

The app opens in your browser (typically `http://localhost:8501`).

## 11. Screenshots

> Capture real screenshots from your running app and place them in `docs/screenshots/`:

- `docs/screenshots/home_dashboard.png` — *Home Dashboard (pending capture)*
- `docs/screenshots/voice_assistant.png` — *Voice Assistant with transcription & playback (pending capture)*
- `docs/screenshots/conversation_history.png` — *Conversation History view (pending capture)*
- `docs/screenshots/performance_analytics.png` — *Performance Analytics Plotly dashboard (pending capture)*

## 12. Latency Measurement Methodology

Every pipeline run uses `time.perf_counter()` (monotonic high-resolution clock):

- **STT Time (`stt_ms`):** Duration of the OpenAI Transcription API call.
- **LLM Time (`llm_ms`):** Duration of the OpenAI Responses API call.
- **TTS Time (`tts_ms`):** Duration of the speech synthesis call (`speech` REST or `realtime` WebSocket).
- **Total Stage Latency (`total_stage_ms`):**

  `Total Latency = STT Time + LLM Time + TTS Time`

- **Wall-Clock End-to-End (`wall_clock_ms`):** Measured independently around the entire `run_voice_pipeline()` call.
- **Overhead (`overhead_ms`):** `max(0, wall_clock_ms - total_stage_ms)`, capturing validation, temp-file I/O, and client/network overhead.
- **Bottleneck Stage:** Stage with the highest average share of `total_stage_ms` across successful runs.

## 13. Actual Performance Results

*No live OpenAI API benchmark has been executed yet because `OPENAI_API_KEY` is not configured in this environment.* After adding your key to `.env`, run a clear voice clip in VOXAI and record the real measured values from the **Performance Analytics** page below:

| Test Sample | STT Model (`gpt-transcribe`) | LLM Model (`gpt-6-luna`) | TTS Model | STT (ms) | LLM (ms) | TTS (ms) | Stage Sum (ms) | Wall Clock (ms) | Bottleneck |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| *Pending live run* | `gpt-transcribe` | `gpt-6-luna` | `gpt-4o-mini-tts` | — | — | — | — | — | — |

## 14. Error Handling

VOXAI handles all common user and API failure modes without crashing:

| Condition | Behavior |
| --- | --- |
| Missing or placeholder API key | Stops before API calls with clear `.env` setup instructions |
| Invalid API key (`AuthenticationError`) | Safe, human-readable auth error message |
| Rate limit / quota (`RateLimitError`) | Clear quota/rate-limit guidance |
| Connection / timeout failure | Timeout/connectivity message with no partial fake output |
| Empty, oversized, or unsupported audio | Caught by `audio_utils.validate_audio_bytes()` before API calls |
| Corrupted header or too-short clip | Caught via magic-byte and WAV stream inspection (including `RuntimeError`) |
| Unclear / silent speech (empty transcription) | Halts pipeline before LLM/TTS; prompts user to re-record clearly |
| LLM failure | Halts pipeline before TTS; never substitutes canned text |
| TTS failure | Preserves and displays the real LLM text response with warning |
| Browser audio playback error | Gracefully falls back while keeping download button active |

## 15. Testing Instructions

Automated unit tests mock external OpenAI API calls so they run instantly without paid API credits:

```bash
source .venv/bin/activate
pytest -v
```

Latest verified test run: **31 passed in 0.42s** (covering `test_audio_utils.py`, `test_performance.py`, and `test_pipeline.py`).

All four Streamlit pages and navigation flows were also smoke-tested headlessly via `streamlit.testing.v1.AppTest` with zero exceptions.

### Manual Live End-to-End Test (once `.env` is configured)

1. Run `streamlit run app.py`.
2. Record or upload a clear 3–5 second question (e.g., *"What are three key principles of good API design?"*).
3. Click **Process Audio** and confirm real transcription, real LLM response, audio playback, download, history persistence, and Plotly latency charts.

## 16. Demo Video

- **Demo Video Link:** *[Add recorded end-to-end demo link here]*

## 17. Future Improvements

- Streaming full-duplex voice conversations over the OpenAI Realtime WebSocket API (eliminating sequential REST round-trips).
- Optional persistent SQLite/JSON conversation export (opt-in, git-ignored).
- Voice activity detection (VAD) and automatic silence trimming before STT upload.
- Optional `ffmpeg`-backed waveform rendering for compressed formats (MP3/M4A/OGG/WebM).
- Multi-language selector and automatic response language matching.

## 18. Developer Information

- **Project:** VOXAI — Intelligent Voice Assistant (AI Internship Assignment)
- **Developer:** *[Your Name]*
- **GitHub:** *[Your GitHub Profile URL]*
- **Email / LinkedIn:** *[Your Contact Info]*
