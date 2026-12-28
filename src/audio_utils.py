"""Audio validation, inspection, waveform extraction, and safe file handling."""

from __future__ import annotations

import io
import logging
import os
import re
import tempfile
import uuid
import wave
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Iterator

import numpy as np

from config import (
    GENERATED_AUDIO_DIR,
    SUPPORTED_AUDIO_EXTENSIONS,
    Settings,
    load_settings,
)

logger = logging.getLogger("voxai.audio_utils")

MIME_TYPES: dict[str, str] = {
    "wav": "audio/wav",
    "mp3": "audio/mpeg",
    "m4a": "audio/mp4",
    "mp4": "audio/mp4",
    "ogg": "audio/ogg",
    "webm": "audio/webm",
    "flac": "audio/flac",
    "mpeg": "audio/mpeg",
    "mpga": "audio/mpeg",
    "opus": "audio/ogg",
    "aac": "audio/aac",
}


class AudioValidationError(Exception):
    """Raised when uploaded or recorded audio fails validation."""

    def __init__(self, message: str, code: str = "invalid_audio") -> None:
        super().__init__(message)
        self.message = message
        self.code = code


@dataclass(frozen=True)
class AudioInfo:
    """Metadata extracted from a validated audio payload."""

    filename: str
    extension: str
    size_bytes: int
    duration_seconds: float | None = None
    sample_rate: int | None = None
    channels: int | None = None
    sample_width: int | None = None

    @property
    def mime_type(self) -> str:
        return mime_type_for_extension(self.extension)


def mime_type_for_extension(extension: str) -> str:
    """Return the browser MIME type for a given audio file extension."""
    ext = extension.lstrip(".").lower()
    return MIME_TYPES.get(ext, "application/octet-stream")


def extract_extension(filename: str) -> str:
    """Extract normalized lowercase file extension without leading dot."""
    suffix = Path(filename).suffix.lower().lstrip(".")
    return suffix


def format_bytes(num_bytes: int) -> str:
    """Human-readable file size formatter."""
    if num_bytes < 1024:
        return f"{num_bytes} B"
    if num_bytes < 1024 * 1024:
        return f"{num_bytes / 1024:.1f} KB"
    return f"{num_bytes / (1024 * 1024):.2f} MB"


def _has_valid_magic_bytes(data: bytes, extension: str) -> bool:
    """Perform lightweight container signature checks for common audio formats."""
    if len(data) < 12:
        return False

    header = data[:16]
    if extension == "wav":
        return header[:4] == b"RIFF" and header[8:12] == b"WAVE"
    if extension in {"mp3", "mpga", "mpeg"}:
        # ID3v2 tag or MPEG audio frame sync (11 set bits: 0xFF and top 3 bits of byte 1).
        if header[:3] == b"ID3":
            return True
        return header[0] == 0xFF and (header[1] & 0xE0) == 0xE0
    if extension == "flac":
        return header[:4] == b"fLaC"
    if extension == "ogg":
        return header[:4] == b"OggS"
    if extension == "webm":
        return header[:4] == b"\x1a\x45\xdf\xa3"
    if extension in {"m4a", "mp4"}:
        return header[4:8] == b"ftyp"
    # Fallback for any other allowlisted extension.
    return True


def _inspect_wav(data: bytes) -> tuple[float, int, int, int]:
    """Parse WAV header and return (duration_seconds, sample_rate, channels, sample_width)."""
    try:
        with wave.open(io.BytesIO(data), "rb") as wf:
            channels = wf.getnchannels()
            sample_width = wf.getsampwidth()
            sample_rate = wf.getframerate()
            frames = wf.getnframes()
    except (wave.Error, EOFError, ValueError, RuntimeError, OSError) as exc:
        raise AudioValidationError(
            "The WAV audio file appears to be corrupted or unreadable.",
            code="corrupted",
        ) from exc

    if channels <= 0 or sample_rate <= 0 or sample_width <= 0:
        raise AudioValidationError(
            "The WAV audio file has invalid stream parameters.",
            code="corrupted",
        )

    duration = frames / float(sample_rate)
    return duration, sample_rate, channels, sample_width


def validate_audio_bytes(
    data: bytes | None,
    filename: str = "recording.wav",
    settings: Settings | None = None,
) -> AudioInfo:
    """Validate uploaded or recorded audio bytes and return extracted metadata.

    Raises:
        AudioValidationError: If audio is empty, unsupported, oversized, too short,
            or fails container/header integrity checks.
    """
    cfg = settings or load_settings()

    if data is None or len(data) == 0:
        raise AudioValidationError(
            "No audio data was received. Please record or upload a valid audio file.",
            code="empty",
        )

    extension = extract_extension(filename)
    if not extension or extension not in SUPPORTED_AUDIO_EXTENSIONS:
        supported = ", ".join(SUPPORTED_AUDIO_EXTENSIONS).upper()
        raise AudioValidationError(
            f"Unsupported audio format '.{extension or 'unknown'}'. "
            f"Please use one of: {supported}.",
            code="unsupported_format",
        )

    size_bytes = len(data)
    if size_bytes > cfg.max_audio_bytes:
        raise AudioValidationError(
            f"Audio file is too large ({format_bytes(size_bytes)}). "
            f"Maximum supported size is {cfg.max_audio_mb} MB.",
            code="too_large",
        )

    if size_bytes < cfg.min_audio_bytes:
        raise AudioValidationError(
            "The audio sample is too short or empty. Please record at least 1 second of clear speech.",
            code="too_small",
        )

    if not _has_valid_magic_bytes(data, extension):
        raise AudioValidationError(
            f"The file '{Path(filename).name}' does not appear to be a valid {extension.upper()} audio file.",
            code="corrupted",
        )

    duration: float | None = None
    sample_rate: int | None = None
    channels: int | None = None
    sample_width: int | None = None

    if extension == "wav":
        duration, sample_rate, channels, sample_width = _inspect_wav(data)
        if duration < cfg.min_audio_seconds:
            raise AudioValidationError(
                f"Audio duration ({duration:.2f}s) is too short. "
                f"Please provide at least {cfg.min_audio_seconds:.1f}s of speech.",
                code="too_short",
            )

    safe_name = sanitize_filename(filename)
    return AudioInfo(
        filename=safe_name,
        extension=extension,
        size_bytes=size_bytes,
        duration_seconds=duration,
        sample_rate=sample_rate,
        channels=channels,
        sample_width=sample_width,
    )


