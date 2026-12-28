"""Settings page for VOXAI — safe runtime configuration without exposing secrets."""

from __future__ import annotations

import streamlit as st

from components.styles import escape_html, render_page_header
from config import (
    SUPPORTED_LLM_MODELS,
    SUPPORTED_REASONING_EFFORTS,
    SUPPORTED_TTS_VOICES,
    Settings,
    load_settings,
)

VOICE_DESCRIPTIONS: dict[str, str] = {
    "coral": "Warm, friendly, natural (recommended)",
    "alloy": "Neutral and balanced",
    "ash": "Clear, calm, conversational",
    "ballad": "Warm and expressive",
    "cedar": "Crisp, high clarity",
    "echo": "Strong, deep, confident",
    "fable": "Articulate and expressive",
    "marin": "Bright, clear, modern",
    "nova": "Energetic and friendly",
    "onyx": "Deep and authoritative",
    "sage": "Calm, professional, clear",
    "shimmer": "Soft, gentle, refined",
    "verse": "Natural and conversational",
}


def get_runtime_overrides(base_settings: Settings) -> dict[str, object]:
    """Return initialized session runtime override dictionary."""
    if "voxai_prefs" not in st.session_state:
        st.session_state["voxai_prefs"] = {
            "tts_voice": base_settings.tts_voice,
            "llm_model": base_settings.llm_model,
            "llm_reasoning_effort": base_settings.llm_reasoning_effort,
            "tts_provider": base_settings.tts_provider,
            "auto_play": True,
            "show_latency_bar": True,
        }
    return st.session_state["voxai_prefs"]


def render_settings(base_settings: Settings) -> None:
    """Render VOXAI Settings & Model Configuration page."""
    render_page_header(
        "Settings",
        "Customize voice personality, OpenAI model preferences, playback, and environment status.",
    )

    prefs = get_runtime_overrides(base_settings)

    left, right = st.columns([1.3, 1], gap="large")

    with left:
        st.markdown(
            '<div class="vx-card"><div class="vx-kpi-label">Voice & Model Preferences</div>',
            unsafe_allow_html=True,
        )

        voice_idx = (
            SUPPORTED_TTS_VOICES.index(prefs["tts_voice"])
            if prefs["tts_voice"] in SUPPORTED_TTS_VOICES
            else 0
        )
        selected_voice = st.selectbox(
            "TTS Voice",
            options=list(SUPPORTED_TTS_VOICES),
            index=voice_idx,
            format_func=lambda v: f"{v.title()} — {VOICE_DESCRIPTIONS.get(v, 'Natural voice')}",
        )

        model_options = list(SUPPORTED_LLM_MODELS)
        if base_settings.llm_model not in model_options:
            model_options.insert(0, base_settings.llm_model)
        if prefs["llm_model"] not in model_options:
            model_options.insert(0, str(prefs["llm_model"]))

        selected_llm = st.selectbox(
            "LLM Model (Responses API)",
            options=model_options,
            index=model_options.index(str(prefs["llm_model"])),
        )

        eff_idx = (
            SUPPORTED_REASONING_EFFORTS.index(prefs["llm_reasoning_effort"])
            if prefs["llm_reasoning_effort"] in SUPPORTED_REASONING_EFFORTS
            else 1
        )
        selected_effort = st.selectbox(
            "Reasoning Effort",
            options=list(SUPPORTED_REASONING_EFFORTS),
            index=eff_idx,
            help="Lower effort responds faster for natural voice chat.",
        )

        provider_options = ["speech", "realtime"]
        selected_provider = st.selectbox(
            "Text-to-Speech Provider",
            options=provider_options,
            index=provider_options.index(str(prefs["tts_provider"]))
            if prefs["tts_provider"] in provider_options
            else 0,
            format_func=lambda p: (
                "REST Speech API (/v1/audio/speech)"
                if p == "speech"
                else "Realtime WebSocket API (gpt-realtime-2.1-mini)"
            ),
            help="OpenAI scheduled /v1/audio/speech models for shutdown on January 6, 2027.",
        )

        if selected_provider == "speech" and base_settings.tts_shutdown_date:
            st.warning(
                f"`{base_settings.tts_model}` on `/v1/audio/speech` is scheduled for shutdown on "
                f"**{base_settings.tts_shutdown_date}**. You can switch to **Realtime WebSocket API** "
                f"(`{base_settings.tts_realtime_model}`) right here or in `.env`."
            )

        st.divider()
        auto_play = st.toggle(
            "Auto-play generated voice replies",
            value=bool(prefs.get("auto_play", True)),
        )
        show_latency_bar = st.toggle(
            "Show compact latency summary beneath replies",
            value=bool(prefs.get("show_latency_bar", True)),
        )

        prefs.update(
            {
                "tts_voice": selected_voice,
                "llm_model": selected_llm,
                "llm_reasoning_effort": selected_effort,
                "tts_provider": selected_provider,
                "auto_play": auto_play,
                "show_latency_bar": show_latency_bar,
            }
        )
        st.markdown("</div>", unsafe_allow_html=True)

    with right:
        status_pill = (
            '<span class="vx-pill vx-pill-ok">● OpenAI Key Connected</span>'
            if base_settings.has_api_key
            else '<span class="vx-pill vx-pill-warn">● OpenAI Key Missing</span>'
        )
        st.markdown(
            f"""
            <div class="vx-card">
                <div class="vx-kpi-label">Environment & API Status</div>
                <div style="margin:0.5rem 0 0.85rem 0;">{status_pill}</div>
                <div style="font-size:0.86rem;color:#CBD5E1;line-height:1.85;">
                    <div><strong>STT Model:</strong> {escape_html(base_settings.stt_model)}</div>
                    <div><strong>Default LLM:</strong> {escape_html(base_settings.llm_model)}</div>
                    <div><strong>REST TTS Model:</strong> {escape_html(base_settings.tts_model)}</div>
                    <div><strong>Realtime TTS Model:</strong> {escape_html(base_settings.tts_realtime_model)}</div>
                    <div><strong>Output Format:</strong> {escape_html(base_settings.tts_format.upper())}</div>
                    <div><strong>Max Upload Size:</strong> {base_settings.max_audio_mb} MB</div>
                    <div><strong>Request Timeout:</strong> {base_settings.request_timeout_seconds:.0f} s</div>
                </div>
                <div style="margin-top:0.9rem;font-size:0.78rem;color:#94A3B8;line-height:1.55;">
                    Security note: Your <code>OPENAI_API_KEY</code> is loaded locally from
                    <code>.env</code> and is never displayed, logged, or sent anywhere except OpenAI's API.
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        if st.button("↻ Reload .env Configuration", type="primary", width="stretch"):
            reloaded = load_settings(reload_env=True)
            st.session_state["voxai_prefs"]["tts_voice"] = reloaded.tts_voice
            st.session_state["voxai_prefs"]["llm_model"] = reloaded.llm_model
            st.session_state["voxai_prefs"]["llm_reasoning_effort"] = reloaded.llm_reasoning_effort
            st.session_state["voxai_prefs"]["tts_provider"] = reloaded.tts_provider
            st.toast("Reloaded .env configuration.", icon="🔄")
            st.rerun()

        if st.button("↩️ Reset Preferences to .env Defaults", type="secondary", width="stretch"):
            st.session_state.pop("voxai_prefs", None)
            st.toast("Preferences reset to .env defaults.")
            st.rerun()
