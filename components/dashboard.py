"""Home Dashboard view for VOXAI."""

from __future__ import annotations

import streamlit as st

from components.styles import animated_waveform_html, escape_html, get_logo_data_uri, render_kpi_card
from config import APP_NAME, APP_TAGLINE, Settings
from src.conversation_manager import ConversationManager
from src.performance import compute_summary_metrics, format_ms, format_seconds


def render_dashboard(manager: ConversationManager, settings: Settings) -> None:
    """Render VOXAI branding, welcome hero, KPIs, and quick-start action."""
    summary = compute_summary_metrics(manager.all_timings)
    logo_uri = get_logo_data_uri()
    logo_img = (
        f'<img src="{logo_uri}" alt="VOXAI Logo" '
        'style="width:52px;height:52px;border-radius:14px;'
        'box-shadow:0 0 28px rgba(99,102,241,0.45);" />'
        if logo_uri
        else ""
    )

    api_pill = (
        '<span class="vx-pill vx-pill-ok">● OpenAI API Configured</span>'
        if settings.has_api_key
        else '<span class="vx-pill vx-pill-warn">● API Key Missing (.env)</span>'
    )

    st.markdown(
        f"""
        <div class="vx-hero">
            <div style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:1.5rem;">
                <div style="flex:1;min-width:260px;">
                    <div class="vx-eyebrow">Live STT → LLM → TTS Pipeline</div>
                    <div style="display:flex;align-items:center;gap:0.9rem;margin-bottom:0.4rem;">
                        {logo_img}
                        <div>
                            <h1 class="vx-hero-title">
                                <span class="vx-grad-text">{escape_html(APP_NAME)}</span>
                            </h1>
                            <div style="color:#E2E8F0;font-weight:500;font-size:1.05rem;">
                                {escape_html(APP_TAGLINE)}
                            </div>
                        </div>
                    </div>
                    <p class="vx-hero-desc">
                        Welcome to your end-to-end intelligent voice assistant. Speak naturally or
                        upload audio to transcribe with OpenAI speech recognition, reason over live
                        conversation context, and listen to natural synthesized speech—with full
                        per-stage latency telemetry.
                    </p>
                    <div style="margin-top:0.85rem;display:flex;gap:0.6rem;flex-wrap:wrap;align-items:center;">
                        {api_pill}
                        <span class="vx-pill vx-pill-info">TTS Voice: {escape_html(settings.tts_voice.title())}</span>
                        <span class="vx-pill vx-pill-info">Provider: {escape_html(settings.tts_provider.upper())}</span>
                    </div>
                </div>
                <div style="min-width:160px;text-align:center;">
                    {animated_waveform_html()}
                    <div style="font-size:0.74rem;color:#94A3B8;margin-top:0.5rem;letter-spacing:0.06em;text-transform:uppercase;">
                        Voice Engine Ready
                    </div>
                </div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    col_cta, col_info = st.columns([1.2, 2.8])
    with col_cta:
        if st.button("🎙️  Launch Voice Assistant", type="primary", width="stretch"):
            st.session_state["active_page"] = "Voice Assistant"
            st.rerun()
    with col_info:
        if not settings.has_api_key:
            st.warning(
                "Add a valid `OPENAI_API_KEY` to `.env` (see `.env.example`) to run live voice requests."
            )
        elif settings.tts_shutdown_date:
            st.info(
                f"Active TTS model `{settings.tts_model}` is scheduled for shutdown on "
                f"**{settings.tts_shutdown_date}**. VOXAI includes a ready Realtime API "
                f"replacement path (`OPENAI_TTS_PROVIDER=realtime` → `{settings.tts_realtime_model}`)."
            )

    st.markdown("<div style='height:0.6rem'></div>", unsafe_allow_html=True)

    # KPI Row
    k1, k2, k3, k4 = st.columns(4)
    with k1:
        render_kpi_card(
            "Total Conversations",
            str(len(manager.turns)),
            "Completed turns this session",
        )
    with k2:
        render_kpi_card(
            "Total Processing Time",
            format_seconds(float(summary["total_processing_s"])),
            "Cumulative wall-clock time",
        )
    with k3:
        avg_wall = float(summary["avg_wall_clock_ms"])
        render_kpi_card(
            "Avg Response Time",
            format_ms(avg_wall) if avg_wall > 0 else "—",
            "End-to-end wall-clock latency",
        )
    with k4:
        succ = int(summary["successful_requests"])
        total = int(summary["total_requests"])
        sub = f"{summary['success_rate_pct']:.1f}% success rate" if total > 0 else "No requests yet"
        render_kpi_card("Successful Requests", str(succ), sub)

    st.markdown("<div style='height:0.5rem'></div>", unsafe_allow_html=True)

    # Architecture & Capabilities overview
    c_left, c_right = st.columns([1.45, 1])
    with c_left:
        st.markdown(
            f"""
            <div class="vx-card">
                <div class="vx-kpi-label">Active AI Pipeline Architecture</div>
                <div class="vx-pipeline">
                    <span class="vx-step">🎙️ Audio Input</span>
                    <span class="vx-arrow">→</span>
                    <span class="vx-step">📝 {escape_html(settings.stt_model)}</span>
                    <span class="vx-arrow">→</span>
                    <span class="vx-step">🧠 {escape_html(settings.llm_model)}</span>
                    <span class="vx-arrow">→</span>
                    <span class="vx-step">🔊 {escape_html(settings.active_tts_model)}</span>
                    <span class="vx-arrow">→</span>
                    <span class="vx-step">▶️ Voice Reply</span>
                </div>
                <p style="color:#94A3B8;font-size:0.86rem;line-height:1.6;margin-top:0.9rem;margin-bottom:0;">
                    Every request executes real OpenAI API calls and records independent
                    <code>STT</code>, <code>LLM</code>, <code>TTS</code>, summed stage latency,
                    and actual wall-clock end-to-end timing. If TTS fails, your real LLM reply is
                    always preserved and displayed.
                </p>
            </div>
            """,
            unsafe_allow_html=True,
        )
    with c_right:
        bottleneck = summary["bottleneck_stage"]
        bottleneck_text = (
            f"Current bottleneck: **{bottleneck}** ({summary['bottleneck_share_pct']:.1f}% of stage time)"
            if bottleneck
            else "Process your first audio turn to unlock live bottleneck insights."
        )
        st.markdown(
            f"""
            <div class="vx-card">
                <div class="vx-kpi-label">Performance Snapshot</div>
                <div style="color:#E2E8F0;font-size:0.9rem;line-height:1.55;">
                    <div style="margin-bottom:0.35rem;">Avg STT: <strong>{format_ms(float(summary['avg_stt_ms']) if summary['avg_stt_ms'] else None)}</strong></div>
                    <div style="margin-bottom:0.35rem;">Avg LLM: <strong>{format_ms(float(summary['avg_llm_ms']) if summary['avg_llm_ms'] else None)}</strong></div>
                    <div style="margin-bottom:0.45rem;">Avg TTS: <strong>{format_ms(float(summary['avg_tts_ms']) if summary['avg_tts_ms'] else None)}</strong></div>
                    <div style="color:#94A3B8;font-size:0.82rem;">{escape_html(bottleneck_text.replace('**', ''))}</div>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )
