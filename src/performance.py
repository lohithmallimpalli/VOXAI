"""Performance timing models and analytics calculations for VOXAI."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Iterable, Literal

import pandas as pd

PipelineStatus = Literal["success", "stt_failed", "llm_failed", "tts_failed", "validation_failed"]


def format_ms(ms: float | None) -> str:
    """Format milliseconds consistently for UI display."""
    if ms is None:
        return "—"
    value = max(0.0, float(ms))
    if value < 1000.0:
        return f"{value:.0f} ms"
    return f"{value / 1000.0:.2f} s"


def format_seconds(seconds: float | None) -> str:
    """Format seconds concisely for KPI cards."""
    if seconds is None:
        return "—"
    value = max(0.0, float(seconds))
    if value < 60.0:
        return f"{value:.2f} s"
    minutes = int(value // 60)
    rem = value % 60
    return f"{minutes}m {rem:.1f}s"


@dataclass(frozen=True)
class StageTiming:
    """Independent timing measurements for a single voice pipeline execution."""

    request_id: str
    stt_ms: float = 0.0
    llm_ms: float = 0.0
    tts_ms: float = 0.0
    wall_clock_ms: float = 0.0
    status: PipelineStatus = "success"
    timestamp: str = field(
        default_factory=lambda: datetime.now(timezone.utc).astimezone().strftime("%Y-%m-%d %H:%M:%S")
    )
    audio_duration_s: float | None = None
    stt_model: str = ""
    llm_model: str = ""
    tts_model: str = ""
    tts_provider: str = ""
    error_message: str | None = None

    @property
    def total_stage_ms(self) -> float:
        """Total Latency = STT Time + LLM Time + TTS Time."""
        return round(max(0.0, self.stt_ms) + max(0.0, self.llm_ms) + max(0.0, self.tts_ms), 2)

    @property
    def overhead_ms(self) -> float:
        """Non-stage overhead measured as wall-clock minus sum of API stages."""
        return round(max(0.0, self.wall_clock_ms - self.total_stage_ms), 2)

    @property
    def is_success(self) -> bool:
        """Return True when the full STT -> LLM -> TTS pipeline succeeded."""
        return self.status == "success"

    @property
    def stage_breakdown_ms(self) -> dict[str, float]:
        return {
            "STT": round(max(0.0, self.stt_ms), 2),
            "LLM": round(max(0.0, self.llm_ms), 2),
            "TTS": round(max(0.0, self.tts_ms), 2),
        }

    @property
    def bottleneck_stage(self) -> str | None:
        """Return the stage name with the highest latency, or None if all are zero."""
        if self.total_stage_ms <= 0:
            return None
        breakdown = self.stage_breakdown_ms
        return max(breakdown, key=breakdown.get)

    @property
    def bottleneck_share_pct(self) -> float:
        """Return the bottleneck stage's percentage share of total stage latency."""
        if self.total_stage_ms <= 0 or self.bottleneck_stage is None:
            return 0.0
        return round((self.stage_breakdown_ms[self.bottleneck_stage] / self.total_stage_ms) * 100.0, 1)


