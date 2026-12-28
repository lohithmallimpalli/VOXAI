"""Mocked unit tests for STT, LLM, TTS, and central voice pipeline."""

from __future__ import annotations

import io
import math
import struct
import wave
from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest

from config import Settings
from src.speech_to_text import VoxAIError, transcribe_audio
from src.text_to_speech import synthesize_speech
from src.voice_pipeline import run_voice_pipeline


def _make_wav(duration_s: float = 0.8, sample_rate: int = 16000) -> bytes:
    n = int(duration_s * sample_rate)
    samples = [int(0.4 * math.sin(2 * math.pi * 440 * i / sample_rate) * 32767) for i in range(n)]
    pcm = struct.pack(f"<{n}h", *samples)
    buf = io.BytesIO()
    with wave.open(buf, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sample_rate)
        wf.writeframes(pcm)
    return buf.getvalue()


def _make_settings(api_key: str = "sk-test-valid-key-placeholder", tts_provider: str = "speech") -> Settings:
    return Settings(
        api_key=api_key,
        stt_model="gpt-transcribe",
        llm_model="gpt-6-luna",
        llm_reasoning_effort="low",
        llm_max_output_tokens=200,
        tts_provider=tts_provider,
        tts_model="gpt-4o-mini-tts",
        tts_realtime_model="gpt-realtime-2.1-mini",
        tts_voice="coral",
        tts_format="mp3",
        tts_instructions="Speak warmly.",
        max_audio_mb=25,
        min_audio_bytes=512,
        min_audio_seconds=0.3,
        request_timeout_seconds=15.0,
        max_retries=0,
        log_level="INFO",
    )


def _mock_client(
    transcript_text: str = "Hello VOXAI, how are you?",
    llm_text: str = "I am doing great and ready to help you!",
    tts_bytes: bytes = b"ID3fake-mp3-audio-payload",
) -> MagicMock:
    client = MagicMock()
    client.audio.transcriptions.create.return_value = SimpleNamespace(
        text=transcript_text,
        language="en",
    )
    client.responses.create.return_value = SimpleNamespace(
        output_text=llm_text,
        usage=SimpleNamespace(input_tokens=25, output_tokens=12),
    )
    speech_resp = MagicMock()
    speech_resp.read.return_value = tts_bytes
    client.audio.speech.create.return_value = speech_resp
    return client


def test_pipeline_end_to_end_success() -> None:
    wav = _make_wav()
    client = _mock_client()
    stages: list[str] = []

    result = run_voice_pipeline(
        audio_bytes=wav,
        filename="hello.wav",
        conversation_history=[{"role": "user", "content": "Hi"}, {"role": "assistant", "content": "Hello!"}],
        settings=_make_settings(),
        client=client,
        save_to_disk=False,
        progress_callback=lambda stage, _msg: stages.append(stage),
    )

    assert result.is_success is True
    assert result.status == "success"
    assert result.transcript == "Hello VOXAI, how are you?"
    assert result.response_text == "I am doing great and ready to help you!"
    assert result.audio_bytes == b"ID3fake-mp3-audio-payload"
    assert result.audio_format == "mp3"
    assert result.timing.stt_ms >= 0.0
    assert result.timing.llm_ms >= 0.0
    assert result.timing.tts_ms >= 0.0
    assert result.timing.wall_clock_ms >= 0.0
    assert result.timing.total_stage_ms == pytest.approx(
        result.timing.stt_ms + result.timing.llm_ms + result.timing.tts_ms, rel=1e-2
    )
    assert "stt" in stages and "llm" in stages and "tts" in stages and "done" in stages
    client.audio.transcriptions.create.assert_called_once()
    client.responses.create.assert_called_once()
    client.audio.speech.create.assert_called_once()


