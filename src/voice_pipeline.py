"""Central VOXAI voice pipeline: Audio Input -> STT -> LLM -> TTS -> Audio Output."""

from __future__ import annotations

import logging
import time
import uuid
from dataclasses import dataclass
from pathlib import Path
from typing import Callable

from openai import OpenAI

from config import Settings, load_settings
from src.audio_utils import AudioInfo, AudioValidationError, validate_audio_bytes
from src.llm_engine import generate_response
from src.performance import StageTiming
from src.speech_to_text import MissingAPIKeyError, VoxAIError, create_openai_client, transcribe_audio
from src.text_to_speech import synthesize_speech

logger = logging.getLogger("voxai.pipeline")

ProgressCallback = Callable[[str, str], None]


@dataclass(frozen=True)
class PipelineResult:
    """Complete structured outcome of a single end-to-end voice request."""

    request_id: str
    status: str  # "success" | "validation_failed" | "stt_failed" | "llm_failed" | "tts_failed"
    timing: StageTiming
    audio_info: AudioInfo | None = None
    transcript: str | None = None
    response_text: str | None = None
    audio_bytes: bytes | None = None
    audio_format: str = "mp3"
    audio_path: Path | None = None
    error_message: str | None = None
    tts_error: str | None = None
    language: str | None = None

    @property
    def is_success(self) -> bool:
        return self.status == "success"

    @property
    def has_response_text(self) -> bool:
        return bool(self.response_text and self.response_text.strip())


def run_voice_pipeline(
    audio_bytes: bytes | None,
    filename: str = "recording.wav",
    conversation_history: list[dict[str, str]] | None = None,
    settings: Settings | None = None,
    client: OpenAI | None = None,
    save_to_disk: bool = True,
    progress_callback: ProgressCallback | None = None,
) -> PipelineResult:
    """Execute the full voice-in, voice-out AI pipeline with independent timings.

    Error handling contract:
    - Validation failure: stops immediately before any API call.
    - Missing API key / STT failure: stops immediately; does not call LLM or TTS.
    - LLM failure: stops immediately; does not invent a response or call TTS.
    - TTS failure: preserves and returns the actual LLM response text.
    """
    cfg = settings or load_settings()
    request_id = uuid.uuid4().hex[:10]
    wall_start = time.perf_counter()

    stt_ms = 0.0
    llm_ms = 0.0
    tts_ms = 0.0
    audio_info: AudioInfo | None = None

    def notify(stage: str, message: str) -> None:
        if progress_callback is not None:
            progress_callback(stage, message)

    def make_timing(status: str, error_msg: str | None = None) -> StageTiming:
        wall_ms = round((time.perf_counter() - wall_start) * 1000.0, 2)
        return StageTiming(
            request_id=request_id,
            stt_ms=stt_ms,
            llm_ms=llm_ms,
            tts_ms=tts_ms,
            wall_clock_ms=wall_ms,
            status=status,  # type: ignore[arg-type]
            audio_duration_s=audio_info.duration_seconds if audio_info else None,
            stt_model=cfg.stt_model,
            llm_model=cfg.llm_model,
            tts_model=cfg.active_tts_model,
            tts_provider=cfg.tts_provider,
            error_message=error_msg,
        )

    # 1. Validate audio input before incurring any API call.
    notify("validate", "Validating audio input...")
    try:
        audio_info = validate_audio_bytes(audio_bytes, filename=filename, settings=cfg)
    except AudioValidationError as exc:
        logger.info("Pipeline %s validation failed: %s", request_id, exc.code)
        return PipelineResult(
            request_id=request_id,
            status="validation_failed",
            timing=make_timing("validation_failed", exc.message),
            error_message=exc.message,
        )

    # 2. Ensure OpenAI client is configured before STT.
    try:
        api_client = client if client is not None else create_openai_client(cfg)
    except MissingAPIKeyError as exc:
        return PipelineResult(
            request_id=request_id,
            status="stt_failed",
            timing=make_timing("stt_failed", exc.message),
            audio_info=audio_info,
            error_message=exc.message,
        )

    # 3. Speech-to-Text stage.
    notify("stt", f"Transcribing speech with {cfg.stt_model}...")
    try:
        stt_result = transcribe_audio(
            audio_bytes=audio_bytes or b"",
            extension=audio_info.extension,
            settings=cfg,
            client=api_client,
        )
        stt_ms = stt_result.latency_ms
    except VoxAIError as exc:
        return PipelineResult(
            request_id=request_id,
            status="stt_failed",
            timing=make_timing("stt_failed", exc.message),
            audio_info=audio_info,
            error_message=exc.message,
        )

    # 4. LLM stage.
    notify("llm", f"Thinking with {cfg.llm_model}...")
    try:
        llm_result = generate_response(
            user_message=stt_result.text,
            conversation_history=conversation_history,
            settings=cfg,
            client=api_client,
        )
        llm_ms = llm_result.latency_ms
    except VoxAIError as exc:
        return PipelineResult(
            request_id=request_id,
            status="llm_failed",
            timing=make_timing("llm_failed", exc.message),
            audio_info=audio_info,
            transcript=stt_result.text,
            language=stt_result.language,
            error_message=exc.message,
        )

    # 5. Text-to-Speech stage (preserve LLM text if TTS fails).
    notify("tts", f"Generating voice reply ({cfg.tts_voice})...")
    try:
        tts_result = synthesize_speech(
            text=llm_result.text,
            settings=cfg,
            client=api_client,
            save_to_disk=save_to_disk,
        )
        tts_ms = tts_result.latency_ms
    except VoxAIError as exc:
        return PipelineResult(
            request_id=request_id,
            status="tts_failed",
            timing=make_timing("tts_failed", exc.message),
            audio_info=audio_info,
            transcript=stt_result.text,
            response_text=llm_result.text,
            language=stt_result.language,
            error_message=exc.message,
            tts_error=exc.message,
        )

    timing = make_timing("success")
    notify("done", "Voice response ready.")
    logger.info(
        "Pipeline %s completed | STT=%.0fms LLM=%.0fms TTS=%.0fms Sum=%.0fms Wall=%.0fms",
        request_id,
        timing.stt_ms,
        timing.llm_ms,
        timing.tts_ms,
        timing.total_stage_ms,
        timing.wall_clock_ms,
    )
    return PipelineResult(
        request_id=request_id,
        status="success",
        timing=timing,
        audio_info=audio_info,
        transcript=stt_result.text,
        response_text=llm_result.text,
        audio_bytes=tts_result.audio_bytes,
        audio_format=tts_result.audio_format,
        audio_path=tts_result.file_path,
        language=stt_result.language,
    )
