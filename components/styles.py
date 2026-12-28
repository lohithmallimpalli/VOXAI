"""Premium midnight-navy VOXAI visual theme, CSS, ambient gradients, and helpers."""

from __future__ import annotations

import base64
import html
from pathlib import Path

import streamlit as st

from config import LOGO_PATH

# Core color palette — Deep midnight navy / obsidian + electric blue, violet, cyan.
BG_DARK = "#030611"
BG_CARD = "rgba(11, 18, 36, 0.70)"
BORDER_SUBTLE = "rgba(148, 163, 184, 0.14)"
TEXT_PRIMARY = "#F8FAFC"
TEXT_MUTED = "#94A3B8"
ACCENT_VIOLET = "#8B5CF6"
ACCENT_BLUE = "#3B82F6"
ACCENT_CYAN = "#22D3EE"
ACCENT_INDIGO = "#6366F1"
ACCENT_EMERALD = "#34D399"
ACCENT_AMBER = "#FBBF24"
ACCENT_ROSE = "#FB7185"


def get_logo_data_uri(path: Path = LOGO_PATH) -> str:
    """Return base64 data URI for the VOXAI PNG logo, or empty string if missing."""
    try:
        encoded = base64.b64encode(path.read_bytes()).decode("ascii")
        return f"data:image/png;base64,{encoded}"
    except OSError:
        return ""


def escape_html(text: str | None) -> str:
    """Escape dynamic text safely before rendering inside styled HTML containers."""
    return html.escape(text or "").replace("\n", "<br>")


