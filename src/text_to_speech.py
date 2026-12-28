"""OpenAI Text-to-Speech integration with REST and Realtime API replacement path.

OpenAI scheduled legacy `/v1/audio/speech` models (`gpt-4o-mini-tts`, `tts-1`,
`tts-1-hd`) for shutdown on January 6, 2027, recommending `gpt-realtime-2.1-mini`
via the Realtime API. VOXAI supports both providers cleanly via config:

- ``OPENAI_TTS_PROVIDER=speech``: calls `/v1/audio/speech` (default today).
- ``OPENAI_TTS_PROVIDER=realtime``: connects to the Realtime WebSocket API,
  collects 24 kHz PCM16 audio deltas, and wraps them into playable WAV bytes.
"""

from __future__ import annotations

import asyncio
import base64
import json
import logging
import time
from dataclasses import dataclass
from pathlib import Path

from openai import OpenAI

from config import Settings, load_settings
from src.audio_utils import pcm16_to_wav_bytes, save_generated_audio
from src.speech_to_text import MissingAPIKeyError, VoxAIError, create_openai_client, map_openai_error

logger = logging.getLogger("voxai.tts")
_DEPRECATION_WARNING_LOGGED = False


@dataclass(frozen=True)
class TTSResult:
    """Result from the Text-to-Speech synthesis stage."""

    audio_bytes: bytes
    audio_format: str
    file_path: Path | None
    latency_ms: float
    model: str
    provider: str
    voice: str


def _maybe_log_deprecation(cfg: Settings) -> None:
    """Log a one-time notice if the configured REST TTS model is nearing shutdown."""
    global _DEPRECATION_WARNING_LOGGED
    if cfg.tts_shutdown_date and not _DEPRECATION_WARNING_LOGGED:
        _DEPRECATION_WARNING_LOGGED = True
        logger.warning(
            "TTS model '%s' on /v1/audio/speech is scheduled for shutdown on %s. "
            "Set OPENAI_TTS_PROVIDER=realtime and OPENAI_TTS_REALTIME_MODEL=%s "
            "to switch to the Realtime API replacement path.",
            cfg.tts_model,
            cfg.tts_shutdown_date,
            cfg.tts_realtime_model,
        )


def _synthesize_via_speech_api(
    text: str,
    cfg: Settings,
    client: OpenAI | None = None,
) -> tuple[bytes, str, str]:
    """Generate audio bytes using OpenAI REST `/v1/audio/speech`."""
    _maybe_log_deprecation(cfg)
    api_client = client if client is not None else create_openai_client(cfg)

    kwargs: dict[str, object] = {
        "model": cfg.tts_model,
        "voice": cfg.tts_voice,
        "input": text,
        "response_format": cfg.tts_format,
    }
    if cfg.tts_model.startswith("gpt-4o-mini-tts") and cfg.tts_instructions:
        kwargs["instructions"] = cfg.tts_instructions

    response = api_client.audio.speech.create(**kwargs)
    audio_bytes = response.read() if hasattr(response, "read") else bytes(response.content)
    return audio_bytes, cfg.tts_format, cfg.tts_model


