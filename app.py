"""
app.py - Streamlit Frontend for the AI School Helpdesk Chatbot (DPS AI Light UI).

Run from terminal:
    python -m streamlit run app.py
"""

from __future__ import annotations

import html
import random
import re
import time
from pathlib import Path

import streamlit as st
import streamlit.components.v1 as components

from chatbot import ChatResponse, SchoolHelpdeskBot


BASE_DIR = Path(__file__).resolve().parent
KNOWLEDGE_FILE = BASE_DIR / "knowledge_base.json"

st.set_page_config(
    page_title="DPS AI | Delhi Public School",
    page_icon="🏫",
    layout="wide",
    initial_sidebar_state="expanded",
)


def inject_light_theme_css() -> None:
    """Apply the clean light DPS AI theme matching the user's preferred UI."""
    st.markdown(
        """
        <style>
        /* =========================================================
           1. LIGHT THEME & ANIMATIONS
           ========================================================= */
        @keyframes floatHero {
            0%, 100% { transform: translateY(0px); }
            50%      { transform: translateY(-7px); }
        }

        @keyframes fadeUp {
            from { opacity: 0; transform: translateY(12px); }
            to   { opacity: 1; transform: translateY(0); }
        }

        @keyframes messageIn {
            from { opacity: 0; transform: translateY(8px) scale(0.98); }
            to   { opacity: 1; transform: translateY(0) scale(1); }
        }

        html, body {
            background:
                radial-gradient(ellipse at 50% 35%, #edf5ff 0%, transparent 55%),
                linear-gradient(135deg, #f8fbff, #eef4fc) !important;
        }

        [data-testid="stAppViewContainer"],
        [data-testid="stMain"],
        [data-testid="stHeader"],
        .stApp {
            background: transparent !important;
        }

        .stApp {
            color: #172033;
            overflow-x: clip;
        }

        [data-testid="stAppViewContainer"] {
            position: relative;
            z-index: 2;
        }

        [data-testid="stAppViewContainer"] [data-testid="stMainBlockContainer"],
        [data-testid="stAppViewContainer"] > .main .block-container {
            position: relative;
            z-index: 3;
            max-width: 860px;
            padding-top: 1.2rem;
            padding-bottom: 2rem;
            background: transparent !important;
        }

        /* Guaranteed SVG Constellation Background Layer (replaced seamlessly when live canvas mounts) */
        @keyframes constellationDrift {
            0%, 100% { transform: translate(0px, 0px) scale(1); }
            50%      { transform: translate(-18px, -12px) scale(1.02); }
        }
        #dpsConstellationFallback {
            position: fixed;
            inset: 0;
            width: 100vw;
            height: 100vh;
            z-index: 1;
            pointer-events: none;
            animation: constellationDrift 22s ease-in-out infinite;
        }

        /* =========================================================
           2. CRISP WHITE SIDEBAR
           ========================================================= */
        section[data-testid="stSidebar"] {
            background: rgba(255, 255, 255, 0.90) !important;
            backdrop-filter: blur(18px);
            -webkit-backdrop-filter: blur(18px);
            border-right: 1px solid rgba(30, 55, 95, 0.10);
            z-index: 5;
        }
        section[data-testid="stSidebar"] * {
            color: #172033;
        }

        .sidebar-brand {
            display: flex;
            align-items: center;
            gap: 11px;
            font-size: 20px;
            font-weight: 800;
            letter-spacing: -0.4px;
            color: #172033;
            margin-bottom: 0.9rem;
        }
        .brand-icon,
        .hero-symbol,
        .chat-heading-icon {
            display: inline-grid;
            place-items: center;
            color: #FFFFFF;
            font-weight: 800;
            background: linear-gradient(135deg, #4c9aff, #1558d6);
            box-shadow: 0 7px 20px rgba(40, 120, 255, 0.24);
        }
        .brand-icon {
            width: 34px;
            height: 34px;
            border-radius: 11px;
            font-size: 16px;
        }
        .sidebar-section-label {
            margin: 1.1rem 0 0.45rem 0.2rem;
            color: #9aa5b8 !important;
            font-size: 10px;
            font-weight: 700;
            letter-spacing: 1.5px;
            text-transform: uppercase;
        }
        .sidebar-footer {
            margin-top: 1.2rem;
            padding-top: 0.85rem;
            border-top: 1px solid rgba(30, 55, 95, 0.10);
            color: #758198 !important;
            font-size: 12px;
        }
        .sidebar-footer small {
            display: block;
            margin-top: 4px;
            margin-left: 14px;
            color: #a0aabd !important;
            font-size: 11px;
        }
        .online-dot {
            display: inline-block;
            width: 7px;
            height: 7px;
            margin-right: 6px;
            border-radius: 50%;
            background: #24bd83;
            box-shadow: 0 0 8px rgba(36, 189, 131, 0.45);
        }

        /* Sidebar Buttons (+ New chat & Categories) */
        section[data-testid="stSidebar"] .stButton > button {
            width: 100%;
            border-radius: 12px;
            border: 1px solid transparent;
            background: transparent;
            color: #59657b;
            font-size: 13.5px;
            font-weight: 500;
            justify-content: flex-start;
            text-align: left;
            padding: 0.52rem 0.8rem;
            transition: transform 0.18s cubic-bezier(0.34, 1.56, 0.64, 1),
                        background 0.2s ease, color 0.2s ease, box-shadow 0.2s ease;
        }
        section[data-testid="stSidebar"] .stButton > button:hover {
            background: #edf4ff;
            color: #175fcf;
            transform: translateX(3px);
        }
        section[data-testid="stSidebar"] .stButton > button:active {
            transform: scale(0.96);
        }
        /* Highlight the first sidebar button (+ New chat) */
        section[data-testid="stSidebar"] div[data-testid="stVerticalBlock"] > div:nth-child(2) .stButton > button {
            background: #f1f6ff;
            border: 1px solid #dce8fb;
            color: #245db8;
            font-weight: 600;
            padding: 0.68rem 0.9rem;
        }
        section[data-testid="stSidebar"] div[data-testid="stVerticalBlock"] > div:nth-child(2) .stButton > button:hover {
            background: #e4efff;
            transform: translateY(-2px);
            box-shadow: 0 4px 12px rgba(40, 120, 255, 0.14);
        }

        /* =========================================================
           3. TOP RIGHT OFFLINE PILL
           ========================================================= */
        .topbar-status {
            display: flex;
            justify-content: flex-end;
            margin-bottom: 0.5rem;
        }
        .offline-pill {
            display: inline-flex;
            align-items: center;
            padding: 6px 13px;
            border: 1px solid rgba(30, 55, 95, 0.10);
            border-radius: 30px;
            background: rgba(255, 255, 255, 0.78);
            backdrop-filter: blur(8px);
            color: #64718a;
            font-size: 12px;
            font-weight: 500;
            box-shadow: 0 2px 8px rgba(30, 55, 95, 0.05);
        }

        /* =========================================================
           4. HOME HERO SECTION
           ========================================================= */
        .hero-wrap {
            display: flex;
            flex-direction: column;
            align-items: center;
            text-align: center;
            padding-top: 2.2rem;
            animation: fadeUp 0.6s ease both;
        }
        .hero-symbol {
            width: 58px;
            height: 58px;
            border-radius: 18px;
            font-size: 27px;
            margin-bottom: 16px;
            animation: floatHero 4s ease-in-out infinite;
        }
        .hero-title {
            font-size: clamp(42px, 6vw, 62px);
            font-weight: 800;
            letter-spacing: -2.5px;
            color: #17233c;
            margin: 0;
            line-height: 1.05;
        }
        .hero-title span {
            color: #2878ff;
        }
        .hero-subtitle {
            margin-top: 8px;
            color: #78869e;
            font-size: 15px;
        }
        .hero-prompt {
            margin-top: 34px;
            margin-bottom: 12px;
            color: #3f4d65;
            font-size: 15px;
            font-weight: 600;
        }

        /* =========================================================
           5. ROUNDED WHITE SEARCH / CHAT INPUT CARD + SEND BUTTON
           ========================================================= */
        div[data-testid="stForm"] {
            position: sticky;
            bottom: 0.75rem;
            z-index: 30;
            max-width: 660px;
            margin: 0 auto;
            padding: 8px 10px 8px 16px;
            border: 1px solid rgba(70, 112, 180, 0.18);
            border-radius: 18px;
            background: rgba(255, 255, 255, 0.92);
            backdrop-filter: blur(12px);
            box-shadow: 0 12px 36px rgba(48, 87, 145, 0.10);
            transition: border-color 0.2s ease, box-shadow 0.2s ease, transform 0.2s ease;
        }
        div[data-testid="stForm"]:focus-within {
            border-color: rgba(40, 120, 255, 0.55);
            box-shadow: 0 12px 38px rgba(40, 120, 255, 0.16);
        }
        div[data-testid="stForm"] input {
            background: transparent !important;
            border: 0 !important;
            box-shadow: none !important;
            color: #172033 !important;
            font-size: 14.5px !important;
        }
        div[data-testid="stForm"] input::placeholder {
            color: #9aa5b8 !important;
        }
        div[data-testid="stFormSubmitButton"] > button {
            width: 100%;
            height: 44px;
            border: 0;
            border-radius: 13px;
            background: linear-gradient(135deg, #4594ff, #2167e6);
            color: #FFFFFF;
            font-size: 18px;
            font-weight: 700;
            box-shadow: 0 5px 15px rgba(40, 120, 255, 0.24);
            transition: transform 0.2s cubic-bezier(0.34, 1.56, 0.64, 1), box-shadow 0.2s ease;
        }
        div[data-testid="stFormSubmitButton"] > button:hover {
            transform: translateY(-2px) scale(1.04);
            box-shadow: 0 8px 20px rgba(40, 120, 255, 0.34);
            color: #FFFFFF;
        }
        div[data-testid="stFormSubmitButton"] > button:active {
            transform: scale(0.94);
        }

        /* Quick action pills & general buttons in main area */
        [data-testid="stMainBlockContainer"] .stButton > button {
            border: 1px solid rgba(70, 112, 180, 0.16);
            border-radius: 13px;
            background: rgba(255, 255, 255, 0.85);
            color: #53627b;
            font-size: 13px;
            font-weight: 700;
            padding: 0.55rem 1rem;
            box-shadow: 0 4px 14px rgba(48, 87, 145, 0.06);
            transition: transform 0.2s cubic-bezier(0.34, 1.56, 0.64, 1),
                        background 0.2s ease, border-color 0.2s ease,
                        color 0.2s ease, box-shadow 0.2s ease;
        }
        [data-testid="stMainBlockContainer"] .stButton > button:hover {
            border-color: rgba(40, 120, 255, 0.42);
            background: #FFFFFF;
            color: #1558d6;
            transform: translateY(-3px);
            box-shadow: 0 9px 22px rgba(48, 87, 145, 0.12);
        }
        [data-testid="stMainBlockContainer"] .stButton > button:active {
            transform: scale(0.95);
        }

        .home-hint {
            text-align: center;
            margin-top: 16px;
            color: #9aa5b8;
            font-size: 12px;
        }
        .home-footer {
            text-align: center;
            margin-top: 26px;
            color: #a0aabd;
            font-size: 11px;
        }

        /* =========================================================
           6. CHAT VIEW (CLEAN LIGHT BUBBLES)
           ========================================================= */
        .chat-heading {
            display: flex;
            align-items: center;
            gap: 12px;
            padding-bottom: 12px;
            margin-bottom: 10px;
            border-bottom: 1px solid rgba(30, 55, 95, 0.10);
        }
        .chat-heading-icon {
            width: 40px;
            height: 40px;
            border-radius: 13px;
            font-size: 18px;
        }
        .chat-heading-title {
            font-size: 16px;
            font-weight: 700;
            color: #172033;
            margin: 0;
        }
        .chat-heading-sub {
            font-size: 12px;
            color: #758198;
            margin: 2px 0 0 0;
        }

        [data-testid="stVerticalBlockBorderWrapper"] {
            border-color: rgba(30, 55, 95, 0.08) !important;
            background: rgba(255, 255, 255, 0.45) !important;
            backdrop-filter: blur(6px);
            border-radius: 16px !important;
        }

        .chat-row {
            display: flex;
            align-items: flex-end;
            gap: 8px;
            margin-bottom: 14px;
            width: 100%;
            animation: messageIn 0.28s ease both;
        }
        .chat-row.user {
            justify-content: flex-end;
        }
        .chat-row.bot {
            justify-content: flex-start;
        }
        .chat-bubble {
            max-width: 78%;
            padding: 12px 16px;
            border-radius: 15px;
            font-size: 14px;
            line-height: 1.6;
            overflow-wrap: anywhere;
        }
        .chat-bubble.user {
            background: #2878ff;
            color: #FFFFFF;
            border-bottom-right-radius: 5px;
            box-shadow: 0 5px 16px rgba(40, 120, 255, 0.22);
        }
        .chat-bubble.bot {
            background: rgba(255, 255, 255, 0.94);
            color: #344159;
            border: 1px solid rgba(30, 55, 95, 0.10);
            border-bottom-left-radius: 5px;
            box-shadow: 0 5px 18px rgba(48, 87, 145, 0.06);
        }
        .chat-meta {
            margin-top: 8px;
            padding-top: 6px;
            border-top: 1px solid rgba(30, 55, 95, 0.08);
            display: flex;
            flex-wrap: wrap;
            gap: 6px;
            font-size: 11px;
        }
        .meta-tag {
            background: #edf4ff;
            color: #175fcf;
            padding: 2px 8px;
            border-radius: 999px;
            font-weight: 600;
        }
        .meta-tag.fallback {
            background: #fef3c7;
            color: #92400e;
        }

        @media (prefers-reduced-motion: reduce) {
            .hero-symbol, .hero-wrap, .chat-row, #dpsConstellationFallback {
                animation: none !important;
            }
            * {
                transition-duration: 0.01ms !important;
            }
        }
        </style>

        <!-- Constellation lines & nodes layer (stays visible even if iframe scripts are restricted) -->
        <svg id="dpsConstellationFallback" viewBox="0 0 1440 900" preserveAspectRatio="xMidYMid slice" aria-hidden="true">
            <g stroke="rgba(45, 125, 255, 0.20)" stroke-width="1.2" fill="none">
                <polyline points="120,160 245,110 340,210 210,290 120,160"/>
                <line x1="245" y1="110" x2="210" y2="290"/>
                <polyline points="420,90 540,170 475,270 340,210"/>
                <polyline points="960,120 1110,95 1230,210 1070,250 960,120"/>
                <line x1="1110" y1="95" x2="1070" y2="250"/>
                <polyline points="1260,340 1370,460 1240,560 1150,430 1260,340"/>
                <polyline points="160,540 290,480 390,620 230,710 160,540"/>
                <line x1="290" y1="480" x2="230" y2="710"/>
                <polyline points="560,720 710,790 850,700 730,620 560,720"/>
                <polyline points="1030,680 1180,760 1320,660 1190,590 1030,680"/>
            </g>
            <g fill="rgba(45, 125, 255, 0.55)">
                <circle cx="120" cy="160" r="3.2"/><circle cx="245" cy="110" r="2.8"/>
                <circle cx="340" cy="210" r="3.5"/><circle cx="210" cy="290" r="2.6"/>
                <circle cx="420" cy="90" r="2.5"/><circle cx="540" cy="170" r="3.1"/>
                <circle cx="475" cy="270" r="2.6"/><circle cx="960" cy="120" r="3.0"/>
                <circle cx="1110" cy="95" r="2.5"/><circle cx="1230" cy="210" r="3.4"/>
                <circle cx="1070" cy="250" r="2.8"/><circle cx="1260" cy="340" r="3.2"/>
                <circle cx="1370" cy="460" r="2.6"/><circle cx="1240" cy="560" r="3.1"/>
                <circle cx="1150" cy="430" r="2.4"/><circle cx="160" cy="540" r="3.2"/>
                <circle cx="290" cy="480" r="2.7"/><circle cx="390" cy="620" r="3.5"/>
                <circle cx="230" cy="710" r="2.8"/><circle cx="560" cy="720" r="2.6"/>
                <circle cx="710" cy="790" r="3.2"/><circle cx="850" cy="700" r="2.7"/>
                <circle cx="730" cy="620" r="2.4"/><circle cx="1030" cy="680" r="3.0"/>
                <circle cx="1180" cy="760" r="3.3"/><circle cx="1320" cy="660" r="2.5"/>
                <circle cx="1190" cy="590" r="2.9"/>
            </g>
        </svg>
        """,
        unsafe_allow_html=True,
    )