def compute_summary_metrics(records: Iterable[StageTiming]) -> dict[str, object]:
    """Compute aggregate KPIs and bottleneck analysis across pipeline runs."""
    items = list(records)
    total_requests = len(items)
    successful = [r for r in items if r.is_success]
    successful_count = len(successful)
    failed_count = total_requests - successful_count

    if total_requests == 0:
        return {
            "total_requests": 0,
            "successful_requests": 0,
            "failed_requests": 0,
            "success_rate_pct": 0.0,
            "total_processing_s": 0.0,
            "avg_stt_ms": 0.0,
            "avg_llm_ms": 0.0,
            "avg_tts_ms": 0.0,
            "avg_total_stage_ms": 0.0,
            "avg_wall_clock_ms": 0.0,
            "avg_overhead_ms": 0.0,
            "bottleneck_stage": None,
            "bottleneck_share_pct": 0.0,
            "bottleneck_explanation": (
                "No pipeline runs recorded yet. Process an audio request to see live latency "
                "comparisons and bottleneck insights."
            ),
        }

    # Use successful full-pipeline runs for fair end-to-end averages when available.
    sample = successful if successful else items
    n = len(sample)

    avg_stt = sum(r.stt_ms for r in sample) / n
    avg_llm = sum(r.llm_ms for r in sample) / n
    avg_tts = sum(r.tts_ms for r in sample) / n
    avg_stage_sum = sum(r.total_stage_ms for r in sample) / n
    avg_wall = sum(r.wall_clock_ms for r in sample) / n
    avg_overhead = sum(r.overhead_ms for r in sample) / n
    total_processing_s = sum(r.wall_clock_ms for r in items) / 1000.0

    stage_avgs = {"STT": avg_stt, "LLM": avg_llm, "TTS": avg_tts}
    total_avg = sum(stage_avgs.values())
    if total_avg > 0:
        bottleneck = max(stage_avgs, key=stage_avgs.get)
        share_pct = round((stage_avgs[bottleneck] / total_avg) * 100.0, 1)
        explanation = _build_bottleneck_explanation(bottleneck, share_pct, stage_avgs[bottleneck], avg_stage_sum)
    else:
        bottleneck = None
        share_pct = 0.0
        explanation = "Stage timings are zero; unable to determine a bottleneck yet."

    return {
        "total_requests": total_requests,
        "successful_requests": successful_count,
        "failed_requests": failed_count,
        "success_rate_pct": round((successful_count / total_requests) * 100.0, 1),
        "total_processing_s": round(total_processing_s, 3),
        "avg_stt_ms": round(avg_stt, 2),
        "avg_llm_ms": round(avg_llm, 2),
        "avg_tts_ms": round(avg_tts, 2),
        "avg_total_stage_ms": round(avg_stage_sum, 2),
        "avg_wall_clock_ms": round(avg_wall, 2),
        "avg_overhead_ms": round(avg_overhead, 2),
        "bottleneck_stage": bottleneck,
        "bottleneck_share_pct": share_pct,
        "bottleneck_explanation": explanation,
    }


def _build_bottleneck_explanation(
    stage: str,
    share_pct: float,
    stage_ms: float,
    total_ms: float,
) -> str:
    """Return a clear, practical explanation of the slowest pipeline stage."""
    tips = {
        "STT": (
            "Audio upload size, encoding format, and recording length drive transcription time. "
            "Trimming silence and using 16 kHz mono audio typically speeds up STT."
        ),
        "LLM": (
            "Prompt/history length, reasoning effort, and output token count drive LLM latency. "
            "Keeping responses concise and using a fast reasoning effort (e.g., low or none) reduces delay."
        ),
        "TTS": (
            "Synthesizing longer spoken replies increases audio generation time. "
            "Keeping assistant responses short and conversational minimizes TTS latency."
        ),
    }
    return (
        f"**{stage}** is currently the primary bottleneck, averaging **{format_ms(stage_ms)}** "
        f"({share_pct:.1f}% of the **{format_ms(total_ms)}** summed stage latency). "
        f"{tips.get(stage, '')}"
    )


def records_to_dataframe(records: Iterable[StageTiming]) -> pd.DataFrame:
    """Convert StageTiming records to a tidy Pandas DataFrame for Plotly charts."""
    rows = []
    for idx, rec in enumerate(records, start=1):
        rows.append(
            {
                "Turn": f"#{idx}",
                "Run Index": idx,
                "Request ID": rec.request_id,
                "Timestamp": rec.timestamp,
                "Status": rec.status,
                "STT (ms)": round(rec.stt_ms, 2),
                "LLM (ms)": round(rec.llm_ms, 2),
                "TTS (ms)": round(rec.tts_ms, 2),
                "Total Stage (ms)": rec.total_stage_ms,
                "Wall Clock (ms)": round(rec.wall_clock_ms, 2),
                "Overhead (ms)": rec.overhead_ms,
                "Bottleneck": rec.bottleneck_stage or "N/A",
                "STT Model": rec.stt_model,
                "LLM Model": rec.llm_model,
                "TTS Model": rec.tts_model,
            }
        )
    return pd.DataFrame(rows)
