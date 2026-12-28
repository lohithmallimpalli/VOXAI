"""Unit tests for src/audio_utils.py."""

from __future__ import annotations

import io
import math
import struct
import wave
from pathlib import Path

import pytest

from config import load_settings
from src.audio_utils import (
    AudioValidationError,
    extract_waveform_points,
    format_bytes,
    mime_type_for_extension,
    pcm16_to_wav_bytes,
    sanitize_filename,
    save_generated_audio,
    temp_audio_file,
    validate_audio_bytes,
)


def make_sine_wav(
    duration_s: float = 1.0,
    sample_rate: int = 16000,
    frequency: float = 440.0,
    amplitude: float = 0.5,
) -> bytes:
    """Create a valid mono 16-bit PCM WAV byte payload."""
    num_frames = int(duration_s * sample_rate)
    samples = [
        int(max(-1.0, min(1.0, amplitude * math.sin(2.0 * math.pi * frequency * i / sample_rate))) * 32767)
        for i in range(num_frames)
    ]
    pcm = struct.pack(f"<{num_frames}h", *samples)
    buffer = io.BytesIO()
    with wave.open(buffer, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sample_rate)
        wf.writeframes(pcm)
    return buffer.getvalue()


def test_validate_valid_wav() -> None:
    wav_bytes = make_sine_wav(duration_s=1.0)
    info = validate_audio_bytes(wav_bytes, "sample.wav")
    assert info.extension == "wav"
    assert info.filename == "sample.wav"
    assert info.size_bytes == len(wav_bytes)
    assert info.sample_rate == 16000
    assert info.channels == 1
    assert info.duration_seconds == pytest.approx(1.0, rel=1e-2)
    assert info.mime_type == "audio/wav"


def test_validate_empty_audio_raises() -> None:
    with pytest.raises(AudioValidationError) as exc_info:
        validate_audio_bytes(b"", "empty.wav")
    assert exc_info.value.code == "empty"

    with pytest.raises(AudioValidationError) as exc_info_none:
        validate_audio_bytes(None, "empty.wav")
    assert exc_info_none.value.code == "empty"


def test_validate_unsupported_extension_raises() -> None:
    with pytest.raises(AudioValidationError) as exc_info:
        validate_audio_bytes(b"x" * 2048, "document.pdf")
    assert exc_info.value.code == "unsupported_format"


def test_validate_too_small_audio_raises() -> None:
    with pytest.raises(AudioValidationError) as exc_info:
        validate_audio_bytes(b"RIFF" + b"\x00" * 100, "tiny.wav")
    assert exc_info.value.code == "too_small"


def test_validate_corrupted_wav_magic_bytes_raises() -> None:
    fake_wav = b"NOT_A_WAV_FILE_" * 200
    with pytest.raises(AudioValidationError) as exc_info:
        validate_audio_bytes(fake_wav, "broken.wav")
    assert exc_info.value.code == "corrupted"


def test_validate_corrupted_wav_header_raises() -> None:
    bad_header = b"RIFF" + struct.pack("<I", 2048) + b"WAVE" + b"junk" * 512
    with pytest.raises(AudioValidationError) as exc_info:
        validate_audio_bytes(bad_header, "corrupt_header.wav")
    assert exc_info.value.code == "corrupted"


def test_validate_too_short_wav_duration_raises() -> None:
    settings = load_settings()
    short_wav = make_sine_wav(duration_s=0.05, sample_rate=16000)
    with pytest.raises(AudioValidationError) as exc_info:
        validate_audio_bytes(short_wav, "short.wav", settings=settings)
    assert exc_info.value.code == "too_short"


def test_validate_oversized_audio_raises() -> None:
    settings = load_settings()
    oversized = b"ID3" + b"\x00" * (settings.max_audio_bytes + 10)
    with pytest.raises(AudioValidationError) as exc_info:
        validate_audio_bytes(oversized, "huge.mp3", settings=settings)
    assert exc_info.value.code == "too_large"


def test_validate_mp3_id3_header() -> None:
    mp3_bytes = b"ID3" + b"\x04\x00\x00\x00\x00\x00\x00" + b"\x00" * 2048
    info = validate_audio_bytes(mp3_bytes, "voice.mp3")
    assert info.extension == "mp3"
    assert info.duration_seconds is None


def test_extract_waveform_points_wav() -> None:
    wav_bytes = make_sine_wav(duration_s=0.5)
    points = extract_waveform_points(wav_bytes, "wav", num_points=32)
    assert len(points) == 32
    assert all(0.0 <= p <= 1.0 for p in points)
    assert max(points) == pytest.approx(1.0, rel=1e-2)


def test_extract_waveform_points_non_wav_returns_empty() -> None:
    assert extract_waveform_points(b"ID3" + b"\x00" * 100, "mp3") == []


def test_pcm16_to_wav_bytes_roundtrip() -> None:
    pcm = struct.pack("<12000h", *([0] * 12000))
    wav_data = pcm16_to_wav_bytes(pcm, sample_rate=24000, channels=1)
    info = validate_audio_bytes(wav_data, "rt.wav", settings=load_settings())
    assert info.sample_rate == 24000
    assert info.channels == 1
    assert info.duration_seconds == pytest.approx(0.5, rel=1e-2)


def test_temp_audio_file_cleans_up() -> None:
    created_path: Path | None = None
    with temp_audio_file(b"hello audio", "wav") as path:
        created_path = path
        assert path.exists()
        assert path.read_bytes() == b"hello audio"
    assert created_path is not None and not created_path.exists()


def test_save_generated_audio_creates_safe_file(tmp_path: Path) -> None:
    saved = save_generated_audio(b"fake-mp3-data", extension="mp3", prefix="../evil/name", output_dir=tmp_path)
    assert saved.exists()
    assert saved.parent == tmp_path.resolve()
    assert saved.suffix == ".mp3"
    assert saved.read_bytes() == b"fake-mp3-data"


def test_helpers() -> None:
    assert sanitize_filename("../../dir/my voice!.wav") == "my_voice_.wav"
    assert format_bytes(512) == "512 B"
    assert format_bytes(2048) == "2.0 KB"
    assert format_bytes(2 * 1024 * 1024) == "2.00 MB"
    assert mime_type_for_extension(".MP3") == "audio/mpeg"