def inject_constellation_canvas() -> None:
    """Inject the interactive light-blue constellation particle canvas onto the parent page."""
    components.html(
        """
        <script>
        (function () {
            try {
                const parentDoc = window.parent.document;
                const parentWin = window.parent;
                if (!parentDoc || !parentDoc.body) return;

                let canvas = parentDoc.getElementById("dpsParticleCanvas");
                if (!canvas) {
                    canvas = parentDoc.createElement("canvas");
                    canvas.id = "dpsParticleCanvas";
                    canvas.style.position = "fixed";
                    canvas.style.inset = "0";
                    canvas.style.width = "100%";
                    canvas.style.height = "100%";
                    canvas.style.zIndex = "1";
                    canvas.style.pointerEvents = "none";
                    parentDoc.body.prepend(canvas);
                }

                // Hide static SVG fallback once live interactive canvas is active
                const fallbackSvg = parentDoc.getElementById("dpsConstellationFallback");
                if (fallbackSvg) {
                    fallbackSvg.style.display = "none";
                }

                if (parentWin.__dpsCanvasRunning) return;
                parentWin.__dpsCanvasRunning = true;

                const ctx = canvas.getContext("2d");
                let particles = [];
                let bursts = [];
                let width = 0;
                let height = 0;
                const mouse = { x: -1000, y: -1000 };
                const particleCount = 85;
                const connectionDistance = 135;

                function resizeCanvas() {
                    const ratio = Math.min(parentWin.devicePixelRatio || 1, 2);
                    width = parentWin.innerWidth;
                    height = parentWin.innerHeight;
                    canvas.width = width * ratio;
                    canvas.height = height * ratio;
                    canvas.style.width = width + "px";
                    canvas.style.height = height + "px";
                    ctx.setTransform(ratio, 0, 0, ratio, 0, 0);

                    particles = [];
                    for (let i = 0; i < particleCount; i++) {
                        particles.push({
                            x: Math.random() * width,
                            y: Math.random() * height,
                            vx: (Math.random() - 0.5) * 0.42,
                            vy: (Math.random() - 0.5) * 0.42,
                            size: Math.random() * 2 + 1
                        });
                    }
                }

                parentWin.addEventListener("resize", resizeCanvas);
                parentWin.addEventListener("pointermove", (e) => {
                    mouse.x = e.clientX;
                    mouse.y = e.clientY;
                });
                parentWin.addEventListener("pointerleave", () => {
                    mouse.x = -1000;
                    mouse.y = -1000;
                });
                parentDoc.addEventListener("click", (e) => {
                    bursts.push({ x: e.clientX, y: e.clientY, radius: 4, alpha: 0.55 });
                });

                function animate() {
                    ctx.clearRect(0, 0, width, height);
                    for (let i = 0; i < particles.length; i++) {
                        const p = particles[i];
                        const dx = mouse.x - p.x;
                        const dy = mouse.y - p.y;
                        const dist = Math.sqrt(dx * dx + dy * dy);
                        if (dist < 115 && dist > 0) {
                            const force = (115 - dist) / 115;
                            p.vx -= (dx / dist) * force * 0.025;
                            p.vy -= (dy / dist) * force * 0.025;
                        }
                        p.x += p.vx;
                        p.y += p.vy;
                        p.vx *= 0.995;
                        p.vy *= 0.995;
                        if (p.x < 0 || p.x > width) p.vx *= -1;
                        if (p.y < 0 || p.y > height) p.vy *= -1;

                        ctx.beginPath();
                        ctx.arc(p.x, p.y, p.size, 0, Math.PI * 2);
                        ctx.fillStyle = "rgba(45, 125, 255, 0.65)";
                        ctx.fill();

                        for (let j = i + 1; j < particles.length; j++) {
                            const o = particles[j];
                            const lx = p.x - o.x;
                            const ly = p.y - o.y;
                            const ld = Math.sqrt(lx * lx + ly * ly);
                            if (ld < connectionDistance) {
                                const alpha = (1 - ld / connectionDistance) * 0.25;
                                ctx.beginPath();
                                ctx.moveTo(p.x, p.y);
                                ctx.lineTo(o.x, o.y);
                                ctx.strokeStyle = `rgba(45, 125, 255, ${alpha})`;
                                ctx.lineWidth = 1;
                                ctx.stroke();
                            }
                        }
                    }

                    bursts = bursts.filter((b) => b.alpha > 0.02);
                    for (const b of bursts) {
                        ctx.beginPath();
                        ctx.arc(b.x, b.y, b.radius, 0, Math.PI * 2);
                        ctx.strokeStyle = `rgba(40, 120, 255, ${b.alpha})`;
                        ctx.lineWidth = 1.5;
                        ctx.stroke();
                        b.radius += 2.2;
                        b.alpha *= 0.94;
                    }
                    parentWin.requestAnimationFrame(animate);
                }

                resizeCanvas();
                animate();
            } catch (err) {
                // Safe fallback if running in headless test mode
            }
        })();
        </script>
        """,
        height=0,
    )