def inject_global_css() -> None:
    """Inject VOXAI redesigned futuristic dark voice-chat stylesheet."""
    css = """
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=Space+Grotesk:wght@500;600;700&display=swap');

    :root {
        --vx-bg: #030611;
        --vx-surface: rgba(11, 18, 36, 0.68);
        --vx-surface-elevated: rgba(15, 24, 46, 0.84);
        --vx-border: rgba(148, 163, 184, 0.14);
        --vx-border-glow: rgba(56, 189, 248, 0.36);
        --vx-text: #F8FAFC;
        --vx-muted: #94A3B8;
        --vx-cyan: #22D3EE;
        --vx-blue: #3B82F6;
        --vx-violet: #8B5CF6;
        --vx-gradient: linear-gradient(135deg, #22D3EE 0%, #3B82F6 46%, #8B5CF6 100%);
    }

    html, body, [class*="css"] {
        font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif;
    }

    /* Animated subtle midnight-navy aurora background */
    .stApp {
        background:
            radial-gradient(circle at 18% 12%, rgba(139, 92, 246, 0.17), transparent 38%),
            radial-gradient(circle at 82% 16%, rgba(34, 211, 238, 0.13), transparent 36%),
            radial-gradient(circle at 50% 78%, rgba(59, 130, 246, 0.13), transparent 46%),
            linear-gradient(180deg, #030611 0%, #050919 52%, #030611 100%);
        background-size: 140% 140%;
        animation: vxAmbientShift 22s ease-in-out infinite;
        color: var(--vx-text);
    }

    @keyframes vxAmbientShift {
        0%, 100% { background-position: 0% 0%; }
        50% { background-position: 100% 35%; }
    }

    /* Clean minimal Streamlit chrome */
    #MainMenu { visibility: hidden; }
    footer { visibility: hidden; }
    header[data-testid="stHeader"] {
        background: rgba(3, 6, 17, 0.45);
        backdrop-filter: blur(14px);
    }

    .block-container {
        padding-top: 1.05rem !important;
        padding-bottom: 2.6rem !important;
        max-width: 1120px;
    }

    /* Minimal Sidebar */
    section[data-testid="stSidebar"] {
        background: linear-gradient(180deg, rgba(4, 7, 18, 0.98) 0%, rgba(7, 12, 28, 0.98) 100%);
        border-right: 1px solid var(--vx-border);
    }
    section[data-testid="stSidebar"] .stRadio > div {
        gap: 0.3rem;
    }
    section[data-testid="stSidebar"] .stRadio label {
        padding: 0.58rem 0.85rem;
        border-radius: 12px;
        border: 1px solid transparent;
        transition: all 0.2s ease;
    }
    section[data-testid="stSidebar"] .stRadio label:hover {
        background: rgba(56, 189, 248, 0.09);
        border-color: rgba(56, 189, 248, 0.24);
    }

    /* Top app header bar */
    .vx-topbar {
        display: flex;
        align-items: center;
        justify-content: space-between;
        gap: 1rem;
        padding: 0.65rem 1.05rem;
        border-radius: 18px;
        background: rgba(11, 18, 36, 0.55);
        border: 1px solid var(--vx-border);
        backdrop-filter: blur(16px);
        margin-bottom: 0.85rem;
    }
    .vx-topbar-left {
        display: flex;
        align-items: center;
        gap: 0.72rem;
    }
    .vx-topbar-logo {
        width: 34px;
        height: 34px;
        border-radius: 10px;
        box-shadow: 0 0 18px rgba(56, 189, 248, 0.35);
    }
    .vx-topbar-name {
        font-family: 'Space Grotesk', sans-serif;
        font-size: 1.18rem;
        font-weight: 700;
        letter-spacing: 0.08em;
        background: var(--vx-gradient);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        line-height: 1.05;
    }
    .vx-topbar-tag {
        font-size: 0.68rem;
        color: var(--vx-muted);
        letter-spacing: 0.02em;
    }

    /* Brand lockup in sidebar */
    .vx-brand {
        display: flex;
        align-items: center;
        gap: 0.72rem;
        padding: 0.25rem 0.2rem 0.9rem 0.2rem;
    }
    .vx-brand img {
        width: 38px;
        height: 38px;
        border-radius: 11px;
        box-shadow: 0 0 22px rgba(56, 189, 248, 0.32);
    }
    .vx-brand-title {
        font-family: 'Space Grotesk', sans-serif;
        font-weight: 700;
        font-size: 1.2rem;
        letter-spacing: 0.07em;
        background: var(--vx-gradient);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        line-height: 1.1;
    }
    .vx-brand-sub {
        font-size: 0.7rem;
        color: var(--vx-muted);
        margin-top: 2px;
    }

    /* Minimal horizontal nav pills via Streamlit container key */
    .st-key-vx_top_nav_bar div.stButton > button {
        border-radius: 999px !important;
        font-size: 0.8rem !important;
        padding: 0.42rem 0.72rem !important;
        white-space: nowrap !important;
    }

    /* Circular voice control buttons via real Streamlit .st-key-* wrappers */
    .st-key-vx_controls_row [data-testid="stHorizontalBlock"] {
        align-items: start !important;
        justify-content: center !important;
    }
    .st-key-vx_ctrl_cancel button,
    .st-key-vx_ctrl_mode button,
    .st-key-vx_ctrl_replay button,
    .st-key-vx_ctrl_dl_disabled button,
    [class*="st-key-vx_ctrl_dl_"] button {
        width: 58px !important;
        height: 58px !important;
        min-height: 58px !important;
        border-radius: 50% !important;
        padding: 0 !important;
        display: flex !important;
        align-items: center !important;
        justify-content: center !important;
        font-size: 1.32rem !important;
        margin: 6px auto 0 auto !important;
        background: rgba(15, 24, 46, 0.86) !important;
        border: 1px solid rgba(148, 163, 184, 0.25) !important;
        color: #E2E8F0 !important;
        transition: transform 0.18s ease, box-shadow 0.2s ease, border-color 0.2s ease !important;
        backdrop-filter: blur(12px);
    }
    .st-key-vx_ctrl_cancel button:hover,
    .st-key-vx_ctrl_mode button:hover,
    .st-key-vx_ctrl_replay button:hover,
    [class*="st-key-vx_ctrl_dl_"] button:hover {
        transform: translateY(-2px) scale(1.05);
        border-color: rgba(34, 211, 238, 0.60) !important;
        box-shadow: 0 0 22px rgba(34, 211, 238, 0.30) !important;
        color: #FFFFFF !important;
    }
    .st-key-vx_ctrl_cancel button:hover {
        border-color: rgba(251, 113, 133, 0.62) !important;
        box-shadow: 0 0 22px rgba(251, 113, 133, 0.28) !important;
    }

    /* Primary glowing microphone / send button */
    .st-key-vx_ctrl_primary button {
        width: 72px !important;
        height: 72px !important;
        min-height: 72px !important;
        border-radius: 50% !important;
        padding: 0 !important;
        display: flex !important;
        align-items: center !important;
        justify-content: center !important;
        font-size: 1.62rem !important;
        margin: 0 auto !important;
        background: linear-gradient(135deg, #22D3EE 0%, #3B82F6 48%, #8B5CF6 100%) !important;
        border: 1px solid rgba(255, 255, 255, 0.28) !important;
        color: #FFFFFF !important;
        box-shadow:
            0 0 28px rgba(34, 211, 238, 0.44),
            0 0 56px rgba(139, 92, 246, 0.30) !important;
        animation: vxMicGlow 2.8s ease-in-out infinite;
        transition: transform 0.18s ease, box-shadow 0.2s ease !important;
    }
    .st-key-vx_ctrl_primary button:hover {
        transform: scale(1.07);
        box-shadow:
            0 0 38px rgba(34, 211, 238, 0.66),
            0 0 70px rgba(139, 92, 246, 0.46) !important;
    }
    .st-key-vx_ctrl_cancel [data-testid="stBaseButton-secondary"],
    .st-key-vx_ctrl_mode [data-testid="stBaseButton-secondary"],
    .st-key-vx_ctrl_replay [data-testid="stBaseButton-secondary"],
    .st-key-vx_ctrl_dl_disabled [data-testid="stBaseButton-secondary"],
    .st-key-vx_ctrl_primary [data-testid="stBaseButton-secondary"],
    [class*="st-key-vx_ctrl_dl_"] [data-testid="stBaseButton-secondary"] {
        margin-left: auto !important;
        margin-right: auto !important;
    }
    .st-key-vx_ctrl_cancel,
    .st-key-vx_ctrl_mode,
    .st-key-vx_ctrl_replay,
    .st-key-vx_ctrl_dl_disabled,
    .st-key-vx_ctrl_primary,
    [class*="st-key-vx_ctrl_dl_"] {
        display: flex !important;
        justify-content: center !important;
    }
    @keyframes vxMicGlow {
        0%, 100% { box-shadow: 0 0 24px rgba(34, 211, 238, 0.36), 0 0 46px rgba(139, 92, 246, 0.24); }
        50% { box-shadow: 0 0 36px rgba(34, 211, 238, 0.58), 0 0 64px rgba(139, 92, 246, 0.40); }
    }

    .vx-ctrl-caption {
        text-align: center;
        font-size: 0.7rem;
        color: #94A3B8;
        margin-top: 0.38rem;
        letter-spacing: 0.04em;
        text-transform: uppercase;
    }

    /* Glass cards & KPI tiles */
    .vx-card {
        background: var(--vx-surface);
        border: 1px solid var(--vx-border);
        border-radius: 20px;
        padding: 1.2rem 1.35rem;
        backdrop-filter: blur(14px);
        transition: border-color 0.2s ease, transform 0.2s ease;
        margin-bottom: 0.95rem;
    }
    .vx-card:hover {
        border-color: rgba(56, 189, 248, 0.30);
    }
    .vx-kpi-label {
        font-size: 0.72rem;
        font-weight: 600;
        text-transform: uppercase;
        letter-spacing: 0.08em;
        color: var(--vx-muted);
        margin-bottom: 0.35rem;
    }
    .vx-kpi-value {
        font-family: 'Space Grotesk', sans-serif;
        font-size: 1.78rem;
        font-weight: 700;
        color: #F8FAFC;
        line-height: 1.1;
    }
    .vx-kpi-sub {
        font-size: 0.76rem;
        color: #94A3B8;
        margin-top: 0.32rem;
    }

    /* Hero banner (Home page) */
    .vx-hero {
        position: relative;
        overflow: hidden;
        padding: 2rem 2.2rem;
        border-radius: 24px;
        background:
            radial-gradient(circle at 82% 24%, rgba(34, 211, 238, 0.18), transparent 46%),
            radial-gradient(circle at 16% 18%, rgba(139, 92, 246, 0.22), transparent 50%),
            rgba(11, 18, 36, 0.78);
        border: 1px solid rgba(56, 189, 248, 0.24);
        box-shadow: 0 24px 60px rgba(0, 0, 0, 0.42);
        margin-bottom: 1.25rem;
    }
    .vx-eyebrow {
        display: inline-flex;
        align-items: center;
        gap: 0.45rem;
        padding: 0.28rem 0.75rem;
        border-radius: 999px;
        background: rgba(34, 211, 238, 0.10);
        border: 1px solid rgba(34, 211, 238, 0.30);
        color: #A5F3FC;
        font-size: 0.72rem;
        font-weight: 600;
        letter-spacing: 0.06em;
        text-transform: uppercase;
        margin-bottom: 0.85rem;
    }
    .vx-hero-title {
        font-family: 'Space Grotesk', sans-serif;
        font-size: 2.3rem;
        font-weight: 700;
        line-height: 1.1;
        margin: 0;
        color: #F8FAFC;
    }
    .vx-grad-text {
        background: linear-gradient(90deg, #22D3EE 0%, #60A5FA 48%, #A78BFA 100%);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
    }
    .vx-hero-desc {
        color: #CBD5E1;
        font-size: 0.96rem;
        line-height: 1.6;
        max-width: 650px;
        margin-top: 0.65rem;
    }

    /* Animated CSS equalizer bars */
    .vx-wave {
        display: flex;
        align-items: center;
        justify-content: center;
        gap: 6px;
        height: 54px;
        margin: 0.35rem 0;
    }
    .vx-wave span {
        display: inline-block;
        width: 5px;
        border-radius: 999px;
        background: linear-gradient(180deg, #22D3EE 0%, #8B5CF6 100%);
        box-shadow: 0 0 12px rgba(34, 211, 238, 0.42);
        animation: vxPulse 1.35s ease-in-out infinite;
    }
    .vx-wave span:nth-child(1) { height: 18px; animation-delay: 0.0s; }
    .vx-wave span:nth-child(2) { height: 34px; animation-delay: 0.12s; }
    .vx-wave span:nth-child(3) { height: 48px; animation-delay: 0.24s; }
    .vx-wave span:nth-child(4) { height: 26px; animation-delay: 0.36s; }
    .vx-wave span:nth-child(5) { height: 52px; animation-delay: 0.48s; }
    .vx-wave span:nth-child(6) { height: 34px; animation-delay: 0.60s; }
    .vx-wave span:nth-child(7) { height: 18px; animation-delay: 0.72s; }
    .vx-wave span:nth-child(8) { height: 42px; animation-delay: 0.84s; }
    .vx-wave span:nth-child(9) { height: 28px; animation-delay: 0.96s; }
    .vx-wave span:nth-child(10) { height: 16px; animation-delay: 1.08s; }
    @keyframes vxPulse {
        0%, 100% { transform: scaleY(0.48); opacity: 0.62; }
        50% { transform: scaleY(1.0); opacity: 1; }
    }

    /* Section headers */
    .vx-page-header {
        margin-bottom: 1.1rem;
    }
    .vx-page-title {
        font-family: 'Space Grotesk', sans-serif;
        font-size: 1.75rem;
        font-weight: 700;
        color: #F8FAFC;
        margin: 0;
    }
    .vx-page-sub {
        color: #94A3B8;
        font-size: 0.9rem;
        margin-top: 0.25rem;
    }

    /* Pipeline badges */
    .vx-pipeline {
        display: flex;
        flex-wrap: wrap;
        align-items: center;
        gap: 0.5rem;
        margin-top: 0.65rem;
    }
    .vx-step {
        display: inline-flex;
        align-items: center;
        gap: 0.38rem;
        padding: 0.4rem 0.78rem;
        border-radius: 12px;
        background: rgba(15, 24, 46, 0.85);
        border: 1px solid rgba(148, 163, 184, 0.18);
        font-size: 0.78rem;
        color: #E2E8F0;
        font-weight: 500;
    }
    .vx-arrow {
        color: #22D3EE;
        font-weight: 700;
    }

    /* Status pills */
    .vx-pill {
        display: inline-flex;
        align-items: center;
        gap: 0.38rem;
        padding: 0.24rem 0.68rem;
        border-radius: 999px;
        font-size: 0.72rem;
        font-weight: 600;
        white-space: nowrap;
    }
    .vx-pill-ok {
        background: rgba(52, 211, 153, 0.12);
        border: 1px solid rgba(52, 211, 153, 0.36);
        color: #6EE7B7;
    }
    .vx-pill-warn {
        background: rgba(251, 191, 36, 0.12);
        border: 1px solid rgba(251, 191, 36, 0.36);
        color: #FDE68A;
    }
    .vx-pill-err {
        background: rgba(251, 113, 133, 0.13);
        border: 1px solid rgba(251, 113, 133, 0.38);
        color: #FECDD3;
    }
    .vx-pill-info {
        background: rgba(34, 211, 238, 0.11);
        border: 1px solid rgba(34, 211, 238, 0.32);
        color: #A5F3FC;
    }

    /* Modern voice chat conversation bubbles */
    .vx-chat-row {
        display: flex;
        flex-direction: column;
        gap: 0.65rem;
        margin-top: 0.4rem;
    }
    .vx-bubble-wrap {
        display: flex;
        width: 100%;
    }
    .vx-bubble-wrap.user { justify-content: flex-end; }
    .vx-bubble-wrap.ai { justify-content: flex-start; }

    .vx-msg-card {
        border-radius: 18px;
        padding: 0.95rem 1.18rem;
        line-height: 1.58;
        font-size: 0.94rem;
        transition: border-color 0.2s ease;
        max-width: 100%;
    }
    .vx-msg-user {
        background: linear-gradient(135deg, rgba(34, 211, 238, 0.14) 0%, rgba(59, 130, 246, 0.12) 100%);
        border: 1px solid rgba(34, 211, 238, 0.30);
        border-bottom-right-radius: 6px;
        min-width: 48%;
        max-width: 84%;
    }
    .vx-msg-ai {
        background: linear-gradient(135deg, rgba(139, 92, 246, 0.15) 0%, rgba(15, 24, 46, 0.85) 100%);
        border: 1px solid rgba(139, 92, 246, 0.34);
        border-bottom-left-radius: 6px;
        min-width: 52%;
        max-width: 88%;
    }
    .vx-msg-meta {
        display: flex;
        justify-content: space-between;
        align-items: center;
        gap: 0.8rem;
        margin-bottom: 0.36rem;
    }
    .vx-msg-label {
        font-size: 0.69rem;
        font-weight: 700;
        text-transform: uppercase;
        letter-spacing: 0.08em;
    }
    .vx-msg-time {
        font-size: 0.69rem;
        color: #94A3B8;
    }

    /* Compact single-line latency bar under latest reply */
    .vx-latency-inline {
        display: flex;
        flex-wrap: wrap;
        gap: 0.5rem;
        align-items: center;
        justify-content: center;
        margin: 0.65rem 0 0.25rem 0;
        font-size: 0.74rem;
        color: #94A3B8;
    }
    .vx-latency-inline span strong {
        color: #E2E8F0;
    }

    /* Timing chips for analytics */
    .vx-metrics-strip {
        display: grid;
        grid-template-columns: repeat(auto-fit, minmax(110px, 1fr));
        gap: 0.55rem;
        margin-top: 0.55rem;
        margin-bottom: 0.8rem;
    }
    .vx-metric-chip {
        background: rgba(11, 18, 36, 0.82);
        border: 1px solid rgba(148, 163, 184, 0.14);
        border-radius: 13px;
        padding: 0.62rem 0.7rem;
        text-align: center;
    }
    .vx-metric-chip-label {
        font-size: 0.67rem;
        color: #94A3B8;
        text-transform: uppercase;
        letter-spacing: 0.06em;
    }
    .vx-metric-chip-val {
        font-family: 'Space Grotesk', sans-serif;
        font-size: 1.02rem;
        font-weight: 700;
        color: #F8FAFC;
        margin-top: 0.12rem;
    }

    /* Standard buttons */
    div.stButton > button[kind="primary"] {
        background: linear-gradient(135deg, #06B6D4 0%, #3B82F6 48%, #8B5CF6 100%) !important;
        border: none !important;
        color: #FFFFFF !important;
        font-weight: 600 !important;
        border-radius: 12px !important;
        padding: 0.58rem 1.15rem !important;
        box-shadow: 0 10px 26px rgba(59, 130, 246, 0.30) !important;
        transition: transform 0.15s ease, box-shadow 0.15s ease !important;
    }
    div.stButton > button[kind="primary"]:hover {
        transform: translateY(-1px);
        box-shadow: 0 14px 32px rgba(34, 211, 238, 0.36) !important;
    }
    div.stButton > button[kind="secondary"],
    div.stDownloadButton > button {
        background: rgba(15, 24, 46, 0.74) !important;
        border: 1px solid rgba(148, 163, 184, 0.22) !important;
        color: #E2E8F0 !important;
        border-radius: 12px !important;
        font-weight: 500 !important;
        transition: border-color 0.2s ease, color 0.2s ease !important;
    }
    div.stButton > button[kind="secondary"]:hover,
    div.stDownloadButton > button:hover {
        border-color: rgba(34, 211, 238, 0.50) !important;
        color: #FFFFFF !important;
    }

    /* File uploader & mic recorder subtle integration */
    [data-testid="stFileUploader"] section {
        background: rgba(11, 18, 36, 0.65);
        border: 1px dashed rgba(56, 189, 248, 0.36);
        border-radius: 16px;
    }
    [data-testid="stAudioInput"] {
        background: rgba(11, 18, 36, 0.65);
        border: 1px solid rgba(56, 189, 248, 0.22);
        border-radius: 16px;
        padding: 0.45rem 0.7rem;
    }

    /* Responsive adjustments */
    @media (max-width: 768px) {
        .block-container { padding-top: 0.75rem !important; padding-left: 0.8rem !important; padding-right: 0.8rem !important; }
        .vx-hero { padding: 1.35rem 1.2rem; }
        .vx-hero-title { font-size: 1.75rem; }
        .vx-msg-user, .vx-msg-ai { max-width: 96%; min-width: 65%; }
        .vx-topbar { padding: 0.55rem 0.75rem; }
        .st-key-vx_ctrl_cancel button,
        .st-key-vx_ctrl_mode button,
        .st-key-vx_ctrl_replay button,
        .st-key-vx_ctrl_dl_disabled button,
        [class*="st-key-vx_ctrl_dl_"] button { width: 50px !important; height: 50px !important; min-height: 50px !important; }
        .st-key-vx_ctrl_primary button { width: 64px !important; height: 64px !important; min-height: 64px !important; }
    }
    </style>
    """
    st.markdown(css, unsafe_allow_html=True)


