"""Session conversation history and context window management for VOXAI."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Literal

from src.performance import StageTiming

InputSource = Literal["upload", "microphone"]


@dataclass
class ConversationTurn:
    """A single user-to-assistant voice interaction stored in session memory."""

    turn_id: str
    user_text: str
    assistant_text: str
    timing: StageTiming
    timestamp: str = field(
        default_factory=lambda: datetime.now(timezone.utc).astimezone().strftime("%Y-%m-%d %H:%M:%S")
    )
    input_source: InputSource = "upload"
    input_filename: str = "audio.wav"
    audio_bytes: bytes | None = None
    audio_format: str = "mp3"
    audio_path: str | None = None
    tts_error: str | None = None


class ConversationManager:
    """Stores voice turns, builds LLM context history, and tracks all timing runs."""

    def __init__(self, max_context_turns: int = 10) -> None:
        self._max_context_turns = max(1, max_context_turns)
        self._turns: list[ConversationTurn] = []
        self._all_timings: list[StageTiming] = []

    @property
    def turns(self) -> list[ConversationTurn]:
        """Return conversation turns in chronological order."""
        return list(self._turns)

    @property
    def all_timings(self) -> list[StageTiming]:
        """Return timing records for every pipeline attempt (including failures)."""
        return list(self._all_timings)

    def record_attempt(self, timing: StageTiming) -> None:
        """Record a pipeline attempt's timing even if it ended before creating a turn."""
        self._all_timings.append(timing)

    def add_turn(
        self,
        *,
        turn_id: str,
        user_text: str,
        assistant_text: str,
        timing: StageTiming,
        input_source: InputSource = "upload",
        input_filename: str = "audio.wav",
        audio_bytes: bytes | None = None,
        audio_format: str = "mp3",
        audio_path: str | None = None,
        tts_error: str | None = None,
    ) -> ConversationTurn:
        """Append a completed turn (with optional TTS error if speech failed)."""
        turn = ConversationTurn(
            turn_id=turn_id,
            user_text=user_text,
            assistant_text=assistant_text,
            timing=timing,
            timestamp=timing.timestamp,
            input_source=input_source,
            input_filename=input_filename,
            audio_bytes=audio_bytes,
            audio_format=audio_format,
            audio_path=audio_path,
            tts_error=tts_error,
        )
        self._turns.append(turn)
        if timing not in self._all_timings:
            self._all_timings.append(timing)
        return turn

    def get_llm_context(self) -> list[dict[str, str]]:
        """Build recent multi-turn message list formatted for the OpenAI Responses API."""
        recent = self._turns[-self._max_context_turns :]
        messages: list[dict[str, str]] = []
        for turn in recent:
            if turn.user_text.strip():
                messages.append({"role": "user", "content": turn.user_text.strip()})
            if turn.assistant_text.strip():
                messages.append({"role": "assistant", "content": turn.assistant_text.strip()})
        return messages

    def clear_history(self, clear_timings: bool = False, delete_files: bool = False) -> None:
        """Clear stored conversation turns and optionally timing metrics or saved files."""
        if delete_files:
            for turn in self._turns:
                if turn.audio_path:
                    try:
                        path = Path(turn.audio_path)
                        if path.exists():
                            path.unlink()
                    except OSError:
                        pass
        self._turns.clear()
        if clear_timings:
            self._all_timings.clear()
