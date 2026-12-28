"""Interactive animated glowing AI orb rendered via Streamlit HTML/Canvas component."""

from __future__ import annotations

import html
import json
from typing import Literal

import streamlit as st

OrbState = Literal["idle", "listening", "processing", "speaking", "error"]

STATE_LABELS: dict[OrbState, str] = {
    "idle": "READY",
    "listening": "LISTENING",
    "processing": "THINKING",
    "speaking": "SPEAKING",
    "error": "ATTENTION",
}

DEFAULT_STATUS_TEXT: dict[OrbState, str] = {
    "idle": "Your voice assistant is ready.",
    "listening": "I'm listening. What's on your mind?",
    "processing": "Thinking of the best response...",
    "speaking": "Speaking...",
    "error": "Something needs your attention.",
}


def render_ai_orb(
    state: OrbState = "idle",
    status_text: str | None = None,
    sub_text: str | None = None,
    height: int = 340,
) -> None:
    """Render the central futuristic glowing blue-violet-cyan AI orb.

    Visually reacts to real application states:
      - ``idle``: slow, serene glowing breathing aura.
      - ``listening``: faster pulsing with electric cyan-blue sonar rings.
      - ``processing``: rotating aurora ribbons and flowing light arcs.
      - ``speaking``: energetic wave-reactive pulsing and glowing harmonics.
      - ``error``: calm rose/amber pulse without breaking the layout.
    """
    safe_state: OrbState = state if state in STATE_LABELS else "idle"
    label = STATE_LABELS[safe_state]
    message = status_text if status_text is not None else DEFAULT_STATUS_TEXT[safe_state]
    sub = sub_text or ""

    state_json = json.dumps(safe_state)
    escaped_label = html.escape(label)
    escaped_message = html.escape(message)
    escaped_sub = html.escape(sub)

    orb_html = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width, initial-scale=1.0" />
