"""Centralized configuration and logging setup for VOXAI."""

from __future__ import annotations

import logging
import os
from dataclasses import dataclass
from pathlib import Path
from typing import Final

from dotenv import load_dotenv

BASE_DIR: Final[Path] = Path(__file__).resolve().parent
GENERATED_AUDIO_DIR: Final[Path] = BASE_DIR / "generated_audio"
ASSETS_DIR: Final[Path] = BASE_DIR / "assets"
LOGO_PATH: Final[Path] = ASSETS_DIR / "logo.png"

# Load local .env file without overriding already-exported environment variables.
load_dotenv(dotenv_path=BASE_DIR / ".env", override=False)

# Supported audio input formats for OpenAI /v1/audio/transcriptions.
SUPPORTED_AUDIO_EXTENSIONS: Final[tuple[str, ...]] = (
    "wav",
    "mp3",
    "m4a",
    "ogg",
    "webm",
    "flac",
    "mpeg",
    "mpga",
    "mp4",
)

# Built-in voices supported across OpenAI gpt-4o-mini-tts and Realtime API.
SUPPORTED_TTS_VOICES: Final[tuple[str, ...]] = (
    "coral",
    "alloy",
    "ash",
    "ballad",
    "cedar",
    "echo",
    "fable",
    "marin",
    "nova",
    "onyx",
    "sage",
    "shimmer",
    "verse",
)

SUPPORTED_LLM_MODELS: Final[tuple[str, ...]] = (
    "gpt-6-luna",
    "gpt-6.1-sol",
    "gpt-6.1-terra",
    "gpt-6-sol",
)

SUPPORTED_REASONING_EFFORTS: Final[tuple[str, ...]] = (
    "none",
    "low",
    "medium",
    "high",
)

# Known OpenAI lifecycle metadata used to surface honest UI/log notices.
DEPRECATED_TTS_SPEECH_MODELS: Final[dict[str, str]] = {
    "gpt-4o-mini-tts": "2027-01-06",
    "tts-1": "2027-01-06",
    "tts-1-hd": "2027-01-06",
}

DEFAULT_SYSTEM_PROMPT: Final[str] = (
    "You are VOXAI, a helpful, intelligent, and natural-sounding voice assistant. "
    "Respond concisely in clear spoken English—usually 2 to 4 short sentences—unless "
    "the user explicitly asks for a detailed explanation. Avoid heavy markdown, tables, "
    "or raw code blocks so your answers sound great when read aloud. Be accurate, calm, "
    "and context-aware across the conversation."
)

APP_NAME: Final[str] = "VOXAI"
APP_TAGLINE: Final[str] = "Your Voice. Your Intelligence."
APP_SUBTITLE: Final[str] = "Intelligent Voice Assistant"


def _get_env_int(name: str, default: int, minimum: int = 0) -> int:
    raw = os.getenv(name)
    if raw is None or raw.strip() == "":
        return default
    try:
        value = int(raw)
    except ValueError:
        return default
    return max(minimum, value)


def _get_env_float(name: str, default: float, minimum: float = 0.0) -> float:
    raw = os.getenv(name)
    if raw is None or raw.strip() == "":
        return default
    try:
        value = float(raw)
    except ValueError:
        return default
    return max(minimum, value)


@dataclass(frozen=True)
class Settings:
    """Immutable application settings loaded from environment variables."""

    api_key: str
    stt_model: str
    llm_model: str
    llm_reasoning_effort: str
    llm_max_output_tokens: int
    tts_provider: str
    tts_model: str
    tts_realtime_model: str
    tts_voice: str
    tts_format: str
    tts_instructions: str
    max_audio_mb: int
    min_audio_bytes: int
    min_audio_seconds: float
    request_timeout_seconds: float
    max_retries: int
    log_level: str
    system_prompt: str = DEFAULT_SYSTEM_PROMPT

    @property
    def max_audio_bytes(self) -> int:
        return self.max_audio_mb * 1024 * 1024

    @property
    def has_api_key(self) -> bool:
        """Return True if a non-placeholder OpenAI API key is configured."""
        cleaned = self.api_key.strip()
        if not cleaned:
            return False
        placeholder_tokens = ("your_openai_api_key", "replace_me", "changeme")
        return not any(token in cleaned.lower() for token in placeholder_tokens)

    @property
    def tts_shutdown_date(self) -> str | None:
        """Return scheduled shutdown date if the active REST TTS model is deprecated."""
        if self.tts_provider != "speech":
            return None
        return DEPRECATED_TTS_SPEECH_MODELS.get(self.tts_model)

    @property
    def active_tts_model(self) -> str:
        """Return the model name that corresponds to the configured TTS provider."""
        if self.tts_provider == "realtime":
            return self.tts_realtime_model
        return self.tts_model

    def safe_summary(self) -> dict[str, object]:
        """Return non-sensitive config summary (never includes the API key)."""
        return {
            "api_key_configured": self.has_api_key,
            "stt_model": self.stt_model,
            "llm_model": self.llm_model,
            "llm_reasoning_effort": self.llm_reasoning_effort,
            "tts_provider": self.tts_provider,
            "tts_model": self.active_tts_model,
            "tts_voice": self.tts_voice,
            "tts_format": self.tts_format,
            "tts_shutdown_date": self.tts_shutdown_date,
            "max_audio_mb": self.max_audio_mb,
            "request_timeout_seconds": self.request_timeout_seconds,
        }


