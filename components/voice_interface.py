"""Primary futuristic Voice Assistant chat screen centered around the glowing AI orb."""

from __future__ import annotations

from dataclasses import replace

import plotly.graph_objects as go
import streamlit as st

from components.orb import OrbState, render_ai_orb
from components.settings_view import get_runtime_overrides
from components.styles import escape_html, plotly_dark_layout
from config import SUPPORTED_AUDIO_EXTENSIONS, Settings
from src.audio_utils import (
    AudioValidationError,
    extract_waveform_points,
    format_bytes,
    mime_type_for_extension,
    validate_audio_bytes,
)
from src.conversation_manager import ConversationManager
from src.performance import format_ms
from src.voice_pipeline import PipelineResult, run_voice_pipeline


def _init_voice_state() -> None:
    st.session_state.setdefault("voice_orb_state", "idle")
    st.session_state.setdefault("voice_status_text", "Your voice assistant is ready.")
    st.session_state.setdefault("voice_sub_text", "Tap the microphone or upload audio to begin")
    st.session_state.setdefault("voice_input_mode", "mic")  # "mic" | "upload"
    st.session_state.setdefault("mic_nonce", 0)
    st.session_state.setdefault("upload_nonce", 0)
    st.session_state.setdefault("replay_nonce", 0)
    st.session_state.setdefault("show_recorder_panel", True)
    st.session_state.setdefault("pending_autoplay", False)


def _apply_prefs(base_settings: Settings) -> tuple[Settings, bool, bool]:
    prefs = get_runtime_overrides(base_settings)
    active = replace(
        base_settings,
        tts_voice=str(prefs.get("tts_voice", base_settings.tts_voice)),
        llm_model=str(prefs.get("llm_model", base_settings.llm_model)),
        llm_reasoning_effort=str(prefs.get("llm_reasoning_effort", base_settings.llm_reasoning_effort)),
        tts_provider=str(prefs.get("tts_provider", base_settings.tts_provider)),
    )
    return active, bool(prefs.get("auto_play", True)), bool(prefs.get("show_latency_bar", True))


def _render_compact_waveform(data: bytes, extension: str) -> None:
    points = extract_waveform_points(data, extension, num_points=48)
    if not points:
        return
    fig = go.Figure(
        data=[
            go.Bar(
                x=list(range(len(points))),
                y=points,
                marker=dict(
                    color=points,
                    colorscale=[[0.0, "#6366F1"], [0.5, "#3B82F6"], [1.0, "#22D3EE"]],
                    line=dict(width=0),
                ),
                hoverinfo="skip",
            )
        ]
    )
    plotly_dark_layout(fig, height=70)
    fig.update_layout(
        margin=dict(l=2, r=2, t=2, b=2),
        showlegend=False,
        xaxis=dict(visible=False),
        yaxis=dict(visible=False, range=[0, 1.08]),
        bargap=0.25,
    )
    st.plotly_chart(fig, width="stretch", config={"displayModeBar": False})


def _set_orb(state: OrbState, text: str, sub: str = "") -> None:
    st.session_state["voice_orb_state"] = state
    st.session_state["voice_status_text"] = text
    st.session_state["voice_sub_text"] = sub


