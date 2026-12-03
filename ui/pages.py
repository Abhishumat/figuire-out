# ui/pages.py
from __future__ import annotations

import html
import logging
from pathlib import Path
import streamlit as st

from Agent.main import Orchestrator
from ui.renderer import ArtifactRenderer
from ui.state import SessionStateManager


@st.cache_data
def _load_css(css_path: str) -> str:
    return Path(css_path).read_text(encoding="utf-8")


class _StreamlitLogHandler(logging.Handler):
    """Streams live backend Orchestrator/LLMRouter logs into an open st.status box."""

    def __init__(self, status_box, log_placeholder) -> None:
        super().__init__(level=logging.INFO)
        self.status_box = status_box
        self.log_placeholder = log_placeholder
        self.lines: list[str] = []

    def emit(self, record: logging.LogRecord) -> None:
        msg = record.getMessage()
        self.lines.append(f"[{record.levelname}] {msg}")
        if msg.startswith(("1.", "2.", "3.", "4.", "Attempt", "[Fallback")):
            self.status_box.update(label=f"LOGIQ · {msg}", state="running")
        self.log_placeholder.code("\n".join(self.lines[-10:]), language="text")


class FigureOutApp:
    """Class-based Streamlit UI wired directly to the Orchestrator backend."""

    MODEL_OPTIONS: dict[str, str | None] = {
        "Auto (Default Fallback Route)": None,
        "Gemini 3.8 Flash": "gemini:gemini-3.8-flash",
        "Gemini 3.5 Flash-Lite": "gemini:gemini-3.5-flash-lite",
        "Groq (gpt-oss-120b)": "groq:openai/gpt-oss-120b",
        "OpenRouter (Free Auto)": "openrouter:openrouter/free",
    }

    LOGO_SVG = (
        '<span class="brand-mark"><svg viewBox="0 0 64 64" role="img" aria-label="LOGIQ mark">'
        '<rect width="64" height="64" rx="18" fill="#171916"/>'
        '<circle cx="29" cy="29" r="18" fill="none" stroke="#c9f36b" stroke-width="6"/>'
        '<path d="M42 42 55 55" stroke="#c9f36b" stroke-width="7" stroke-linecap="round"/>'
        '<circle cx="29" cy="29" r="4" fill="#f4f5ef"/></svg></span>'
    )

    def __init__(self, app_dir: Path) -> None:
        self.app_dir = app_dir
        icon_file = app_dir / "assets" / "favicon.png"
        self.icon = str(icon_file) if icon_file.exists() else ":material/science:"
        self.avatar = str(icon_file) if icon_file.exists() else None
        self.state = SessionStateManager(history_dir=app_dir / "History")

    def _run_backend(self, cid: str) -> None:
        messages = self.state.conversations[cid]["messages"]
        for idx, msg in enumerate(messages):
            if msg.get("role") != "user" or msg.get("status") != "pending":
                continue

            if not any(self.state.configured_providers().values()):
                msg["status"] = "error"
                msg["error"] = "No API keys found in .env (GEMINI_API_KEY, GROQ_API_KEY, or OPENROUTER_API_KEY)."
                return

            prompt = self.state.build_contextual_prompt(cid, idx)
            orchestrator = Orchestrator(model_name=self.state.selected_model)
            ui_handler = None

            try:
                with st.status("LOGIQ · Initializing pipeline…", expanded=True) as status:
                    st.markdown(
                        '<div class="thinking-row"><div class="thinking-dots"><i></i><i></i><i></i></div>'
                        '<div style="color:#9da497;font-size:.8rem;">Live backend trace</div></div>',
                        unsafe_allow_html=True,
                    )
                    log_box = st.empty()
                    # Attach AFTER Orchestrator() init so file/console handlers remain intact
                    ui_handler = _StreamlitLogHandler(status, log_box)
                    orchestrator.logger.addHandler(ui_handler)

                    artifact = orchestrator.solve(prompt)
                    ok = bool(artifact.get("execution_success"))
                    status.update(
                        label="Investigation complete" if ok else "Completed with warnings",
                        state="complete" if ok else "error",
                        expanded=False,
                    )

                msg["status"] = "answered"
                messages.insert(idx + 1, {"role": "assistant", "artifact": artifact})
            except Exception as exc:
                msg["status"] = "error"
                msg["error"] = str(exc)[:400]
            finally:
                if ui_handler is not None:
                    orchestrator.logger.removeHandler(ui_handler)
            return

    def render_home(self) -> None:
        st.markdown(
            '<section class="hero"><div class="hero-overline"><span class="live-dot"></span> '
            'COMPUTATIONAL SKEPTIC ENGINE</div>'
            '<h1>Big questions,<br><em>verified in code.</em></h1>'
            '<p class="hero-copy">State a physics or engineering hypothesis. LOGIQ derives the math, '
            'runs it in a Python sandbox, tracks every assumption, and surfaces what still needs a lab.</p></section>',
            unsafe_allow_html=True,
        )
        st.markdown(
            '<div class="section-heading"><div class="section-label">Start an investigation</div>'
            '<div class="section-hint">Opens directly in Chat.</div></div>',
            unsafe_allow_html=True,
        )
        if question := st.chat_input("Type a physics or engineering hypothesis…"):
            self.state.new_conversation(question)
            st.switch_page(self.chat_page)

    def render_chat(self) -> None:
        cid, conv = self.state.get_active_conversation()
        st.markdown(
            '<div class="hero-overline"><span class="live-dot"></span> LOGIQ CHAT</div>'
            f'<h1 style="font-size:clamp(1.8rem,4vw,2.8rem);letter-spacing:-.045em">'
            f'{html.escape(conv["title"])}</h1>',
            unsafe_allow_html=True,
        )
        self._run_backend(cid)

        for idx, msg in enumerate(conv["messages"]):
            if msg["role"] == "user":
                with st.chat_message("user"):
                    st.markdown(msg["content"])
                if msg.get("status") == "error":
                    st.error(msg.get("error", "Pipeline failed."))
                    if st.button("Retry", key=f"retry_{cid}_{idx}"):
                        msg["status"] = "pending"
                        msg.pop("error", None)
                        st.rerun()
            elif msg["role"] == "assistant":
                with st.chat_message("assistant", avatar=self.avatar):
                    ArtifactRenderer.render(msg.get("artifact", {}))

        if follow_up := st.chat_input("Test another hypothesis or variation…"):
            self.state.add_user_message(cid, follow_up)
            st.rerun()

    def render_settings(self) -> None:
        st.markdown(
            '<div class="hero-overline"><span class="live-dot"></span> BACKEND ROUTING</div>'
            '<h1 style="font-size:clamp(2.3rem,5vw,3.7rem);letter-spacing:-.055em">Settings</h1>'
            '<p class="hero-copy">API keys are managed safely via your backend <code>.env</code> file. '
            'Choose whether the backend uses the automatic fallback chain or forces a specific model.</p>',
            unsafe_allow_html=True,
        )
        providers = self.state.configured_providers()
        for col, (name, active) in zip(st.columns(len(providers)), providers.items()):
            with col:
                st.success(f"{name}: Key loaded") if active else st.warning(f"{name}: Missing in .env")

        labels = list(self.MODEL_OPTIONS)
        current_idx = list(self.MODEL_OPTIONS.values()).index(self.state.selected_model)
        choice = st.selectbox("Model routing mode", labels, index=current_idx)
        self.state.selected_model = self.MODEL_OPTIONS[choice]
        st.caption(f"Active route: `{self.state.selected_model or 'Default (Gemini 3.8 → 3.5 Lite → Groq → OpenRouter)'}`")

    def _render_chrome(self) -> None:
        with st.sidebar:
            st.markdown(f'<div class="side-brand">{self.LOGO_SVG}LOGI<strong>Q</strong></div>', unsafe_allow_html=True)
            st.markdown('<p class="side-eyebrow">BACKEND STATUS</p>', unsafe_allow_html=True)
            ready = any(self.state.configured_providers().values())
            status_html = '<span class="live-dot"></span> Pipeline ready' if ready else "○ &nbsp; Add keys to .env"
            st.markdown(f'<div class="side-status">{status_html}</div>', unsafe_allow_html=True)
            st.divider()
            st.markdown('<p class="side-eyebrow">INVESTIGATIONS</p>', unsafe_allow_html=True)
            if st.button("＋  New chat", type="primary", width="stretch", key="new_chat_button"):
                self.state.new_conversation()
                st.switch_page(self.chat_page)

            st.markdown('<div class="history-list">', unsafe_allow_html=True)
            for cid, conv in reversed(list(self.state.conversations.items())):
                if st.button(
                    self.state.short_label(conv["title"]),
                    key=f"history_{cid}",
                    type="primary" if cid == self.state.active_id else "secondary",
                    width="stretch",
                ):
                    self.state.active_id = cid
                    st.switch_page(self.chat_page)
            if not self.state.conversations:
                st.caption("Your investigations will appear here.")
            st.markdown("</div>", unsafe_allow_html=True)

        st.markdown(
            f'<div class="topline"><div class="brand-lockup">{self.LOGO_SVG}'
            'LOGI<span class="brand-q">Q</span></div>'
            '<div class="topline-note">Computational skeptic · Physics & Engineering</div></div>',
            unsafe_allow_html=True,
        )

    def run(self) -> None:
        st.set_page_config(
            page_title="Figure out Web UI",
            page_icon=self.icon,
            layout="wide",
            initial_sidebar_state="expanded",
        )
        st.markdown(f"<style>{_load_css(str(self.app_dir / 'ui' / 'styles.css'))}</style>", unsafe_allow_html=True)

        self.home_page = st.Page(self.render_home, title="Home", icon=":material/home:", url_path="home", default=True)
        self.chat_page = st.Page(self.render_chat, title="Chat", icon=":material/chat:", url_path="chat")
        self.settings_page = st.Page(self.render_settings, title="Settings", icon=":material/settings:", url_path="settings")

        current_page = st.navigation([self.home_page, self.chat_page, self.settings_page], position="top")
        self._render_chrome()
        current_page.run()