<style>
  @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600&family=Space+Grotesk:wght@500;600;700&display=swap');

  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  html, body {{
    width: 100%;
    height: 100%;
    background: transparent;
    overflow: hidden;
    font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif;
    display: flex;
    flex-direction: column;
    align-items: center;
    justify-content: center;
  }}

  .stage {{
    position: relative;
    width: 100%;
    display: flex;
    flex-direction: column;
    align-items: center;
    justify-content: center;
    padding-top: 6px;
  }}

  .orb-wrap {{
    position: relative;
    width: 248px;
    height: 248px;
    display: flex;
    align-items: center;
    justify-content: center;
  }}

  canvas#orbCanvas {{
    width: 248px;
    height: 248px;
    display: block;
    position: relative;
    z-index: 2;
  }}

  /* Soft atmospheric glow behind the canvas orb */
  .aura {{
    position: absolute;
    width: 210px;
    height: 210px;
    border-radius: 50%;
    z-index: 1;
    filter: blur(42px);
    opacity: 0.62;
    pointer-events: none;
    transition: background 0.6s ease, opacity 0.6s ease, transform 0.6s ease;
    background: radial-gradient(circle at 35% 35%, #22D3EE 0%, #6366F1 48%, #7C3AED 82%, transparent 100%);
    animation: auraBreathe 5.2s ease-in-out infinite;
  }}
  .state-listening .aura {{
    background: radial-gradient(circle at 50% 45%, #38BDF8 0%, #06B6D4 45%, #4F46E5 85%, transparent 100%);
    opacity: 0.85;
    animation: auraBreathe 2.1s ease-in-out infinite;
  }}
  .state-processing .aura {{
    background: radial-gradient(circle at 40% 30%, #A78BFA 0%, #3B82F6 50%, #22D3EE 85%, transparent 100%);
    opacity: 0.82;
    animation: auraSpin 3.6s linear infinite;
  }}
  .state-speaking .aura {{
    background: radial-gradient(circle at 50% 50%, #22D3EE 0%, #818CF8 42%, #A855F7 80%, transparent 100%);
    opacity: 0.92;
    animation: auraSpeak 1.15s ease-in-out infinite;
  }}
  .state-error .aura {{
    background: radial-gradient(circle at 50% 50%, #FB7185 0%, #F59E0B 60%, transparent 100%);
    opacity: 0.68;
    animation: auraBreathe 3.2s ease-in-out infinite;
  }}

  /* Delicate outer orbital ring */
  .ring {{
    position: absolute;
    width: 234px;
    height: 234px;
    border-radius: 50%;
    border: 1px solid rgba(56, 189, 248, 0.18);
    z-index: 1;
    pointer-events: none;
    transition: border-color 0.4s ease;
  }}
  .state-listening .ring {{
    border-color: rgba(34, 211, 238, 0.48);
    animation: ringPulse 1.8s ease-out infinite;
  }}
  .state-processing .ring {{
    border-color: transparent;
    border-top-color: rgba(34, 211, 238, 0.8);
    border-right-color: rgba(139, 92, 246, 0.55);
    animation: ringSpin 1.6s linear infinite;
  }}
  .state-speaking .ring {{
    border-color: rgba(167, 139, 250, 0.5);
    animation: ringPulse 1.2s ease-out infinite;
  }}
  .state-error .ring {{
    border-color: rgba(251, 113, 133, 0.45);
  }}

  @keyframes auraBreathe {{
    0%, 100% {{ transform: scale(0.92); }}
    50% {{ transform: scale(1.08); }}
  }}
  @keyframes auraSpeak {{
    0%, 100% {{ transform: scale(0.96); }}
    50% {{ transform: scale(1.15); }}
  }}
  @keyframes auraSpin {{
    0% {{ transform: rotate(0deg) scale(1.0); }}
    50% {{ transform: rotate(180deg) scale(1.08); }}
    100% {{ transform: rotate(360deg) scale(1.0); }}
  }}
  @keyframes ringSpin {{
    0% {{ transform: rotate(0deg); }}
    100% {{ transform: rotate(360deg); }}
  }}
  @keyframes ringPulse {{
    0% {{ transform: scale(0.88); opacity: 0.78; }}
    100% {{ transform: scale(1.18); opacity: 0.0; }}
  }}

  .badge {{
    margin-top: 8px;
    display: inline-flex;
    align-items: center;
    gap: 7px;
    padding: 4px 12px;
    border-radius: 999px;
    font-family: 'Space Grotesk', sans-serif;
    font-size: 10.5px;
    font-weight: 600;
    letter-spacing: 0.14em;
    color: #BAE6FD;
    background: rgba(14, 165, 233, 0.11);
    border: 1px solid rgba(56, 189, 248, 0.28);
    backdrop-filter: blur(8px);
  }}
  .dot {{
    width: 6px;
    height: 6px;
    border-radius: 50%;
    background: #38BDF8;
    box-shadow: 0 0 10px #38BDF8;
  }}
  .state-processing .badge {{
    color: #DDD6FE;
    background: rgba(139, 92, 246, 0.14);
    border-color: rgba(167, 139, 250, 0.38);
  }}
  .state-processing .dot {{ background: #A78BFA; box-shadow: 0 0 10px #A78BFA; }}
  .state-speaking .badge {{
    color: #A5F3FC;
    background: rgba(34, 211, 238, 0.14);
    border-color: rgba(34, 211, 238, 0.44);
  }}
  .state-speaking .dot {{ background: #22D3EE; box-shadow: 0 0 12px #22D3EE; }}
  .state-error .badge {{
    color: #FECDD3;
    background: rgba(251, 113, 133, 0.14);
    border-color: rgba(251, 113, 133, 0.4);
  }}
  .state-error .dot {{ background: #FB7185; box-shadow: 0 0 10px #FB7185; }}

  .status-text {{
    margin-top: 12px;
    font-family: 'Space Grotesk', sans-serif;
    font-size: 20px;
    font-weight: 500;
    color: #F1F5F9;
    text-align: center;
    letter-spacing: -0.01em;
    max-width: 92%;
    line-height: 1.3;
    text-shadow: 0 2px 16px rgba(56, 189, 248, 0.22);
  }}
  .sub-text {{
    margin-top: 5px;
    font-size: 12.5px;
    color: #94A3B8;
    text-align: center;
    max-width: 88%;
    min-height: 16px;
  }}

  @media (max-width: 480px) {{
    .orb-wrap, canvas#orbCanvas {{ width: 204px; height: 204px; }}
    .aura {{ width: 175px; height: 175px; }}
    .ring {{ width: 196px; height: 196px; }}
    .status-text {{ font-size: 17px; }}
  }}
</style>
</head>
<body>
  <div class="stage state-{safe_state}">
    <div class="orb-wrap">
      <div class="aura"></div>
      <div class="ring"></div>
      <canvas id="orbCanvas" width="496" height="496"></canvas>
    </div>
    <div class="badge"><span class="dot"></span>{escaped_label}</div>
    <div class="status-text">{escaped_message}</div>
    <div class="sub-text">{escaped_sub}</div>
  </div>

<script>
(() => {{
  const state = {state_json};
  const canvas = document.getElementById('orbCanvas');
  const ctx = canvas.getContext('2d');
  const W = canvas.width;
  const H = canvas.height;
  const CX = W / 2;
  const CY = H / 2;

  const palettes = {{
    idle:       [[34, 211, 238], [59, 130, 246], [139, 92, 246], [168, 85, 247]],
    listening:  [[56, 189, 248], [6, 182, 212],  [34, 211, 238], [99, 102, 241]],
    processing: [[167, 139, 250],[99, 102, 241], [56, 189, 248], [192, 132, 252]],
    speaking:   [[34, 211, 238], [96, 165, 250], [139, 92, 246], [56, 189, 248]],
    error:      [[251, 113, 133],[244, 63, 94],  [251, 191, 36], [190, 24, 93]],
  }};
  const colors = palettes[state] || palettes.idle;

  // Deterministic micro-particles orbiting inside the glass sphere
  const particles = Array.from({{ length: 28 }}, (_, i) => ({{
    angle: (i / 28) * Math.PI * 2,
    radius: 0.25 + ((i * 37) % 62) / 100,
    speed: 0.28 + ((i * 19) % 40) / 100,
    size: 1.8 + (i % 3) * 1.1,
    phase: i * 0.9,
  }}));

  function rgba(c, a) {{
    return `rgba(${{c[0]}}, ${{c[1]}}, ${{c[2]}}, ${{a}})`;
  }}

  function drawFrame(now) {{
    const t = now * 0.001;
    ctx.clearRect(0, 0, W, H);

    // State-driven dynamics
    const speed =
      state === 'speaking' ? 2.4 :
      state === 'listening' ? 1.8 :
      state === 'processing' ? 2.9 :
      state === 'error' ? 0.9 : 0.72;

    const pulseAmp =
      state === 'speaking' ? 0.075 :
      state === 'listening' ? 0.048 :
      state === 'processing' ? 0.032 : 0.022;

    const speakWave = state === 'speaking'
      ? Math.sin(t * 7.8) * 0.5 + Math.sin(t * 13.1) * 0.3 + Math.sin(t * 4.2) * 0.2
      : Math.sin(t * speed * 1.6);

    const baseR = 152 * (1 + pulseAmp * speakWave);

    // Outer soft bloom
    const outerGlow = ctx.createRadialGradient(CX, CY, baseR * 0.4, CX, CY, baseR * 1.48);
    outerGlow.addColorStop(0, rgba(colors[0], state === 'speaking' ? 0.36 : 0.22));
    outerGlow.addColorStop(0.55, rgba(colors[2], 0.14));
    outerGlow.addColorStop(1, 'rgba(0, 0, 0, 0)');
    ctx.fillStyle = outerGlow;
    ctx.beginPath();
    ctx.arc(CX, CY, baseR * 1.48, 0, Math.PI * 2);
    ctx.fill();

    // Clip to slightly organic sphere silhouette
    ctx.save();
    ctx.beginPath();
    const steps = 96;
    for (let i = 0; i <= steps; i++) {{
      const a = (i / steps) * Math.PI * 2;
      const wobbleAmp =
        state === 'speaking' ? 11.5 :
        state === 'listening' ? 6.5 :
        state === 'processing' ? 5.2 : 2.6;
      const w =
        Math.sin(a * 3 + t * speed * 1.7) * wobbleAmp * 0.55 +
        Math.cos(a * 5 - t * speed * 1.3) * wobbleAmp * 0.32 +
        Math.sin(a * 2 + t * speed * 2.1) * wobbleAmp * 0.28;
      const r = baseR + w;
      const x = CX + Math.cos(a) * r;
      const y = CY + Math.sin(a) * r;
      if (i === 0) ctx.moveTo(x, y);
      else ctx.lineTo(x, y);
    }}
    ctx.closePath();
    ctx.clip();

    // Deep core gradient fill
    const coreGrad = ctx.createRadialGradient(CX - baseR * 0.22, CY - baseR * 0.28, baseR * 0.08, CX, CY, baseR * 1.15);
    coreGrad.addColorStop(0, 'rgba(15, 23, 42, 0.92)');
    coreGrad.addColorStop(0.45, rgba(colors[1], 0.55));
    coreGrad.addColorStop(0.85, rgba(colors[2], 0.85));
    coreGrad.addColorStop(1, 'rgba(6, 9, 24, 0.98)');
    ctx.fillStyle = coreGrad;
    ctx.fillRect(0, 0, W, H);

    // Flowing aurora plasma blobs inside the orb
    ctx.globalCompositeOperation = 'screen';
    for (let i = 0; i < 4; i++) {{
      const orbitAngle = t * speed * (0.55 + i * 0.16) + i * (Math.PI / 2);
      const orbitR = baseR * (state === 'processing' ? 0.56 : 0.44);
      const bx = CX + Math.cos(orbitAngle) * orbitR;
      const by = CY + Math.sin(orbitAngle * (i % 2 === 0 ? 1 : -1)) * orbitR * 0.86;
      const br = baseR * (0.72 + 0.12 * Math.sin(t * speed + i));
      const g = ctx.createRadialGradient(bx, by, 4, bx, by, br);
      g.addColorStop(0, rgba(colors[i], state === 'speaking' ? 0.78 : 0.62));
      g.addColorStop(0.55, rgba(colors[(i + 1) % 4], 0.26));
      g.addColorStop(1, 'rgba(0,0,0,0)');
      ctx.fillStyle = g;
      ctx.beginPath();
      ctx.arc(bx, by, br, 0, Math.PI * 2);
      ctx.fill();
    }}

    // Crisp luminous ribbon arcs swirling through the orb
    for (let j = 0; j < 3; j++) {{
      ctx.beginPath();
      const freq = 2 + j;
      const amp = (state === 'speaking' ? 28 : state === 'listening' ? 18 : 13) + j * 4;
      for (let x = CX - baseR; x <= CX + baseR; x += 5) {{
        const norm = (x - CX) / baseR;
        const env = Math.cos(norm * Math.PI * 0.5);
        const y = CY + Math.sin(norm * freq * Math.PI + t * speed * (1.8 + j * 0.4) + j * 2.1) * amp * env;
        if (x === CX - baseR) ctx.moveTo(x, y);
        else ctx.lineTo(x, y);
      }}
      ctx.strokeStyle = rgba(j === 0 ? colors[0] : colors[j % colors.length], state === 'speaking' ? 0.72 : 0.44);
      ctx.lineWidth = state === 'speaking' ? 3.2 : 2.2;
      ctx.stroke();
    }}

    // Subtle floating luminous micro-particles
    particles.forEach((p) => {{
      const ang = p.angle + t * speed * p.speed * 0.35;
      const pr = p.radius * baseR * (0.9 + 0.1 * Math.sin(t * 2 + p.phase));
      const px = CX + Math.cos(ang) * pr;
      const py = CY + Math.sin(ang) * pr;
      const alpha = 0.25 + 0.45 * (0.5 + 0.5 * Math.sin(t * 2.5 + p.phase));
      ctx.fillStyle = rgba(colors[0], alpha);
      ctx.beginPath();
      ctx.arc(px, py, p.size, 0, Math.PI * 2);
      ctx.fill();
    }});

    // Glassmorphic specular highlight on top-left
    const spec = ctx.createRadialGradient(CX - baseR * 0.36, CY - baseR * 0.38, 4, CX - baseR * 0.22, CY - baseR * 0.26, baseR * 0.72);
    spec.addColorStop(0, 'rgba(255, 255, 255, 0.52)');
    spec.addColorStop(0.28, 'rgba(186, 230, 253, 0.16)');
    spec.addColorStop(1, 'rgba(255, 255, 255, 0)');
    ctx.fillStyle = spec;
    ctx.beginPath();
    ctx.arc(CX, CY, baseR, 0, Math.PI * 2);
    ctx.fill();

    ctx.restore();

    // Subtle rim border around sphere
    ctx.globalCompositeOperation = 'source-over';
    const rim = ctx.createLinearGradient(CX - baseR, CY - baseR, CX + baseR, CY + baseR);
    rim.addColorStop(0, rgba(colors[0], 0.85));
    rim.addColorStop(0.5, rgba(colors[2], 0.45));
    rim.addColorStop(1, rgba(colors[1], 0.78));
    ctx.strokeStyle = rim;
    ctx.lineWidth = 2.0;
    ctx.beginPath();
    ctx.arc(CX, CY, baseR + 1, 0, Math.PI * 2);
    ctx.stroke();

    // Processing rotating energy arc outside sphere
    if (state === 'processing') {{
      const arcStart = t * 2.6;
      ctx.strokeStyle = rgba(colors[0], 0.9);
      ctx.lineWidth = 3.2;
      ctx.lineCap = 'round';
      ctx.beginPath();
      ctx.arc(CX, CY, baseR + 18, arcStart, arcStart + Math.PI * 0.58);
      ctx.stroke();

      ctx.strokeStyle = rgba(colors[2], 0.75);
      ctx.beginPath();
      ctx.arc(CX, CY, baseR + 18, arcStart + Math.PI, arcStart + Math.PI * 1.48);
      ctx.stroke();
    }}

    requestAnimationFrame(drawFrame);
  }}

  requestAnimationFrame(drawFrame);
}})();
</script>
</body>
</html>"""

    if hasattr(st, "iframe"):
        st.iframe(orb_html, width="stretch", height=height)
    else:
        import streamlit.components.v1 as components

        components.html(orb_html, height=height, scrolling=False)
