"""OpenAI Speech-to-Text integration and shared API error mapping."""

from __future__ import annotations

import logging
import re
import time
from dataclasses import dataclass

import openai
from openai import OpenAI

from config import Settings, load_settings
from src.audio_utils import temp_audio_file

logger = logging.getLogger("voxai.stt")


class VoxAIError(Exception):
    """Base error with a safe, user-facing message and machine-readable code."""

    def __init__(self, message: str, code: str = "voxai_error", stage: str = "pipeline") -> None:
        super().__init__(message)
        self.message = message
        self.code = code
        self.stage = stage


class MissingAPIKeyError(VoxAIError):
    """Raised when OPENAI_API_KEY is missing or still set to a placeholder."""

    def __init__(self) -> None:
        super().__init__(
            "OpenAI API key is missing. Add a valid OPENAI_API_KEY to your .env file "
            "or environment variables and restart or reload the app.",
            code="missing_api_key",
            stage="config",
        )


@dataclass(frozen=True)
class TranscriptionResult:
    """Result from the Speech-to-Text stage."""

    text: str
    latency_ms: float
    model: str
    language: str | None = None


def create_openai_client(settings: Settings) -> OpenAI:
    """Instantiate an OpenAI client using configured key, timeout, and retries."""
    if not settings.has_api_key:
        raise MissingAPIKeyError()

    return OpenAI(
        api_key=settings.api_key,
        timeout=settings.request_timeout_seconds,
        max_retries=settings.max_retries,
    )


def map_openai_error(exc: Exception, stage: str) -> VoxAIError:
    """Translate OpenAI SDK exceptions into safe, understandable VoxAIError messages."""
    if isinstance(exc, VoxAIError):
        return exc

    stage_label = stage.upper()
    if isinstance(exc, openai.AuthenticationError):
        return VoxAIError(
            f"Authentication failed during {stage_label}. Please verify that your "
            "OPENAI_API_KEY is valid and active.",
            code="invalid_api_key",
            stage=stage,
        )
    if isinstance(exc, openai.RateLimitError):
        return VoxAIError(
            f"OpenAI API rate limit or quota exceeded during {stage_label}. "
            "Please wait a moment or check your billing quota.",
            code="rate_limit",
            stage=stage,
        )
    if isinstance(exc, openai.APITimeoutError):
        return VoxAIError(
            f"The {stage_label} request timed out before OpenAI responded. "
            "Please try again with a shorter clip or check your connection.",
            code="timeout",
            stage=stage,
        )
    if isinstance(exc, openai.APIConnectionError):
        return VoxAIError(
            f"Unable to connect to the OpenAI API during {stage_label}. "
            "Please check your internet connection and try again.",
            code="connection_error",
            stage=stage,
        )
    if isinstance(exc, openai.BadRequestError):
        detail = _sanitize_error_detail(str(exc))
        return VoxAIError(
            f"OpenAI rejected the {stage_label} request ({detail}).",
            code="bad_request",
            stage=stage,
        )
    if isinstance(exc, openai.NotFoundError):
        detail = _sanitize_error_detail(str(exc))
        return VoxAIError(
            f"Configured model or endpoint was not found during {stage_label} ({detail}). "
            "Check your model names in .env.",
            code="model_not_found",
            stage=stage,
        )
    if isinstance(exc, openai.APIStatusError):
        return VoxAIError(
            f"OpenAI API returned an unexpected status ({exc.status_code}) during {stage_label}.",
            code="api_status_error",
            stage=stage,
        )

    logger.exception("Unexpected error during %s: %s", stage, type(exc).__name__)
    return VoxAIError(
        f"An unexpected error occurred during {stage_label}. Please try again.",
        code="unexpected_error",
        stage=stage,
    )


def _sanitize_error_detail(text: str) -> str:
    """Strip any accidental key-like strings and truncate API error text."""
    redacted = re.sub(r"sk-[A-Za-z0-9_-]{8,}", "[REDACTED_KEY]", text)
    compact = " ".join(redacted.split())
    return compact[:220] if len(compact) > 220 else compact


def _is_unclear_transcription(text: str) -> bool:
    """Detect empty or punctuation-only transcriptions indicating silence/noise."""
    if not text or not text.strip():
        return True
    alphanumeric = re.sub(r"[^A-Za-z0-9\u00C0-\u024F\u0900-\u097F]", "", text)
    return len(alphanumeric) == 0


def transcribe_audio(
    audio_bytes: bytes,
    extension: str = "wav",
    settings: Settings | None = None,
    client: OpenAI | None = None,
) -> TranscriptionResult:
    """Convert real audio bytes to text using the OpenAI Transcription API.

    Uses the configured STT model (default: ``gpt-transcribe``). Never invents
    transcription text when recognition fails or returns unclear/empty output.
    """
    cfg = settings or load_settings()
    api_client = client if client is not None else create_openai_client(cfg)

    start = time.perf_counter()
    try:
        with temp_audio_file(audio_bytes, extension=extension) as audio_path:
            with open(audio_path, "rb") as audio_file:
                response = api_client.audio.transcriptions.create(
                    model=cfg.stt_model,
                    file=audio_file,
                )
    except Exception as exc:
        elapsed_ms = (time.perf_counter() - start) * 1000.0
        logger.warning("STT failed after %.1f ms: %s", elapsed_ms, type(exc).__name__)
        raise map_openai_error(exc, stage="stt") from exc

    elapsed_ms = (time.perf_counter() - start) * 1000.0
    raw_text = response.text if hasattr(response, "text") else str(response)
    cleaned_text = (raw_text or "").strip()

    if _is_unclear_transcription(cleaned_text):
        raise VoxAIError(
            "No clear speech was detected in the audio. Please try speaking closer to the "
            "microphone or upload a clearer recording with less background noise.",
            code="empty_transcription",
            stage="stt",
        )

    detected_language = getattr(response, "language", None)
    logger.info(
        "STT succeeded via %s in %.1f ms (%d chars)",
        cfg.stt_model,
        elapsed_ms,
        len(cleaned_text),
    )
    return TranscriptionResult(
        text=cleaned_text,
        latency_ms=round(elapsed_ms, 2),
        model=cfg.stt_model,
        language=detected_language,
    )