def load_settings(reload_env: bool = False) -> Settings:
    """Load VOXAI settings from environment variables and optional .env file."""
    if reload_env:
        load_dotenv(dotenv_path=BASE_DIR / ".env", override=True)

    tts_provider = os.getenv("OPENAI_TTS_PROVIDER", "speech").strip().lower()
    if tts_provider not in {"speech", "realtime"}:
        tts_provider = "speech"

    tts_voice = os.getenv("OPENAI_TTS_VOICE", "coral").strip().lower()
    if tts_voice not in SUPPORTED_TTS_VOICES:
        tts_voice = "coral"

    tts_format = os.getenv("OPENAI_TTS_FORMAT", "mp3").strip().lower()
    if tts_format not in {"mp3", "wav", "opus", "flac", "aac"}:
        tts_format = "mp3"

    reasoning_effort = os.getenv("OPENAI_LLM_REASONING_EFFORT", "low").strip().lower()
    if reasoning_effort not in SUPPORTED_REASONING_EFFORTS:
        reasoning_effort = "low"

    return Settings(
        api_key=os.getenv("OPENAI_API_KEY", "").strip(),
        stt_model=os.getenv("OPENAI_STT_MODEL", "gpt-transcribe").strip() or "gpt-transcribe",
        llm_model=os.getenv("OPENAI_LLM_MODEL", "gpt-6-luna").strip() or "gpt-6-luna",
        llm_reasoning_effort=reasoning_effort,
        llm_max_output_tokens=_get_env_int("OPENAI_LLM_MAX_OUTPUT_TOKENS", 350, minimum=50),
        tts_provider=tts_provider,
        tts_model=os.getenv("OPENAI_TTS_MODEL", "gpt-4o-mini-tts").strip() or "gpt-4o-mini-tts",
        tts_realtime_model=(
            os.getenv("OPENAI_TTS_REALTIME_MODEL", "gpt-realtime-2.1-mini").strip()
            or "gpt-realtime-2.1-mini"
        ),
        tts_voice=tts_voice,
        tts_format=tts_format,
        tts_instructions=(
            os.getenv(
                "OPENAI_TTS_INSTRUCTIONS",
                "Speak in a clear, warm, natural, and concise conversational tone.",
            ).strip()
        ),
        max_audio_mb=_get_env_int("VOXAI_MAX_AUDIO_MB", 25, minimum=1),
        min_audio_bytes=_get_env_int("VOXAI_MIN_AUDIO_BYTES", 1024, minimum=64),
        min_audio_seconds=_get_env_float("VOXAI_MIN_AUDIO_SECONDS", 0.3, minimum=0.05),
        request_timeout_seconds=_get_env_float("VOXAI_REQUEST_TIMEOUT_SECONDS", 45.0, minimum=5.0),
        max_retries=_get_env_int("VOXAI_MAX_RETRIES", 1, minimum=0),
        log_level=os.getenv("VOXAI_LOG_LEVEL", "INFO").strip().upper() or "INFO",
    )


def configure_logging(level: str | None = None) -> logging.Logger:
    """Configure root VOXAI logger without leaking sensitive environment values."""
    log_level_name = (level or os.getenv("VOXAI_LOG_LEVEL", "INFO")).upper()
    log_level = getattr(logging, log_level_name, logging.INFO)

    logger = logging.getLogger("voxai")
    if not logger.handlers:
        handler = logging.StreamHandler()
        formatter = logging.Formatter(
            fmt="%(asctime)s | %(levelname)-7s | %(name)s | %(message)s",
            datefmt="%Y-%m-%d %H:%M:%S",
        )
        handler.setFormatter(formatter)
        logger.addHandler(handler)
    logger.setLevel(log_level)
    logger.propagate = False
    return logger


def ensure_directories() -> None:
    """Ensure required runtime directories exist."""
    GENERATED_AUDIO_DIR.mkdir(parents=True, exist_ok=True)
    ASSETS_DIR.mkdir(parents=True, exist_ok=True)
