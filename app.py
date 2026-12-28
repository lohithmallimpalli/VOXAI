"""VOXAI — Intelligent Voice Assistant (Streamlit entry point)."""

from __future__ import annotations

import streamlit as st

from components.analytics import render_analytics
from components.dashboard import render_dashboard
from components.history import render_history
from components.settings_view import render_settings
from components.styles import escape_html, get_logo_data_uri, inject_global_css
from components.voice_interface import render_voice_interface
from config import (
    APP_NAME,
    APP_SUBTITLE,
    APP_TAGLINE,
    LOGO_PATH,
    configure_logging,
    ensure_directories,
    load_settings,
)
from src.conversation_manager import ConversationManager

PAGES = (
    "Voice Assistant",
    "Home",
    "Conversation History",
    "Performance Analytics",
    "Settings",
)

NAV_SHORT_LABELS = {
    "Voice Assistant": "Voice",
    "Home": "Home",
    "Conversation History": "History",
    "Performance Analytics": "Analytics",
    "Settings": "Settings",
}

SIDEBAR_LABELS = {
    "Voice Assistant": "🎙️  Voice Assistant",
    "Home": "🏠  Home",
    "Conversation History": "💬  Conversation History",
    "Performance Analytics": "📊  Performance Analytics",
    "Settings": "⚙️  Settings",
}


def _init_session_state() -> None:
    if "conversation_manager" not in st.session_state:
        st.session_state["conversation_manager"] = ConversationManager(max_context_turns=10)
    if "active_page" not in st.session_state:
        # Voice Assistant is the primary default landing screen.
        st.session_state["active_page"] = "Voice Assistant"
    st.session_state.setdefault("voice_orb_state", "idle")


def _status_pill_html(api_ready: bool, orb_state: str) -> str:
    if not api_ready:
        return '<span class="vx-pill vx-pill-warn">● API Key Missing</span>'
    if orb_state == "listening":
        return '<span class="vx-pill vx-pill-info">● Listening</span>'
    if orb_state == "processing":
        return '<span class="vx-pill vx-pill-info">● Processing</span>'
    if orb_state == "speaking":
        return '<span class="vx-pill vx-pill-ok">● Speaking</span>'
    if orb_state == "error":
        return '<span class="vx-pill vx-pill-err">● Attention</span>'
    return '<span class="vx-pill vx-pill-ok">● Online / Ready</span>'


def _render_top_header(api_ready: bool) -> None:
    """Render minimal top header with VOXAI branding, status pill, and pill nav."""
    logo_uri = get_logo_data_uri()
    logo_html = f'<img class="vx-topbar-logo" src="{logo_uri}" alt="VOXAI" />' if logo_uri else ""
    orb_state = str(st.session_state.get("voice_orb_state", "idle"))
    status_pill = _status_pill_html(api_ready, orb_state)

    st.markdown(
        f"""
        <div class="vx-topbar">
            <div class="vx-topbar-left">
                {logo_html}
                <div>
                    <div class="vx-topbar-name">{escape_html(APP_NAME)}</div>
                    <div class="vx-topbar-tag">{escape_html(APP_TAGLINE)}</div>
                </div>
            </div>
            <div style="display:flex;align-items:center;gap:0.55rem;">
                {status_pill}
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    # Compact horizontal navigation pills (responsive, minimal clutter)
    active = st.session_state.get("active_page", "Voice Assistant")
    with st.container(key="vx_top_nav_bar"):
        nav_cols = st.columns(len(PAGES))
        for col, page in zip(nav_cols, PAGES):
            with col:
                btn_type = "primary" if page == active else "secondary"
                if st.button(
                    NAV_SHORT_LABELS[page],
                    key=f"vx_top_nav_{page}",
                    type=btn_type,
                    width="stretch",
                ):
                    if page != active:
                        st.session_state["active_page"] = page
                        st.rerun()


def _render_sidebar(manager: ConversationManager) -> None:
    """Render optional minimal sidebar drawer with full labels and safe status."""
    settings = load_settings(reload_env=False)
    logo_uri = get_logo_data_uri()
    logo_html = f'<img src="{logo_uri}" alt="VOXAI Logo" />' if logo_uri else ""

    with st.sidebar:
        st.markdown(
            f"""
            <div class="vx-brand">
                {logo_html}
                <div>
                    <div class="vx-brand-title">{escape_html(APP_NAME)}</div>
                    <div class="vx-brand-sub">{escape_html(APP_TAGLINE)}</div>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        st.markdown('<div class="vx-kpi-label" style="margin-top:0.2rem;">Navigation</div>', unsafe_allow_html=True)
        current_page = st.session_state.get("active_page", PAGES[0])
        if current_page not in PAGES:
            current_page = PAGES[0]

        selected = st.radio(
            "Navigate",
            options=list(PAGES),
            index=PAGES.index(current_page),
            format_func=lambda p: SIDEBAR_LABELS[p],
            label_visibility="collapsed",
        )
        if selected != current_page:
            st.session_state["active_page"] = selected
            st.rerun()

        st.divider()

        status_badge = (
            '<span class="vx-pill vx-pill-ok">● Key Connected</span>'
            if settings.has_api_key
            else '<span class="vx-pill vx-pill-warn">● Key Missing</span>'
        )
        st.markdown(
            f"""
            <div style="font-size:0.78rem;color:#94A3B8;line-height:1.7;">
                <div style="margin-bottom:0.45rem;">{status_badge}</div>
                <div>STT: <strong style="color:#E2E8F0;">{escape_html(settings.stt_model)}</strong></div>
                <div>LLM: <strong style="color:#E2E8F0;">{escape_html(settings.llm_model)}</strong></div>
                <div>TTS: <strong style="color:#E2E8F0;">{escape_html(settings.active_tts_model)}</strong></div>
                <div>Turns: <strong style="color:#E2E8F0;">{len(manager.turns)}</strong></div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        if st.button("↻ Reload .env Config", type="secondary", width="stretch"):
            load_settings(reload_env=True)
            st.toast("Reloaded environment configuration.", icon="🔄")
            st.rerun()


def main() -> None:
    configure_logging()
    ensure_directories()

    st.set_page_config(
        page_title=f"{APP_NAME} — {APP_SUBTITLE}",
        page_icon=str(LOGO_PATH) if LOGO_PATH.exists() else "🎙️",
        layout="wide",
        initial_sidebar_state="collapsed",
    )

    inject_global_css()
    _init_session_state()

    settings = load_settings(reload_env=False)
    manager: ConversationManager = st.session_state["conversation_manager"]

    _render_sidebar(manager)
    _render_top_header(api_ready=settings.has_api_key)

    active_page = st.session_state.get("active_page", "Voice Assistant")

    if active_page == "Voice Assistant":
        render_voice_interface(manager, settings)
    elif active_page == "Home":
        render_dashboard(manager, settings)
    elif active_page == "Conversation History":
        render_history(manager)
    elif active_page == "Performance Analytics":
        render_analytics(manager)
    elif active_page == "Settings":
        render_settings(settings)


if __name__ == "__main__":
    main()