async def _realtime_tts_async(text: str, cfg: Settings) -> bytes:
    """Stream synthesized PCM16 speech from OpenAI Realtime WebSocket API."""
    import websockets

    if not cfg.has_api_key:
        raise MissingAPIKeyError()

    url = f"wss://api.openai.com/v1/realtime?model={cfg.tts_realtime_model}"
    headers = {
        "Authorization": f"Bearer {cfg.api_key}",
        "OpenAI-Beta": "realtime=v1",
    }

    pcm_chunks = bytearray()
    async with websockets.connect(
        url,
        additional_headers=headers,
        open_timeout=min(15.0, cfg.request_timeout_seconds),
        close_timeout=5.0,
    ) as ws:
        session_update = {
            "type": "session.update",
            "session": {
                "modalities": ["audio", "text"],
                "voice": cfg.tts_voice,
                "output_audio_format": "pcm16",
                "instructions": (
                    "Read the user's message aloud verbatim in a clear, warm, natural voice. "
                    "Do not add extra commentary or answer it—speak only the provided text."
                ),
            },
        }
        await ws.send(json.dumps(session_update))

        item_create = {
            "type": "conversation.item.create",
            "item": {
                "type": "message",
                "role": "user",
                "content": [{"type": "input_text", "text": text}],
            },
        }
        await ws.send(json.dumps(item_create))
        await ws.send(json.dumps({"type": "response.create"}))

        deadline = asyncio.get_running_loop().time() + cfg.request_timeout_seconds
        while True:
            remaining = deadline - asyncio.get_running_loop().time()
            if remaining <= 0:
                raise TimeoutError("Realtime TTS stream timed out.")
            raw_msg = await asyncio.wait_for(ws.recv(), timeout=remaining)
            event = json.loads(raw_msg)
            event_type = event.get("type", "")
            if event_type == "response.audio.delta":
                delta = event.get("delta")
                if delta:
                    pcm_chunks.extend(base64.b64decode(delta))
            elif event_type == "error":
                err_msg = event.get("error", {}).get("message", "Realtime TTS error.")
                raise VoxAIError(f"Realtime TTS failed: {err_msg}", code="realtime_error", stage="tts")
            elif event_type == "response.done":
                break

    if not pcm_chunks:
        raise VoxAIError(
            "Realtime TTS completed without returning any audio data.",
            code="empty_tts_audio",
            stage="tts",
        )
    return pcm16_to_wav_bytes(bytes(pcm_chunks), sample_rate=24000, channels=1)


def _synthesize_via_realtime_api(text: str, cfg: Settings) -> tuple[bytes, str, str]:
    """Run the async Realtime TTS client safely from synchronous Streamlit code."""
    try:
        asyncio.get_running_loop()
    except RuntimeError:
        wav_bytes = asyncio.run(_realtime_tts_async(text, cfg))
    else:
        # Rare case when called inside an active event loop.
        import concurrent.futures

        with concurrent.futures.ThreadPoolExecutor(max_workers=1) as pool:
            wav_bytes = pool.submit(asyncio.run, _realtime_tts_async(text, cfg)).result()
    return wav_bytes, "wav", cfg.tts_realtime_model


def synthesize_speech(
    text: str,
    settings: Settings | None = None,
    client: OpenAI | None = None,
    save_to_disk: bool = True,
    output_dir: Path | None = None,
) -> TTSResult:
    """Convert assistant reply text into playable real audio bytes.

    Supports both REST `/v1/audio/speech` and the WebSocket Realtime API replacement
    path depending on ``settings.tts_provider``.
    """
    cleaned_text = (text or "").strip()
    if not cleaned_text:
        raise VoxAIError(
            "Cannot synthesize speech from empty text.",
            code="empty_tts_text",
            stage="tts",
        )

    cfg = settings or load_settings()
    start = time.perf_counter()
    try:
        if cfg.tts_provider == "realtime":
            audio_bytes, audio_format, model_used = _synthesize_via_realtime_api(cleaned_text, cfg)
        else:
            audio_bytes, audio_format, model_used = _synthesize_via_speech_api(
                cleaned_text, cfg, client=client
            )
    except Exception as exc:
        elapsed_ms = (time.perf_counter() - start) * 1000.0
        logger.warning("TTS (%s) failed after %.1f ms: %s", cfg.tts_provider, elapsed_ms, type(exc).__name__)
        raise map_openai_error(exc, stage="tts") from exc

    elapsed_ms = (time.perf_counter() - start) * 1000.0
    if not audio_bytes:
        raise VoxAIError(
            "The Text-to-Speech API returned empty audio data.",
            code="empty_tts_audio",
            stage="tts",
        )

    saved_path: Path | None = None
    if save_to_disk:
        try:
            saved_path = save_generated_audio(
                audio_bytes,
                extension=audio_format,
                prefix="voxai_reply",
                output_dir=output_dir,
            )
        except Exception as exc:
            # Saving to disk is helpful for archive/inspection; playback still works via bytes.
            logger.warning("Could not persist generated audio to disk: %s", exc)

    logger.info(
        "TTS succeeded via %s (%s, voice=%s) in %.1f ms (%d bytes)",
        model_used,
        cfg.tts_provider,
        cfg.tts_voice,
        elapsed_ms,
        len(audio_bytes),
    )
    return TTSResult(
        audio_bytes=audio_bytes,
        audio_format=audio_format,
        file_path=saved_path,
        latency_ms=round(elapsed_ms, 2),
        model=model_used,
        provider=cfg.tts_provider,
        voice=cfg.tts_voice,
    )