@st.cache_resource
def get_bot() -> SchoolHelpdeskBot:
    """Create and cache the NLP chatbot instance."""
    return SchoolHelpdeskBot(KNOWLEDGE_FILE)


def init_session_state() -> None:
    """Initialize chat history and UI state for the current browser session."""
    if "messages" not in st.session_state:
        st.session_state.messages = []
    if "selected_category" not in st.session_state:
        st.session_state.selected_category = "All Categories"
    if "openai_key" not in st.session_state:
        st.session_state.openai_key = ""
    if "voice_lang" not in st.session_state:
        st.session_state.voice_lang = "en-IN"
    if "voice_reply_enabled" not in st.session_state:
        st.session_state.voice_reply_enabled = False
    if "last_spoken_idx" not in st.session_state:
        st.session_state.last_spoken_idx = -1


def clear_conversation() -> None:
    """Return to the clean Home screen and clear current session messages."""
    st.session_state.messages = []
    st.session_state.selected_category = "All Categories"
    st.session_state.last_spoken_idx = -1


def process_user_question(bot: SchoolHelpdeskBot, question: str) -> None:
    """Append the user's question, run NLP matching with a spinner, and record the reply."""
    cleaned = question.strip()
    if not cleaned:
        return

    st.session_state.messages.append({"role": "user", "text": cleaned})

    with st.spinner("Thinking..."):
        time.sleep(0.15)
        api_key = st.session_state.get("openai_key", "").strip() or None
        response: ChatResponse = bot.answer_question(
            user_query=cleaned,
            category_filter=st.session_state.selected_category,
            openai_api_key=api_key,
        )

    st.session_state.messages.append(
        {
            "role": "bot",
            "text": response.answer,
            "category": response.category,
            "confidence": response.confidence,
            "matched_question": response.matched_question,
            "is_fallback": response.is_fallback,
            "is_sample_info": response.is_sample_info,
            "suggestions": response.suggestions or [],
        }
    )


