"""Performance Analytics dashboard using Plotly and Pandas."""

from __future__ import annotations

import plotly.graph_objects as go
import streamlit as st

from components.styles import (
    ACCENT_BLUE,
    ACCENT_CYAN,
    ACCENT_EMERALD,
    ACCENT_VIOLET,
    escape_html,
    plotly_dark_layout,
    render_kpi_card,
    render_page_header,
)
from src.conversation_manager import ConversationManager
from src.performance import compute_summary_metrics, format_ms, records_to_dataframe


def render_analytics(manager: ConversationManager) -> None:
    """Render stage-by-stage latency charts, summary metrics, and bottleneck analysis."""
    render_page_header(
        "Performance Analytics",
        "Inspect real measured STT, LLM, TTS, summed stage, and wall-clock latencies across your session.",
    )

    records = manager.all_timings
    summary = compute_summary_metrics(records)

    if not records:
        st.markdown(
            """
            <div class="vx-card" style="text-align:center;padding:2.6rem 1.5rem;">
                <div style="font-size:2.1rem;margin-bottom:0.45rem;">📊</div>
                <div style="color:#E2E8F0;font-weight:600;">No latency data recorded yet</div>
                <div style="color:#94A3B8;font-size:0.88rem;margin-top:0.3rem;">
                    Run at least one request in <strong>Voice Assistant</strong> to populate live
                    stage comparisons and bottleneck analysis. VOXAI never displays simulated metrics.
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )
        return

    # KPI Row
    c1, c2, c3, c4, c5 = st.columns(5)
    with c1:
        render_kpi_card("Avg STT", format_ms(float(summary["avg_stt_ms"])), "Speech-to-Text")
    with c2:
        render_kpi_card("Avg LLM", format_ms(float(summary["avg_llm_ms"])), "Responses API")
    with c3:
        render_kpi_card("Avg TTS", format_ms(float(summary["avg_tts_ms"])), "Speech synthesis")
    with c4:
        render_kpi_card(
            "Avg Wall Clock",
            format_ms(float(summary["avg_wall_clock_ms"])),
            f"Stage sum: {format_ms(float(summary['avg_total_stage_ms']))}",
        )
    with c5:
        render_kpi_card(
            "Successful",
            f"{summary['successful_requests']}/{summary['total_requests']}",
            f"{summary['success_rate_pct']:.1f}% success rate",
        )

    # Bottleneck explanation card
    bottleneck = summary["bottleneck_stage"]
    explanation_html = escape_html(str(summary["bottleneck_explanation"])).replace("**", "")
    badge_color = "vx-pill-warn" if bottleneck else "vx-pill-info"
    badge_text = f"Bottleneck: {bottleneck}" if bottleneck else "Analyzing"
    st.markdown(
        f"""
        <div class="vx-card" style="border-color:rgba(139,92,246,0.34);">
            <div style="display:flex;align-items:center;gap:0.6rem;margin-bottom:0.45rem;flex-wrap:wrap;">
                <span class="vx-kpi-label" style="margin:0;">Pipeline Bottleneck Analysis</span>
                <span class="vx-pill {badge_color}">{escape_html(badge_text)}</span>
            </div>
            <div style="color:#E2E8F0;font-size:0.93rem;line-height:1.6;">
                {explanation_html}
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    df = records_to_dataframe(records)

    chart_left, chart_right = st.columns([1.45, 1])
    with chart_left:
        # Stacked stage bar chart + wall clock line
        fig_stages = go.Figure()
        fig_stages.add_trace(
            go.Bar(name="STT", x=df["Turn"], y=df["STT (ms)"], marker_color=ACCENT_CYAN)
        )
        fig_stages.add_trace(
            go.Bar(name="LLM", x=df["Turn"], y=df["LLM (ms)"], marker_color=ACCENT_VIOLET)
        )
        fig_stages.add_trace(
            go.Bar(name="TTS", x=df["Turn"], y=df["TTS (ms)"], marker_color=ACCENT_BLUE)
        )
        fig_stages.add_trace(
            go.Scatter(
                name="Wall Clock",
                x=df["Turn"],
                y=df["Wall Clock (ms)"],
                mode="lines+markers",
                line=dict(color=ACCENT_EMERALD, width=2.5),
                marker=dict(size=7, color=ACCENT_EMERALD),
            )
        )
        fig_stages.update_layout(
            title=dict(text="Latency per Request (ms)", font=dict(color="#F8FAFC", size=15)),
            barmode="stack",
            yaxis_title="Latency (ms)",
        )
        plotly_dark_layout(fig_stages, height=360)
        st.plotly_chart(fig_stages, width="stretch", config={"displayModeBar": False})

    with chart_right:
        # Average stage share donut chart
        labels = ["STT", "LLM", "TTS"]
        values = [
            float(summary["avg_stt_ms"]),
            float(summary["avg_llm_ms"]),
            float(summary["avg_tts_ms"]),
        ]
        fig_share = go.Figure(
            data=[
                go.Pie(
                    labels=labels,
                    values=values,
                    hole=0.62,
                    marker=dict(colors=[ACCENT_CYAN, ACCENT_VIOLET, ACCENT_BLUE]),
                    textinfo="label+percent",
                    textfont=dict(color="#F8FAFC", size=12),
                )
            ]
        )
        fig_share.update_layout(
            title=dict(text="Average Stage Share", font=dict(color="#F8FAFC", size=15)),
            annotations=[
                dict(
                    text=f"{format_ms(float(summary['avg_total_stage_ms']))}<br>Stage Sum",
                    x=0.5,
                    y=0.5,
                    font=dict(size=14, color="#F8FAFC"),
                    showarrow=False,
                )
            ],
        )
        plotly_dark_layout(fig_share, height=360)
        st.plotly_chart(fig_share, width="stretch", config={"displayModeBar": False})

    # Formula transparency note & raw request table
    st.markdown(
        f"""
        <div class="vx-card" style="padding:0.95rem 1.2rem;">
            <div class="vx-kpi-label" style="margin-bottom:0.25rem;">Measurement Methodology</div>
            <div style="color:#CBD5E1;font-size:0.84rem;line-height:1.55;">
                <strong>Total Stage Latency</strong> = STT + LLM + TTS (measured with
                <code>time.perf_counter()</code>). <strong>Wall-Clock End-to-End</strong> is
                measured separately around the entire pipeline call. The difference
                (<strong>Overhead</strong>, averaging <strong>{format_ms(float(summary['avg_overhead_ms']))}</strong>)
                reflects validation, temp-file I/O, and client/network overhead.
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    with st.expander("📋 Raw Pipeline Timing Records", expanded=False):
        st.dataframe(
            df[
                [
                    "Turn",
                    "Timestamp",
                    "Status",
                    "STT (ms)",
                    "LLM (ms)",
                    "TTS (ms)",
                    "Total Stage (ms)",
                    "Wall Clock (ms)",
                    "Overhead (ms)",
                    "Bottleneck",
                ]
            ],
            width="stretch",
            hide_index=True,
        )

    if st.button("🧹 Reset Analytics & Session History", type="secondary"):
        manager.clear_history(clear_timings=True)
        st.session_state.pop("last_pipeline_result", None)
        st.toast("Session analytics cleared.", icon="🧹")
        st.rerun()