def sanitize_filename(filename: str) -> str:
    """Return a safe basename stripping directory traversal and unsafe characters."""
    base = Path(filename or "audio.wav").name
    cleaned = re.sub(r"[^A-Za-z0-9._-]", "_", base)
    return cleaned or "audio.wav"


def extract_waveform_points(
    data: bytes,
    extension: str,
    num_points: int = 64,
) -> list[float]:
    """Compute normalized RMS amplitude bars (0.0 to 1.0) for WAV audio.

    Returns an empty list for compressed formats when ffmpeg is unavailable.
    """
    if not data or extension.lower().lstrip(".") != "wav" or num_points <= 0:
        return []

    try:
        with wave.open(io.BytesIO(data), "rb") as wf:
            channels = wf.getnchannels()
            sample_width = wf.getsampwidth()
            frames = wf.readframes(wf.getnframes())
    except (wave.Error, EOFError, ValueError, RuntimeError, OSError):
        return []

    if not frames or channels <= 0:
        return []

    if sample_width == 1:
        samples = np.frombuffer(frames, dtype=np.uint8).astype(np.float32) - 128.0
        samples /= 128.0
    elif sample_width == 2:
        samples = np.frombuffer(frames, dtype=np.int16).astype(np.float32) / 32768.0
    elif sample_width == 4:
        samples = np.frombuffer(frames, dtype=np.int32).astype(np.float32) / 2147483648.0
    else:
        return []

    if channels > 1:
        usable = (len(samples) // channels) * channels
        samples = samples[:usable].reshape(-1, channels).mean(axis=1)

    if samples.size == 0:
        return []

    chunks = np.array_split(samples, min(num_points, samples.size))
    rms = np.array([float(np.sqrt(np.mean(np.square(c)))) for c in chunks if c.size > 0])
    if rms.size == 0:
        return []

    peak = float(np.max(rms))
    if peak <= 1e-6:
        return [0.04] * len(rms)

    normalized = np.clip(rms / peak, 0.05, 1.0)
    return [round(float(v), 4) for v in normalized]


def pcm16_to_wav_bytes(
    pcm_bytes: bytes,
    sample_rate: int = 24000,
    channels: int = 1,
) -> bytes:
    """Wrap raw 16-bit little-endian PCM audio into a valid WAV container."""
    if not pcm_bytes:
        raise AudioValidationError("Cannot encode empty PCM audio stream.", code="empty")

    buffer = io.BytesIO()
    with wave.open(buffer, "wb") as wf:
        wf.setnchannels(channels)
        wf.setsampwidth(2)
        wf.setframerate(sample_rate)
        wf.writeframes(pcm_bytes)
    return buffer.getvalue()


@contextmanager
def temp_audio_file(data: bytes, extension: str = "wav") -> Iterator[Path]:
    """Safely write audio bytes to a temporary file and clean it up afterwards."""
    safe_ext = re.sub(r"[^a-z0-9]", "", extension.lower()) or "wav"
    fd, tmp_path_str = tempfile.mkstemp(prefix="voxai_in_", suffix=f".{safe_ext}")
    tmp_path = Path(tmp_path_str)
    try:
        with os.fdopen(fd, "wb") as handle:
            handle.write(data)
        yield tmp_path
    finally:
        try:
            if tmp_path.exists():
                tmp_path.unlink()
        except OSError as exc:
            logger.warning("Failed to remove temporary audio file %s: %s", tmp_path.name, exc)


def save_generated_audio(
    data: bytes,
    extension: str = "mp3",
    prefix: str = "voxai_reply",
    output_dir: Path | None = None,
) -> Path:
    """Persist generated speech audio safely under generated_audio/."""
    if not data:
        raise AudioValidationError("Cannot save empty generated audio.", code="empty")

    target_dir = output_dir or GENERATED_AUDIO_DIR
    target_dir.mkdir(parents=True, exist_ok=True)

    safe_prefix = re.sub(r"[^a-zA-Z0-9_-]", "_", prefix).strip("_") or "voxai_reply"
    safe_ext = re.sub(r"[^a-z0-9]", "", extension.lower()) or "mp3"
    timestamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
    filename = f"{safe_prefix}_{timestamp}_{uuid.uuid4().hex[:8]}.{safe_ext}"
    destination = (target_dir / filename).resolve()

    # Guard against path traversal.
    if target_dir.resolve() not in destination.parents:
        raise AudioValidationError("Invalid audio output path.", code="invalid_path")

    destination.write_bytes(data)
    logger.info("Saved generated audio: %s (%s)", destination.name, format_bytes(len(data)))
    return destination