def test_pipeline_missing_api_key_stops_before_api_calls() -> None:
    wav = _make_wav()
    result = run_voice_pipeline(
        audio_bytes=wav,
        filename="hello.wav",
        settings=_make_settings(api_key=""),
        client=None,
        save_to_disk=False,
    )
    assert result.status == "stt_failed"
    assert result.is_success is False
    assert result.error_message is not None
    assert "API key" in result.error_message
    assert result.response_text is None
    assert result.audio_bytes is None


def test_pipeline_empty_audio_fails_validation() -> None:
    client = _mock_client()
    result = run_voice_pipeline(
        audio_bytes=b"",
        filename="empty.wav",
        settings=_make_settings(),
        client=client,
        save_to_disk=False,
    )
    assert result.status == "validation_failed"
    assert result.error_message is not None
    client.audio.transcriptions.create.assert_not_called()
    client.responses.create.assert_not_called()
    client.audio.speech.create.assert_not_called()


def test_pipeline_empty_transcription_stops_before_llm_and_tts() -> None:
    wav = _make_wav()
    client = _mock_client(transcript_text="   ...  ")
    result = run_voice_pipeline(
        audio_bytes=wav,
        filename="noisy.wav",
        settings=_make_settings(),
        client=client,
        save_to_disk=False,
    )
    assert result.status == "stt_failed"
    assert result.error_message is not None
    assert "clear speech" in result.error_message.lower()
    client.responses.create.assert_not_called()
    client.audio.speech.create.assert_not_called()


def test_pipeline_llm_failure_does_not_fabricate_text_or_call_tts() -> None:
    wav = _make_wav()
    client = _mock_client()
    client.responses.create.side_effect = RuntimeError("network boom")

    result = run_voice_pipeline(
        audio_bytes=wav,
        filename="hello.wav",
        settings=_make_settings(),
        client=client,
        save_to_disk=False,
    )
    assert result.status == "llm_failed"
    assert result.transcript == "Hello VOXAI, how are you?"
    assert result.response_text is None
    assert result.audio_bytes is None
    client.audio.speech.create.assert_not_called()


def test_pipeline_tts_failure_preserves_llm_response_text() -> None:
    wav = _make_wav()
    client = _mock_client()
    client.audio.speech.create.side_effect = RuntimeError("tts outage")

    result = run_voice_pipeline(
        audio_bytes=wav,
        filename="hello.wav",
        settings=_make_settings(),
        client=client,
        save_to_disk=False,
    )
    assert result.status == "tts_failed"
    assert result.is_success is False
    assert result.transcript == "Hello VOXAI, how are you?"
    assert result.response_text == "I am doing great and ready to help you!"
    assert result.audio_bytes is None
    assert result.tts_error is not None


def test_transcribe_audio_uses_configured_model() -> None:
    client = _mock_client(transcript_text="Testing transcription model.")
    result = transcribe_audio(
        audio_bytes=_make_wav(),
        extension="wav",
        settings=_make_settings(),
        client=client,
    )
    assert result.text == "Testing transcription model."
    call_kwargs = client.audio.transcriptions.create.call_args.kwargs
    assert call_kwargs["model"] == "gpt-transcribe"


def test_synthesize_speech_realtime_provider_path(monkeypatch: pytest.MonkeyPatch) -> None:
    fake_wav = _make_wav(duration_s=0.4)
    monkeypatch.setattr(
        "src.text_to_speech._synthesize_via_realtime_api",
        lambda _text, cfg: (fake_wav, "wav", cfg.tts_realtime_model),
    )
    result = synthesize_speech(
        text="Hello from Realtime API.",
        settings=_make_settings(tts_provider="realtime"),
        save_to_disk=False,
    )
    assert result.provider == "realtime"
    assert result.model == "gpt-realtime-2.1-mini"
    assert result.audio_format == "wav"
    assert result.audio_bytes == fake_wav


def test_synthesize_speech_empty_text_raises() -> None:
    with pytest.raises(VoxAIError) as exc_info:
        synthesize_speech(text="   ", settings=_make_settings(), save_to_disk=False)
    assert exc_info.value.code == "empty_tts_text"