def render_page_header(title: str, subtitle: str) -> None:
    """Render a consistent styled page heading."""
    st.markdown(
        f"""
        <div class="vx-page-header">
            <h1 class="vx-page-title">{escape_html(title)}</h1>
            <div class="vx-page-sub">{escape_html(subtitle)}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_kpi_card(label: str, value: str, subtext: str = "") -> None:
    """Render a glassmorphic KPI card."""
    sub_html = f'<div class="vx-kpi-sub">{escape_html(subtext)}</div>' if subtext else ""
    st.markdown(
        f"""
        <div class="vx-card">
            <div class="vx-kpi-label">{escape_html(label)}</div>
            <div class="vx-kpi-value">{escape_html(value)}</div>
            {sub_html}
        </div>
        """,
        unsafe_allow_html=True,
    )


def animated_waveform_html() -> str:
    """Return HTML markup for an animated cyan-to-violet audio equalizer."""
    bars = "".join("<span></span>" for _ in range(10))
    return f'<div class="vx-wave" aria-hidden="true">{bars}</div>'


def plotly_dark_layout(fig: object, height: int = 340) -> object:
    """Apply VOXAI cohesive midnight-navy styling to a Plotly figure."""
    fig.update_layout(
        height=height,
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(11, 18, 36, 0.45)",
        font=dict(family="Inter, sans-serif", color="#CBD5E1", size=12),
        margin=dict(l=32, r=24, t=42, b=36),
        legend=dict(
            orientation="h",
            yanchor="bottom",
            y=1.02,
            xanchor="right",
            x=1.0,
            bgcolor="rgba(0,0,0,0)",
            font=dict(color="#E2E8F0"),
        ),
        xaxis=dict(gridcolor="rgba(148,163,184,0.10)", zeroline=False),
        yaxis=dict(gridcolor="rgba(148,163,184,0.10)", zeroline=False),
    )
    return fig