def render_voice_interface(manager: ConversationManager, base_settings: Settings) -> None:
    """Render VOXAI's primary orb-centric voice chat experience."""
    _init_voice_state()
    active_settings, auto_play, show_latency_bar = _apply_prefs(base_settings)

    last_result: PipelineResult | None = st.session_state.get("last_pipeline_result")
    has_audio_reply = bool(last_result and last_result.audio_bytes)

    # Check if pending audio exists in current active input widget
    mic_key = f"voxai_mic_{st.session_state['mic_nonce']}"
    upload_key = f"voxai_upload_{st.session_state['upload_nonce']}"

    audio_bytes: bytes | None = None
    audio_filename: str = "mic_recording.wav"
    input_source: str = "microphone"

    # Surface API key alert cleanly without hiding the orb
    if not base_settings.has_api_key:
        st.warning(
            "OpenAI API key is not configured. Add `OPENAI_API_KEY` to `.env` and reload in **Settings**."
        )

    # --- Central AI Orb Stage (always visually dominant) ---
    orb_placeholder = st.empty()

    def draw_orb(state: OrbState, text: str, sub: str = "") -> None:
        with orb_placeholder.container():
            render_ai_orb(state=state, status_text=text, sub_text=sub, height=345)

    # Initial orb display reflects live state
    current_state: OrbState = st.session_state["voice_orb_state"]
    draw_orb(
        current_state,
        st.session_state["voice_status_text"],
        st.session_state["voice_sub_text"],
    )

    # --- Input capture strip (clean, centered, subtle) ---
    input_col_pad_l, input_col, input_col_pad_r = st.columns([1, 2.4, 1])
    with input_col:
        mode = st.session_state["voice_input_mode"]
        if mode == "mic":
            if hasattr(st, "audio_input"):
                recorded = st.audio_input(
                    "Record your voice",
                    sample_rate=16000,
                    key=mic_key,
                    label_visibility="collapsed",
                    help="Click the microphone icon to start/stop recording (16 kHz mono WAV).",
                )
                if recorded is not None:
                    audio_bytes = recorded.getvalue()
                    audio_filename = getattr(recorded, "name", None) or "mic_recording.wav"
                    input_source = "microphone"
            else:
                st.info("Browser microphone capture requires a newer Streamlit version. Switching to upload mode.")
                st.session_state["voice_input_mode"] = "upload"
        else:
            uploaded = st.file_uploader(
                "Upload audio clip",
                type=list(SUPPORTED_AUDIO_EXTENSIONS),
                key=upload_key,
                label_visibility="collapsed",
                help=f"Supported: {', '.join(e.upper() for e in SUPPORTED_AUDIO_EXTENSIONS)}",
            )
            if uploaded is not None:
                audio_bytes = uploaded.getvalue()
                audio_filename = uploaded.name or "uploaded_audio.wav"
                input_source = "upload"

        # Show validation feedback + compact real WAV waveform when audio is ready
        validated_ok = False
        if audio_bytes is not None:
            try:
                info = validate_audio_bytes(audio_bytes, audio_filename, settings=active_settings)
                validated_ok = True
                dur_part = f" · {info.duration_seconds:.1f}s" if info.duration_seconds else ""
                st.markdown(
                    f'<div style="text-align:center;margin:0.25rem 0;">'
                    f'<span class="vx-pill vx-pill-ok">● Ready · {escape_html(info.extension.upper())}'
                    f' · {escape_html(format_bytes(info.size_bytes))}{escape_html(dur_part)}</span></div>',
                    unsafe_allow_html=True,
                )
                _render_compact_waveform(audio_bytes, info.extension)
                # Switch orb gently to listening/captured state if currently idle
                if st.session_state["voice_orb_state"] == "idle":
                    _set_orb(
                        "listening",
                        "I'm listening. Ready to respond.",
                        "Tap Stop / Send to process your message",
                    )
                    draw_orb(
                        "listening",
                        "I'm listening. Ready to respond.",
                        "Tap Stop / Send to process your message",
                    )
            except AudioValidationError as exc:
                _set_orb("error", "Audio input needs attention.", exc.message)
                draw_orb("error", "Audio input needs attention.", exc.message)
                st.error(exc.message)

    # --- Sleek Circular Voice Controls Below the Orb ---
    st.markdown("<div style='height:0.35rem'></div>", unsafe_allow_html=True)
    with st.container(key="vx_controls_row"):
        _, c_cancel, c_mode, c_mic, c_replay, c_dl, _ = st.columns([0.9, 1, 1, 1.25, 1, 1, 0.9])

        with c_cancel:
            cancel_clicked = st.button(
                "✕",
                key="vx_ctrl_cancel",
                help="Cancel / clear current recording or audio",
            )
            st.markdown('<div class="vx-ctrl-caption">Cancel</div>', unsafe_allow_html=True)

        with c_mode:
            toggle_icon = "📁" if st.session_state["voice_input_mode"] == "mic" else "🎙️"
            toggle_help = (
                "Switch to audio file upload"
                if st.session_state["voice_input_mode"] == "mic"
                else "Switch to microphone recording"
            )
            mode_clicked = st.button(toggle_icon, key="vx_ctrl_mode", help=toggle_help)
            mode_caption = "Upload" if st.session_state["voice_input_mode"] == "mic" else "Mic"
            st.markdown(f'<div class="vx-ctrl-caption">{mode_caption}</div>', unsafe_allow_html=True)

        with c_mic:
            primary_icon = "⏹" if validated_ok else "🎙️"
            primary_help = (
                "Send captured audio to VOXAI (STT → LLM → TTS)"
                if validated_ok
                else "Start listening mode — use the recorder above to capture your voice"
            )
            primary_clicked = st.button(primary_icon, key="vx_ctrl_primary", help=primary_help)
            primary_caption = "Send" if validated_ok else "Speak"
            st.markdown(f'<div class="vx-ctrl-caption">{primary_caption}</div>', unsafe_allow_html=True)

        with c_replay:
            replay_clicked = st.button(
                "🔊",
                key="vx_ctrl_replay",
                help="Replay generated AI voice response",
                disabled=not has_audio_reply,
            )
            st.markdown('<div class="vx-ctrl-caption">Replay</div>', unsafe_allow_html=True)

        with c_dl:
            if has_audio_reply and last_result and last_result.audio_bytes:
                st.download_button(
                    label="⬇",
                    data=last_result.audio_bytes,
                    file_name=f"voxai_reply_{last_result.request_id}.{last_result.audio_format}",
                    mime=mime_type_for_extension(last_result.audio_format),
                    key=f"vx_ctrl_dl_{last_result.request_id}",
                    help=f"Download generated reply ({last_result.audio_format.upper()})",
                )
            else:
                st.button("⬇", key="vx_ctrl_dl_disabled", disabled=True, help="No generated audio yet")
            st.markdown('<div class="vx-ctrl-caption">Save</div>', unsafe_allow_html=True)

    # --- Handle circular control actions ---
    if cancel_clicked:
        st.session_state["mic_nonce"] += 1
        st.session_state["upload_nonce"] += 1
        st.session_state["pending_autoplay"] = False
        _set_orb("idle", "Your voice assistant is ready.", "Recording cleared")
        st.rerun()

    if mode_clicked:
        st.session_state["voice_input_mode"] = (
            "upload" if st.session_state["voice_input_mode"] == "mic" else "mic"
        )
        _set_orb(
            "idle",
            "Your voice assistant is ready.",
            "Upload an audio file above" if st.session_state["voice_input_mode"] == "upload" else "Tap the microphone above to record",
        )
        st.rerun()

    if replay_clicked and has_audio_reply:
        st.session_state["replay_nonce"] += 1
        st.session_state["pending_autoplay"] = True
        _set_orb("speaking", "Speaking...", "Replaying your last VOXAI response")
        st.rerun()

    if primary_clicked:
        if not validated_ok or audio_bytes is None:
            st.session_state["voice_input_mode"] = "mic"
            _set_orb(
                "listening",
                "I'm listening. What's on your mind?",
                "Click the microphone recorder directly above the buttons to capture speech",
            )
            st.rerun()

        # Execute the REAL end-to-end STT -> LLM -> TTS pipeline while animating orb states!
        def on_progress(stage: str, message: str) -> None:
            if stage == "validate":
                draw_orb("processing", "Checking your audio...", message)
            elif stage == "stt":
                draw_orb("processing", "Understanding your request...", message)
            elif stage == "llm":
                draw_orb("processing", "Thinking of the best response...", message)
            elif stage == "tts":
                draw_orb("processing", "Preparing natural speech...", message)
            elif stage == "done":
                draw_orb("speaking", "Speaking...", "Response ready")

        result = run_voice_pipeline(
            audio_bytes=audio_bytes,
            filename=audio_filename,
            conversation_history=manager.get_llm_context(),
            settings=active_settings,
            save_to_disk=True,
            progress_callback=on_progress,
        )

        manager.record_attempt(result.timing)
        if result.has_response_text and result.transcript:
            manager.add_turn(
                turn_id=result.request_id,
                user_text=result.transcript,
                assistant_text=result.response_text or "",
                timing=result.timing,
                input_source="microphone" if input_source == "microphone" else "upload",
                input_filename=audio_filename,
                audio_bytes=result.audio_bytes,
                audio_format=result.audio_format,
                audio_path=str(result.audio_path) if result.audio_path else None,
                tts_error=result.tts_error,
            )

        st.session_state["last_pipeline_result"] = result
        # Clear pending recording so user can immediately speak their next turn
        st.session_state["mic_nonce"] += 1
        st.session_state["upload_nonce"] += 1

        if result.is_success:
            st.session_state["pending_autoplay"] = auto_play
            _set_orb(
                "speaking",
                "Speaking...",
                f"{active_settings.tts_voice.title()} · {format_ms(result.timing.wall_clock_ms)} total",
            )
        elif result.status == "tts_failed":
            st.session_state["pending_autoplay"] = False
            _set_orb(
                "error",
                "Reply ready, but voice playback failed.",
                "Your real AI text response is preserved below",
            )
        else:
            st.session_state["pending_autoplay"] = False
            _set_orb(
                "error",
                "I couldn't process that request.",
                result.error_message or "Please try again.",
            )
        st.rerun()

    # --- Latest Error Display (if any) ---
    if last_result and last_result.status in {"validation_failed", "stt_failed", "llm_failed"}:
        st.error(last_result.error_message or "Pipeline encountered an error.")

    # --- Audio playback for latest AI reply (subtle, clean) ---
    if last_result and last_result.audio_bytes:
        should_autoplay = bool(st.session_state.pop("pending_autoplay", False))
        _, player_col, _ = st.columns([0.8, 2.4, 0.8])
        with player_col:
            try:
                st.audio(
                    last_result.audio_bytes,
                    format=mime_type_for_extension(last_result.audio_format),
                    autoplay=should_autoplay,
                )
            except Exception as exc:
                st.warning(f"Audio playback could not be rendered: {exc}")

    # Compact one-line latency summary (only if enabled and data exists)
    if show_latency_bar and last_result is not None:
        t = last_result.timing
        st.markdown(
            f"""
            <div class="vx-latency-inline">
                <span>STT <strong>{format_ms(t.stt_ms)}</strong></span>
                <span>·</span>
                <span>LLM <strong>{format_ms(t.llm_ms)}</strong></span>
                <span>·</span>
                <span>TTS <strong>{format_ms(t.tts_ms)}</strong></span>
                <span>·</span>
                <span>Total <strong>{format_ms(t.wall_clock_ms)}</strong></span>
                <span>·</span>
                <span>Voice <strong>{escape_html(active_settings.tts_voice.title())}</strong></span>
            </div>
            """,
            unsafe_allow_html=True,
        )

    # --- Clean, Minimal Conversation Area ---
    turns = manager.turns
    if turns:
        st.markdown("<div style='height:0.65rem'></div>", unsafe_allow_html=True)
        head_l, head_r = st.columns([3.4, 0.9])
        with head_l:
            st.markdown(
                f'<div class="vx-kpi-label" style="margin-top:0.4rem;">Conversation · {len(turns)} turn(s)</div>',
                unsafe_allow_html=True,
            )
        with head_r:
            if st.button("Clear Chat", type="secondary", width="stretch", key="vx_clear_chat_inline"):
                manager.clear_history(clear_timings=False)
                st.session_state.pop("last_pipeline_result", None)
                _set_orb("idle", "Your voice assistant is ready.", "Conversation cleared")
                st.rerun()

        # Display latest 4 turns cleanly without crowding the orb stage
        recent_turns = list(reversed(turns[-4:]))
        for turn in recent_turns:
            source_label = "MIC" if turn.input_source == "microphone" else "UPLOAD"
            st.markdown(
                f"""
                <div class="vx-chat-row">
                    <div class="vx-bubble-wrap user">
                        <div class="vx-msg-card vx-msg-user">
                            <div class="vx-msg-meta">
                                <span class="vx-msg-label" style="color:#67E8F9;">You · {source_label}</span>
                                <span class="vx-msg-time">{escape_html(turn.timestamp)}</span>
                            </div>
                            <div style="color:#F8FAFC;">{escape_html(turn.user_text)}</div>
                        </div>
                    </div>
                    <div class="vx-bubble-wrap ai">
                        <div class="vx-msg-card vx-msg-ai">
                            <div class="vx-msg-meta">
                                <span class="vx-msg-label" style="color:#C4B5FD;">VOXAI · {escape_html(turn.timing.llm_model)}</span>
                                <span class="vx-msg-time">{format_ms(turn.timing.wall_clock_ms)}</span>
                            </div>
                            <div style="color:#F1F5F9;">{escape_html(turn.assistant_text)}</div>
                        </div>
                    </div>
                </div>
                """,
                unsafe_allow_html=True,
            )
            if turn.tts_error:
                st.caption(f"Speech synthesis unavailable: {turn.tts_error}")

        if len(turns) > 4:
            st.caption(
                f"Showing the latest 4 of {len(turns)} turns. Open **Conversation History** to view all turns."
            )
    elif last_result and last_result.transcript and not last_result.response_text:
        st.markdown(
            f"""
            <div class="vx-chat-row" style="margin-top:0.8rem;">
                <div class="vx-bubble-wrap user">
                    <div class="vx-msg-card vx-msg-user">
                        <div class="vx-msg-label" style="color:#67E8F9;">Transcribed Speech</div>
                        <div style="color:#F8FAFC;">{escape_html(last_result.transcript)}</div>
                    </div>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )
