"""Conversation History view for VOXAI."""

from __future__ import annotations

import streamlit as st

from components.styles import escape_html, render_page_header
from src.audio_utils import mime_type_for_extension
from src.conversation_manager import ConversationManager
from src.performance import format_ms


def render_history(manager: ConversationManager) -> None:
    """Display session conversation history with playback and clear controls."""
    render_page_header(
        "Conversation History",
        "Review transcribed messages, AI replies, processing latencies, and audio playback for this session.",
    )

    turns = manager.turns
    top_left, top_right = st.columns([3, 1])
    with top_left:
        st.markdown(
            f'<span class="vx-pill vx-pill-info">{len(turns)} conversation turn(s) stored in session</span>',
            unsafe_allow_html=True,
        )
    with top_right:
        if st.button("🗑️ Clear History", type="secondary", width="stretch", disabled=not turns):
            manager.clear_history(clear_timings=False)
            st.session_state.pop("last_pipeline_result", None)
            st.toast("Conversation history cleared.", icon="🧹")
            st.rerun()

    st.markdown("<div style='height:0.6rem'></div>", unsafe_allow_html=True)

    if not turns:
        st.markdown(
            """
            <div class="vx-card" style="text-align:center;padding:2.4rem 1.4rem;">
                <div style="font-size:2rem;margin-bottom:0.4rem;">💬</div>
                <div style="color:#E2E8F0;font-weight:600;">No conversations yet</div>
                <div style="color:#94A3B8;font-size:0.86rem;margin-top:0.25rem;">
                    Head over to <strong>Voice Assistant</strong> to record or upload audio and start chatting.
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )
        return

    # Show newest turns first for quick inspection.
    for idx, turn in enumerate(reversed(turns), start=1):
        display_num = len(turns) - idx + 1
        source_badge = "🎙️ Mic" if turn.input_source == "microphone" else "📁 Upload"
        status_pill = (
            '<span class="vx-pill vx-pill-ok">Success</span>'
            if turn.timing.is_success
            else '<span class="vx-pill vx-pill-warn">Partial (TTS failed)</span>'
        )
        st.markdown(
            f"""
            <div class="vx-card">
                <div style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:0.5rem;margin-bottom:0.75rem;">
                    <div style="display:flex;align-items:center;gap:0.5rem;flex-wrap:wrap;">
                        <strong style="color:#F8FAFC;">Turn #{display_num}</strong>
                        <span class="vx-pill vx-pill-info">{source_badge}</span>
                        {status_pill}
                    </div>
                    <div style="font-size:0.78rem;color:#94A3B8;">
                        {escape_html(turn.timestamp)} · Wall Clock: <strong style="color:#E2E8F0;">{format_ms(turn.timing.wall_clock_ms)}</strong>
                        (STT {format_ms(turn.timing.stt_ms)} · LLM {format_ms(turn.timing.llm_ms)} · TTS {format_ms(turn.timing.tts_ms)})
                    </div>
                </div>
                <div class="vx-msg-card vx-msg-user" style="margin-bottom:0.65rem;">
                    <div class="vx-msg-label" style="color:#7DD3FC;">User</div>
                    <div style="color:#F1F5F9;">{escape_html(turn.user_text)}</div>
                </div>
                <div class="vx-msg-card vx-msg-ai" style="margin-bottom:0.35rem;">
                    <div class="vx-msg-label" style="color:#C4B5FD;">VOXAI</div>
                    <div style="color:#F8FAFC;">{escape_html(turn.assistant_text)}</div>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        if turn.audio_bytes:
            a_col, d_col = st.columns([3.2, 1])
            with a_col:
                try:
                    st.audio(turn.audio_bytes, format=mime_type_for_extension(turn.audio_format))
                except Exception as exc:
                    st.caption(f"Playback unavailable: {exc}")
            with d_col:
                st.download_button(
                    f"⬇️ {turn.audio_format.upper()}",
                    data=turn.audio_bytes,
                    file_name=f"voxai_turn_{display_num}_{turn.turn_id}.{turn.audio_format}",
                    mime=mime_type_for_extension(turn.audio_format),
                    key=f"hist_dl_{turn.turn_id}",
                    width="stretch",
                )
        elif turn.tts_error:
            st.caption(f"Audio unavailable: {turn.tts_error}")

        st.markdown("<div style='height:0.3rem'></div>", unsafe_allow_html=True)
