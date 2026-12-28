"""Unit tests for src/performance.py and src/conversation_manager.py."""

from __future__ import annotations

import pytest

from src.conversation_manager import ConversationManager
from src.performance import (
    StageTiming,
    compute_summary_metrics,
    format_ms,
    format_seconds,
    records_to_dataframe,
)


def test_stage_timing_calculations() -> None:
    timing = StageTiming(
        request_id="req-1",
        stt_ms=600.0,
        llm_ms=1100.0,
        tts_ms=800.0,
        wall_clock_ms=2650.0,
        status="success",
    )
    assert timing.total_stage_ms == pytest.approx(2500.0)
    assert timing.overhead_ms == pytest.approx(150.0)
    assert timing.bottleneck_stage == "LLM"
    assert timing.bottleneck_share_pct == pytest.approx(44.0)
    assert timing.is_success is True


def test_stage_timing_overhead_clamped_at_zero() -> None:
    timing = StageTiming(
        request_id="req-2",
        stt_ms=500.0,
        llm_ms=500.0,
        tts_ms=500.0,
        wall_clock_ms=1490.0,
    )
    assert timing.overhead_ms == 0.0


def test_compute_summary_metrics_empty() -> None:
    summary = compute_summary_metrics([])
    assert summary["total_requests"] == 0
    assert summary["successful_requests"] == 0
    assert summary["bottleneck_stage"] is None
    assert "No pipeline runs" in str(summary["bottleneck_explanation"])


def test_compute_summary_metrics_mixed_statuses() -> None:
    records = [
        StageTiming("r1", stt_ms=400.0, llm_ms=900.0, tts_ms=700.0, wall_clock_ms=2100.0, status="success"),
        StageTiming("r2", stt_ms=600.0, llm_ms=1100.0, tts_ms=500.0, wall_clock_ms=2300.0, status="success"),
        StageTiming("r3", stt_ms=300.0, llm_ms=0.0, tts_ms=0.0, wall_clock_ms=350.0, status="stt_failed"),
    ]
    summary = compute_summary_metrics(records)
    assert summary["total_requests"] == 3
    assert summary["successful_requests"] == 2
    assert summary["failed_requests"] == 1
    assert summary["success_rate_pct"] == pytest.approx(66.7)
    assert summary["avg_stt_ms"] == pytest.approx(500.0)
    assert summary["avg_llm_ms"] == pytest.approx(1000.0)
    assert summary["avg_tts_ms"] == pytest.approx(600.0)
    assert summary["avg_total_stage_ms"] == pytest.approx(2100.0)
    assert summary["avg_wall_clock_ms"] == pytest.approx(2200.0)
    assert summary["total_processing_s"] == pytest.approx(4.75)
    assert summary["bottleneck_stage"] == "LLM"
    assert "LLM" in str(summary["bottleneck_explanation"])


def test_records_to_dataframe() -> None:
    df = records_to_dataframe(
        [
            StageTiming("r1", stt_ms=100.0, llm_ms=200.0, tts_ms=300.0, wall_clock_ms=650.0, status="success"),
        ]
    )
    assert len(df) == 1
    assert df.loc[0, "Bottleneck"] == "TTS"
    assert df.loc[0, "Total Stage (ms)"] == 600.0
    assert df.loc[0, "Overhead (ms)"] == 50.0


def test_format_helpers() -> None:
    assert format_ms(None) == "—"
    assert format_ms(450.2) == "450 ms"
    assert format_ms(1450.0) == "1.45 s"
    assert format_seconds(None) == "—"
    assert format_seconds(12.34) == "12.34 s"
    assert format_seconds(65.5) == "1m 5.5s"


def test_conversation_manager_context_and_clear() -> None:
    mgr = ConversationManager(max_context_turns=2)
    for i in range(3):
        timing = StageTiming(f"r{i}", stt_ms=100.0, llm_ms=200.0, tts_ms=150.0, wall_clock_ms=480.0)
        mgr.add_turn(
            turn_id=f"t{i}",
            user_text=f"Question {i}",
            assistant_text=f"Answer {i}",
            timing=timing,
        )
    assert len(mgr.turns) == 3
    context = mgr.get_llm_context()
    # Only the last 2 turns (4 messages) are included.
    assert len(context) == 4
    assert context[0] == {"role": "user", "content": "Question 1"}
    assert context[3] == {"role": "assistant", "content": "Answer 2"}

    mgr.clear_history(clear_timings=False)
    assert len(mgr.turns) == 0
    assert len(mgr.all_timings) == 3

    mgr.clear_history(clear_timings=True)
    assert len(mgr.all_timings) == 0