def format_message_html(text: str) -> str:
    """Safely escape HTML while preserving simple bold markdown and line breaks."""
    escaped = html.escape(text)
    escaped = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", escaped)
    escaped = re.sub(r"\*(.+?)\*", r"<em>\1</em>", escaped)
    return escaped.replace("\n", "<br>")


def render_chat_message(msg: dict, msg_index: int, bot: SchoolHelpdeskBot) -> None:
    """Render an individual user or chatbot message bubble."""
    role = msg.get("role", "bot")
    body_html = format_message_html(msg.get("text", ""))

    if role == "user":
        st.markdown(
            f"""
            <div class="chat-row user">
                <div class="chat-bubble user">{body_html}</div>
            </div>
            """,
            unsafe_allow_html=True,
        )
        return

    category = html.escape(str(msg.get("category", "General")))
    confidence = msg.get("confidence", 0.0)
    is_fallback = msg.get("is_fallback", False)
    is_sample = msg.get("is_sample_info", False)

    meta_badges = [f'<span class="meta-tag">📂 {category}</span>']
    if msg.get("matched_question"):
        pct = int(round(float(confidence) * 100))
        meta_badges.append(f'<span class="meta-tag">Match {pct}%</span>')
    if is_sample:
        meta_badges.append('<span class="meta-tag">Sample Info</span>')
    if is_fallback:
        meta_badges.append('<span class="meta-tag fallback">Contact School Office</span>')

    st.markdown(
        f"""
        <div class="chat-row bot">
            <div class="chat-bubble bot">
                <div>{body_html}</div>
                <div class="chat-meta">{"".join(meta_badges)}</div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    suggestions = msg.get("suggestions") or []
    if suggestions and msg_index == len(st.session_state.messages) - 1:
        cols = st.columns(min(len(suggestions), 2))
        for idx, suggestion in enumerate(suggestions):
            with cols[idx % len(cols)]:
                if st.button(
                    suggestion,
                    key=f"msg_sugg_{msg_index}_{idx}",
                    use_container_width=True,
                ):
                    process_user_question(bot, suggestion)
                    st.rerun()


def render_sidebar(bot: SchoolHelpdeskBot) -> None:
    """Render clean white sidebar matching the DPS AI UI."""
    category_icons = {
        "School timings": "⏰",
        "Admission procedures": "📝",
        "Subjects and curriculum": "📚",
        "School facilities": "🏫",
        "Examination information": "🧪",
        "Holidays and vacations": "🗓️",
        "School events": "🎉",
        "Fees and payment information": "💳",
        "Contact information": "📞",
        "General school information": "ℹ️",
    }

    with st.sidebar:
        st.markdown(
            """
            <div class="sidebar-brand">
                <div class="brand-icon">D</div>
                <span>DPS AI</span>
            </div>
            """,
            unsafe_allow_html=True,
        )

        if st.button("＋  New chat", key="sidebar_clear", use_container_width=True):
            clear_conversation()
            st.rerun()

        st.markdown('<p class="sidebar-section-label">EXPLORE</p>', unsafe_allow_html=True)

        for cat in bot.categories:
            icon = category_icons.get(cat, "📌")
            if st.button(f"{icon}  {cat}", key=f"cat_btn_{cat}", use_container_width=True):
                st.session_state.selected_category = cat
                sample_qs = bot.get_suggested_questions(category=cat, limit=1)
                if sample_qs:
                    process_user_question(bot, sample_qs[0])
                st.rerun()

        with st.expander("📖 Browse All FAQs"):
            chosen_cat = st.selectbox(
                "Category",
                options=["All Categories"] + bot.categories,
                key="browser_category",
            )
            items = bot.get_faqs_by_category(chosen_cat)
            st.caption(f"{len(items)} FAQs")
            for item in items:
                st.markdown(f"**{item.get('question')}**")
                st.caption(item.get("answer", ""))
                if st.button(
                    "Ask this",
                    key=f"ask_faq_{item.get('id', item.get('question'))}",
                    use_container_width=True,
                ):
                    process_user_question(bot, item.get("question", ""))
                    st.rerun()
                st.markdown("---")

        with st.expander("🎙️ Voice Controls"):
            lang_label = st.selectbox(
                "Voice Input Language",
                options=["English / Hinglish (en-IN)", "Hindi (hi-IN)"],
                index=0 if st.session_state.voice_lang == "en-IN" else 1,
            )
            st.session_state.voice_lang = "en-IN" if "en-IN" in lang_label else "hi-IN"
            st.session_state.voice_reply_enabled = st.toggle(
                "🔊 Speak answers aloud",
                value=st.session_state.voice_reply_enabled,
            )
            st.caption("Uses Chrome/Edge Web Speech API (allow mic permission when prompted).")

        with st.expander("⚙️ Settings & Privacy"):
            if st.button("🔄 Reload Knowledge Base", key="sidebar_reload", use_container_width=True):
                bot.reload_knowledge()
                st.success(f"Loaded {len(bot.faqs)} FAQs")
            st.caption(
                "• Do not share passwords, OTPs, or private records.\n"
                "• Chat history stays in this session only."
            )
            api_input = st.text_input(
                "OpenAI API Key (optional)",
                value=st.session_state.openai_key,
                type="password",
                placeholder="sk-...",
            )
            st.session_state.openai_key = api_input

        school_name = html.escape(bot.metadata.get("school_name", "Delhi Public School"))
        st.markdown(
            f"""
            <div class="sidebar-footer">
                <span class="online-dot"></span>Offline assistant
                <small>Made for {school_name}</small>
            </div>
            """,
            unsafe_allow_html=True,
        )


def render_voice_button(lang_code: str) -> None:
    """Inject top-level SpeechRecognition controller and mic button directly into parent page.

    Running the script in window.parent avoids Streamlit iframe microphone restrictions
    and uses React's _valueTracker reset so recognized speech reliably submits st.form.
    """
    safe_lang = "hi-IN" if lang_code == "hi-IN" else "en-IN"
    components.html(
        f"""
        <script>
        (function () {{
            try {{
                const parentWin = window.parent;
                const parentDoc = parentWin.document;
                parentWin.__dpsVoiceLang = "{safe_lang}";

                if (!parentDoc.getElementById("dpsVoiceStyles")) {{
                    const styleEl = parentDoc.createElement("style");
                    styleEl.id = "dpsVoiceStyles";
                    styleEl.textContent = `
                        #dpsVoiceWrap {{
                            display: flex;
                            justify-content: center;
                            align-items: center;
                            gap: 10px;
                            margin: 10px auto 6px auto;
                            position: relative;
                            z-index: 25;
                        }}
                        #dpsTopVoiceBtn {{
                            display: inline-flex;
                            align-items: center;
                            gap: 8px;
                            padding: 8px 18px;
                            border-radius: 999px;
                            border: 1px solid rgba(40, 120, 255, 0.28);
                            background: rgba(255, 255, 255, 0.92);
                            color: #1558d6;
                            font-family: "Segoe UI", Arial, sans-serif;
                            font-size: 13px;
                            font-weight: 700;
                            cursor: pointer;
                            box-shadow: 0 4px 14px rgba(48, 87, 145, 0.08);
                            transition: transform 0.2s cubic-bezier(0.34, 1.56, 0.64, 1),
                                        box-shadow 0.2s ease, background 0.2s ease;
                        }}
                        #dpsTopVoiceBtn:hover {{
                            transform: translateY(-2px);
                            background: #ffffff;
                            box-shadow: 0 7px 18px rgba(40, 120, 255, 0.16);
                        }}
                        #dpsTopVoiceBtn:active {{
                            transform: scale(0.95);
                        }}
                        #dpsTopVoiceBtn.listening {{
                            background: #fef2f2;
                            border-color: #ef4444;
                            color: #dc2626;
                            box-shadow: 0 0 0 4px rgba(239, 68, 68, 0.16);
                        }}
                    `;
                    parentDoc.head.appendChild(styleEl);
                }}

                if (!parentDoc.getElementById("dpsVoiceScript")) {{
                    const scriptEl = parentDoc.createElement("script");
                    scriptEl.id = "dpsVoiceScript";
                    scriptEl.textContent = `
                    (function () {{
                        if (window.__dpsVoiceInitialized) return;
                        window.__dpsVoiceInitialized = true;

                        let recognition = null;
                        let isListening = false;

                        function submitTranscriptToStreamlit(text) {{
                            const form = document.querySelector('div[data-testid="stForm"]');
                            if (!form) return false;
                            const inputEl = form.querySelector('input[type="text"]');
                            const submitBtn = form.querySelector('div[data-testid="stFormSubmitButton"] button');
                            if (!inputEl || !submitBtn) return false;

                            inputEl.focus();
                            const tracker = inputEl._valueTracker;
                            if (tracker) {{
                                tracker.setValue("");
                            }}

                            const setter = Object.getOwnPropertyDescriptor(
                                window.HTMLInputElement.prototype,
                                "value"
                            ).set;
                            setter.call(inputEl, text);

                            inputEl.dispatchEvent(new InputEvent("input", {{
                                bubbles: true,
                                inputType: "insertText",
                                data: text
                            }}));
                            inputEl.dispatchEvent(new Event("change", {{ bubbles: true }}));

                            setTimeout(() => {{
                                submitBtn.click();
                            }}, 280);
                            return true;
                        }}

                        function handleVoiceClick() {{
                            const btn = document.getElementById("dpsTopVoiceBtn");
                            const icon = document.getElementById("dpsTopVoiceIcon");
                            const label = document.getElementById("dpsTopVoiceLabel");
                            if (!btn || !icon || !label) return;

                            const SpeechRec = window.SpeechRecognition || window.webkitSpeechRecognition;
                            if (!SpeechRec) {{
                                icon.textContent = "⚠️";
                                label.textContent = "Use Chrome or Edge for voice";
                                return;
                            }}

                            // Unlock SpeechSynthesis on user gesture if enabled
                            try {{
                                if (window.speechSynthesis) {{
                                    window.speechSynthesis.cancel();
                                }}
                            }} catch (e) {{}}

                            if (isListening && recognition) {{
                                recognition.stop();
                                return;
                            }}

                            try {{
                                recognition = new SpeechRec();
                                recognition.lang = window.__dpsVoiceLang || "en-IN";
                                recognition.interimResults = true;
                                recognition.continuous = false;
                                recognition.maxAlternatives = 1;

                                let finalTranscript = "";

                                recognition.onstart = () => {{
                                    isListening = true;
                                    btn.classList.add("listening");
                                    icon.textContent = "🔴";
                                    label.textContent = "Listening... Speak now";
                                }};

                                recognition.onresult = (event) => {{
                                    let interim = "";
                                    for (let i = event.resultIndex; i < event.results.length; i++) {{
                                        const txt = event.results[i][0].transcript;
                                        if (event.results[i].isFinal) {{
                                            finalTranscript += txt + " ";
                                        }} else {{
                                            interim += txt;
                                        }}
                                    }}
                                    const preview = (finalTranscript || interim).trim();
                                    if (preview) {{
                                        label.textContent = "🗣️ " + preview.slice(0, 32);
                                    }}
                                    if (finalTranscript.trim()) {{
                                        const clean = finalTranscript.trim();
                                        icon.textContent = "✓";
                                        label.textContent = "Sending: " + clean.slice(0, 28);
                                        submitTranscriptToStreamlit(clean);
                                    }}
                                }};

                                recognition.onerror = (event) => {{
                                    isListening = false;
                                    btn.classList.remove("listening");
                                    icon.textContent = "⚠️";
                                    if (event.error === "not-allowed" || event.error === "service-not-allowed") {{
                                        label.textContent = "Allow mic in browser address bar";
                                    }} else if (event.error === "no-speech") {{
                                        label.textContent = "No voice heard — tap & speak";
                                    }} else if (event.error === "network") {{
                                        label.textContent = "Voice needs internet in Chrome/Edge";
                                    }} else {{
                                        label.textContent = "Mic error: " + event.error;
                                    }}
                                }};

                                recognition.onend = () => {{
                                    isListening = false;
                                    btn.classList.remove("listening");
                                    setTimeout(() => {{
                                        const curLabel = document.getElementById("dpsTopVoiceLabel");
                                        const curIcon = document.getElementById("dpsTopVoiceIcon");
                                        if (curLabel && curIcon && !curLabel.textContent.startsWith("Allow") && !curLabel.textContent.startsWith("Voice needs")) {{
                                            const lang = window.__dpsVoiceLang || "en-IN";
                                            curIcon.textContent = "🎤";
                                            curLabel.textContent = "Speak Question (" + lang + ")";
                                        }}
                                    }}, 2200);
                                }};

                                recognition.start();
                            }} catch (err) {{
                                isListening = false;
                                btn.classList.remove("listening");
                                icon.textContent = "⚠️";
                                label.textContent = "Mic failed to start";
                            }}
                        }}

                        function ensureVoiceButton() {{
                            const form = document.querySelector('div[data-testid="stForm"]');
                            if (!form || !form.parentElement) return;
                            const lang = window.__dpsVoiceLang || "en-IN";
                            let wrap = document.getElementById("dpsVoiceWrap");
                            if (!wrap) {{
                                wrap = document.createElement("div");
                                wrap.id = "dpsVoiceWrap";
                                wrap.innerHTML =
                                    '<button id="dpsTopVoiceBtn" type="button" title="Click and speak your question">' +
                                    '<span id="dpsTopVoiceIcon">🎤</span>' +
                                    '<span id="dpsTopVoiceLabel">Speak Question (' + lang + ')</span>' +
                                    '</button>';
                                form.insertAdjacentElement("afterend", wrap);
                                document.getElementById("dpsTopVoiceBtn").addEventListener("click", handleVoiceClick);
                            }} else {{
                                if (form.nextElementSibling !== wrap) {{
                                    form.insertAdjacentElement("afterend", wrap);
                                }}
                                if (!isListening) {{
                                    const lbl = document.getElementById("dpsTopVoiceLabel");
                                    if (lbl && lbl.textContent.startsWith("Speak Question")) {{
                                        lbl.textContent = "Speak Question (" + lang + ")";
                                    }}
                                }}
                            }}
                        }}

                        ensureVoiceButton();
                        const observer = new MutationObserver(() => ensureVoiceButton());
                        observer.observe(document.body, {{ childList: true, subtree: true }});
                    }})();
                    `;
                    parentDoc.body.appendChild(scriptEl);
                }}
            }} catch (err) {{
                // Safe no-op in headless test mode
            }}
        }})();
        </script>
        """,
        height=0,
    )


def maybe_speak_latest_reply() -> None:
    """Speak the newest bot answer aloud via browser SpeechSynthesis when enabled."""
    if not st.session_state.get("voice_reply_enabled", False):
        return
    messages = st.session_state.get("messages", [])
    if not messages:
        return
    last_idx = len(messages) - 1
    last_msg = messages[last_idx]
    if last_msg.get("role") != "bot" or st.session_state.last_spoken_idx == last_idx:
        return

    st.session_state.last_spoken_idx = last_idx
    clean_text = re.sub(r"\[Sample Info\]\s*", "", last_msg.get("text", ""))
    clean_text = re.sub(r"[*_`#]", "", clean_text).replace("\n", " ").strip()
    if not clean_text:
        return

    import json as _json
    js_text = _json.dumps(clean_text[:500])
    js_lang = _json.dumps(st.session_state.get("voice_lang", "en-IN"))

    components.html(
        f"""
        <script>
        (function () {{
            try {{
                const parentWin = window.parent;
                const synth = parentWin.speechSynthesis || window.speechSynthesis;
                if (!synth) return;
                synth.cancel();
                const Utter = parentWin.SpeechSynthesisUtterance || SpeechSynthesisUtterance;
                const utter = new Utter({js_text});
                utter.lang = {js_lang};
                utter.rate = 1.0;
                const voices = synth.getVoices ? synth.getVoices() : [];
                const preferred = voices.find(v => v.lang && v.lang.toLowerCase().startsWith({js_lang}.toLowerCase().slice(0, 2)));
                if (preferred) utter.voice = preferred;
                setTimeout(() => synth.speak(utter), 120);
            }} catch (e) {{}}
        }})();
        </script>
        """,
        height=0,
    )


def render_input_bar(bot: SchoolHelpdeskBot, placeholder: str) -> None:
    """Render the clean white rounded search/chat input box with blue arrow submit button."""
    with st.form(key="question_form", clear_on_submit=True):
        col_input, col_send = st.columns([7, 1])
        with col_input:
            user_question = st.text_input(
                "Ask DPS AI",
                placeholder=placeholder,
                label_visibility="collapsed",
            )
        with col_send:
            submitted = st.form_submit_button("➜", use_container_width=True)

        if submitted and user_question.strip():
            process_user_question(bot, user_question)
            st.rerun()

    render_voice_button(st.session_state.get("voice_lang", "en-IN"))


def render_home_screen(bot: SchoolHelpdeskBot) -> None:
    """Render the clean centered DPS AI hero screen when no chat messages exist yet."""
    school_name = html.escape(bot.metadata.get("school_name", "Delhi Public School"))

    st.markdown(
        """
        <div class="hero-wrap">
            <div class="hero-symbol">D</div>
            <h1 class="hero-title">DPS <span>AI</span></h1>
            <p class="hero-subtitle">Your school. Your knowledge. One assistant.</p>
            <p class="hero-prompt">What would you like to know today?</p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    render_input_bar(bot, placeholder="Ask DPS AI anything...")

    # Two centered quick action buttons matching the reference UI
    _, col_left, col_right, _ = st.columns([1.2, 1.5, 1.5, 1.2])
    with col_left:
        if st.button("🏫  DELHI PUBLIC SCHOOL", key="dps_quick_btn", use_container_width=True):
            process_user_question(bot, "Tell me about the school, its motto, and vision.")
            st.rerun()
    with col_right:
        if st.button("✦  Surprise Me", key="surprise_btn", use_container_width=True):
            all_qs = [item["question"] for item in bot.faqs if item.get("question")]
            if all_qs:
                process_user_question(bot, random.choice(all_qs))
                st.rerun()

    st.markdown(
        f"""
        <p class="home-hint">A simple assistant for learning and exploring.</p>
        <p class="home-footer">Designed for {school_name} • Sample School Knowledge Base</p>
        """,
        unsafe_allow_html=True,
    )


def render_chat_screen(bot: SchoolHelpdeskBot) -> None:
    """Render the clean light chat conversation view once the user asks a question."""
    school_name = html.escape(bot.metadata.get("school_name", "Delhi Public School"))

    st.markdown(
        f"""
        <div class="chat-heading">
            <div class="chat-heading-icon">D</div>
            <div>
                <p class="chat-heading-title">DPS AI Assistant</p>
                <p class="chat-heading-sub">{school_name} • Topic: {html.escape(st.session_state.selected_category)}</p>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    chat_container = st.container(height=420, border=True)
    with chat_container:
        for idx, message in enumerate(st.session_state.messages):
            render_chat_message(message, idx, bot)

    render_input_bar(bot, placeholder="Ask another question...")


def main() -> None:
    inject_light_theme_css()
    inject_constellation_canvas()

    bot = get_bot()
    init_session_state()

    render_sidebar(bot)

    # Top-right Offline indicator matching reference UI
    st.markdown(
        """
        <div class="topbar-status">
            <span class="offline-pill"><span class="online-dot"></span>Offline</span>
        </div>
        """,
        unsafe_allow_html=True,
    )

    if not st.session_state.messages:
        render_home_screen(bot)
    else:
        render_chat_screen(bot)
        maybe_speak_latest_reply()


if __name__ == "__main__":
    main()
