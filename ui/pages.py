# ui/pages.py
from __future__ import annotations

import html
import json
import logging
from pathlib import Path
import streamlit as st
import copy, threading

from Agent.main import Orchestrator
from ui.renderer import ArtifactRenderer
from ui.state import BackgroundJob, SessionStateManager


@st.cache_data
def _load_css(css_path: str) -> str:
    return Path(css_path).read_text(encoding="utf-8")
# Add `import copy`, `import threading` at top of ui/pages.py

@st.fragment(run_every=1.0)
def _render_live_job(state: SessionStateManager, cid: str) -> None:
    """Safely polls background thread logs on Streamlit's main thread without blocking other pages."""
    job = state.jobs.get(cid)
    if not job:
        return

    with job.lock:
        done = job.done
        stage = job.stage_label
        logs = list(job.logs[-10:])

    if done:
        state.reap_completed_jobs()
        st.rerun(scope="app")
        return

    with st.status(stage, expanded=True):
        st.markdown(
            '<div class="thinking-row"><div class="thinking-dots"><i></i><i></i><i></i></div>'
            '<div style="color:#9da497;font-size:.8rem;">Running in background — feel free to browse past chats</div></div>',
            unsafe_allow_html=True,
        )
        if logs:
            st.code("\n".join(logs), language="text")

class _ThreadLogHandler(logging.Handler):
    """Captures logs ONLY from the owning worker thread into a thread-safe BackgroundJob."""

    def __init__(self, job: BackgroundJob, thread_id: int) -> None:
        super().__init__(level=logging.INFO)
        self.job = job
        self.thread_id = thread_id

    def emit(self, record: logging.LogRecord) -> None:
        if record.thread != self.thread_id:
            return
        msg = record.getMessage()
        with self.job.lock:
            self.job.logs.append(f"[{record.levelname}] {msg}")
            if msg.startswith(("1.", "2.", "3.", "4.", "5.", "Resuming", "[Fallback")):
                self.job.stage_label = f"LOGIQ · {msg}"



class FigureOutApp:
    """Class-based Streamlit UI wired directly to the Orchestrator backend."""

    MODEL_OPTIONS: dict[str, str | None] = {
        "Auto (Default Tiered Fallback Route)": None,
        "Gemini 4 Hydrogen": "gemini:gemini-4-hydrogen",
        "Gemini 3.8 Flash": "gemini:gemini-3.8-flash",
        "Gemini 3.6 Flash": "gemini:gemini-3.6-flash",
        "Gemini 3.5 Flash-Lite": "gemini:gemini-3.5-flash-lite",
        "Groq (gpt-oss-120b)": "groq:openai/gpt-oss-120b",
        "Groq (Llama 3.3 70B)": "groq:llama-3.3-70b-versatile",
        "OpenRouter (Free Auto)": "openrouter:openrouter/free",
    }

    EXAMPLE_PROMPTS = [
        ("Projectile + Wind", "At what headwind speed does a 30-degree launch angle beat 45 degrees for a 0.5 kg projectile at 25 m/s?"),
        ("Ionic Thruster (45 kV)", "Investigate if raising voltage to 45 kV across a 12 mm air gap with a converging shroud improves ionic thruster thrust-to-power. Suggest a safer geometry."),
        ("BS Check: Car Turbine", "If I mount a wind turbine on an electric car driving at 100 km/h in still air, how much net power can it harvest?"),
    ]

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
        self.state = SessionStateManager(history_dir=app_dir / "History", env_path=app_dir / ".env")

    def render_home(self) -> None:
        st.markdown(
            '<section class="hero"><div class="hero-overline"><span class="live-dot"></span> '
            'COMPUTATIONAL SKEPTIC ENGINE</div>'
            '<h1>Big questions,<br><em>verified in code.</em></h1>'
            '<p class="hero-copy">State a physics or engineering hypothesis. LOGIQ derives the math, '
            'tests materials and hidden limits in a Python sandbox, optimizes geometry, and surfaces what still needs a lab.</p></section>',
            unsafe_allow_html=True,
        )
        st.markdown(
            '<div class="section-heading"><div class="section-label">Quick-start benchmarks</div>'
            '<div class="section-hint">Or enter your own below</div></div>',
            unsafe_allow_html=True,
        )
        cols = st.columns(len(self.EXAMPLE_PROMPTS))
        for col, (label, sample) in zip(cols, self.EXAMPLE_PROMPTS):
            with col:
                if st.button(label, width="stretch", type="secondary"):
                    self.state.new_conversation(sample)
                    st.switch_page(self.chat_page)

        if question := st.chat_input("Type a physics or engineering hypothesis…"):
            self.state.new_conversation(question)
            st.switch_page(self.chat_page)

    @staticmethod
    def _worker(job: BackgroundJob, prompt: str, model_name: str | None, engine_cfg: dict, resume_file: str | None) -> None:
        orchestrator = Orchestrator(model_name=model_name, config=engine_cfg)
        handler = _ThreadLogHandler(job, threading.get_ident())
        orchestrator.logger.addHandler(handler)
        try:
            artifact = orchestrator.solve(prompt=prompt, resume_file=resume_file)
            with job.lock:
                job.artifact = artifact
                job.done = True
        except Exception as exc:
            with job.lock:
                job.error = str(exc)[:400]
                job.done = True
        finally:
            orchestrator.logger.removeHandler(handler)

    def _start_background_job(self, cid: str, resume_file: str | None = None, target_idx: int | None = None) -> None:
        if cid in self.state.jobs:
            return
        messages = self.state.conversations[cid]["messages"]

        if resume_file and target_idx is not None:
            idx = target_idx
            is_resume = True
        else:
            idx = next((i for i, m in enumerate(messages) if m.get("role") == "user" and m.get("status") == "pending"), -1)
            if idx == -1:
                return
            is_resume = False

        msg = messages[idx]
        if not any(self.state.configured_providers().values()):
            msg["status"] = "error"
            msg["error"] = "No API keys configured. Add at least one key in Settings → API Keys."
            return

        msg["status"] = "running"
        prompt = "" if is_resume else self.state.build_contextual_prompt(cid, idx)
        job = BackgroundJob(cid=cid, msg_idx=idx, is_resume=is_resume)
        self.state.jobs[cid] = job

        # Snapshot config so changing Settings mid-run won't mutate an active thread
        cfg_snapshot = copy.deepcopy(self.state.engine_config)
        t = threading.Thread(
            target=self._worker,
            args=(job, prompt, self.state.selected_model, cfg_snapshot, resume_file),
            daemon=True,
        )
        t.start()

    def render_chat(self) -> None:
        cid, conv = self.state.get_active_conversation()
        st.markdown(
            '<div class="hero-overline"><span class="live-dot"></span> INVESTIGATION WORKSPACE</div>'
            f'<h1 style="font-size:clamp(1.7rem,3.6vw,2.5rem);letter-spacing:-.04em;margin-bottom:1rem">'
            f'{html.escape(conv["title"])}</h1>',
            unsafe_allow_html=True,
        )
        self._start_background_job(cid)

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
                    artifact = msg.get("artifact", {})
                    resume_key = None if cid in self.state.jobs else f"resume_{cid}_{idx}"
                    if ArtifactRenderer.render(artifact, on_resume_key=resume_key):
                        self._start_background_job(cid, resume_file=artifact.get("history_file"), target_idx=idx - 1)
                        st.rerun()

        if cid in self.state.jobs:
            _render_live_job(self.state, cid)

        is_running = cid in self.state.jobs
        if follow_up := st.chat_input(
            "Investigation running… (you can switch chats or wait)" if is_running else "Test a variation or enter a new hypothesis…",
            disabled=is_running,
        ):
            self.state.add_user_message(cid, follow_up)
            st.rerun()
    
    def render_settings(self) -> None:
        st.markdown(
            '<div class="hero-overline"><span class="live-dot"></span> ENGINE CONFIGURATION</div>'
            '<h1 style="font-size:clamp(2rem,4.5vw,3.1rem);letter-spacing:-.05em;margin-bottom:.4rem">Settings</h1>'
            '<p class="hero-copy" style="margin-bottom:1.4rem">Configure model tiers, API key pools, and sandbox resource limits without touching source files.</p>',
            unsafe_allow_html=True,
        )

        tab_routing, tab_keys, tab_sandbox = st.tabs(
            ["Models & Thinking", "API Keys & Telemetry", "Sandbox & Pipeline"]
        )
        cfg = self.state.engine_config

        # --- TAB 1: MODEL ROUTING & TIER TIMEOUTS ---
        with tab_routing:
            labels = list(self.MODEL_OPTIONS)
            values = list(self.MODEL_OPTIONS.values())
            current_idx = values.index(self.state.selected_model) if self.state.selected_model in values else 0
            choice = st.selectbox("Model routing mode", labels, index=current_idx)
            self.state.selected_model = self.MODEL_OPTIONS[choice]
            cfg["use_search"] = st.toggle("Enable Web Search Grounding (Google Search / ddgs fallback)", value=cfg["use_search"])

            st.divider()
            st.caption("Per-Tier Timeout & Thinking Effort (applies in Auto Fallback mode)")
            c1, c2, c3 = st.columns(3)
            for col, tier_name, title in (
                (c1, "heavy", "Heavy (Reason + Falsify)"),
                (c2, "coding", "Coding (Initial Solver)"),
                (c3, "fast", "Fast (Repairs + Report)"),
            ):
                with col:
                    with st.container(border=True):
                        st.markdown(f"**{title}**")
                        t_cfg = cfg["tier_overrides"][tier_name]
                        t_cfg["timeout"] = st.slider("Timeout (sec)", 5, 90, int(t_cfg["timeout"]), key=f"to_{tier_name}")
                        levels = ["low", "medium", "high"]
                        t_cfg["thinking"] = st.selectbox(
                            "Thinking effort", levels, index=levels.index(t_cfg["thinking"]), key=f"th_{tier_name}"
                        )

        # --- TAB 2: API KEY MANAGEMENT & TELEMETRY ---
        with tab_keys:
            counts = self.state.configured_providers()
            cols = st.columns(len(counts))
            for col, (name, count) in zip(cols, counts.items()):
                with col:
                    if count:
                        st.success(f"{name}: {count} key(s) active")
                    else:
                        st.warning(f"{name}: No keys loaded")

            persist_env = st.checkbox("Also save changes to local .env file", value=False)
            for name, prefix in self.state.PROVIDER_ENV_MAP.items():
                current_keys = self.state.get_provider_keys(prefix)
                masked = ", ".join(self.state.mask_key(k) for k in current_keys) or "None"
                with st.expander(f"{name} Keys ({len(current_keys)} loaded: {masked})"):
                    raw_val = st.text_input(
                        f"Paste {name} key(s) — comma-separated for multi-key rotation",
                        type="password",
                        key=f"input_{prefix}",
                        placeholder="key1, key2 (leave empty to clear)",
                    )
                    b1, b2 = st.columns(2)
                    with b1:
                        if st.button(f"Apply {name} Keys", key=f"save_{prefix}", type="primary", width="stretch"):
                            n = self.state.set_provider_keys(prefix, raw_val, persist_env=persist_env)
                            st.toast(f"Updated {name}: {n} active key(s).")
                            st.rerun()
                    with b2:
                        if st.button(f"Clear {name} Keys", key=f"clear_{prefix}", width="stretch"):
                            self.state.set_provider_keys(prefix, "", persist_env=persist_env)
                            st.toast(f"Cleared {name} keys.")
                            st.rerun()

            tel_path = self.app_dir / "Logs" / "key_telemetry.json"
            with st.expander("Live Key Telemetry (Tokens, Latency, 429s)"):
                if tel_path.exists():
                    st.json(json.loads(tel_path.read_text(encoding="utf-8")))
                else:
                    st.caption("No telemetry recorded yet. Run an investigation first.")

        # --- TAB 3: SANDBOX & PIPELINE CAPS ---
        with tab_sandbox:
            c1, c2 = st.columns(2)
            with c1:
                cfg["sandbox_memory_mb"] = st.slider("Sandbox Max RAM (MB)", 128, 2048, int(cfg["sandbox_memory_mb"]), step=64)
                cfg["sandbox_timeout"] = st.slider("Sandbox Execution Timeout (sec)", 5, 90, int(cfg["sandbox_timeout"]), step=5)
                cfg["sandbox_keep_files"] = st.slider("Max Retained Sandbox Scripts", 5, 100, int(cfg["sandbox_keep_files"]), step=5)
            with c2:
                cfg["max_coder_attempts"] = st.slider("Max Coder Self-Repair Retries", 1, 5, int(cfg["max_coder_attempts"]))
                cfg["max_falsifier_attempts"] = st.slider("Max Falsifier Retries", 1, 5, int(cfg["max_falsifier_attempts"]))
                cfg["enable_falsifier"] = st.toggle("Run Adversarial Falsifier & Shape Optimizer", value=cfg["enable_falsifier"])
                cfg["enable_repair_gate"] = st.toggle("Auto-Repair Solver if Physics Invariants Fail", value=cfg["enable_repair_gate"])

            if st.button("Reset Engine Settings to Defaults"):
                self.state.reset_engine_config()
                st.rerun()

    def _render_sidebar(self) -> None:
        with st.sidebar:
            st.markdown(f'<div class="side-brand">{self.LOGO_SVG}LOGI<strong>Q</strong></div>', unsafe_allow_html=True)
            st.markdown('<p class="side-eyebrow">BACKEND STATUS</p>', unsafe_allow_html=True)
            total_keys = sum(self.state.configured_providers().values())
            status_html = (
                f'<span class="live-dot"></span> Ready ({total_keys} API key(s))'
                if total_keys else "○ &nbsp; Add keys in Settings"
            )
            st.markdown(f'<div class="side-status">{status_html}</div>', unsafe_allow_html=True)
            st.divider()

            st.markdown('<p class="side-eyebrow">INVESTIGATIONS</p>', unsafe_allow_html=True)
            if st.button("＋  New investigation", type="primary", width="stretch", key="new_chat_button"):
                self.state.new_conversation()
                st.switch_page(self.chat_page)

            # Only show initialized conversations (or the single active draft)
            st.markdown('<div class="history-list">', unsafe_allow_html=True)
            visible = [(cid, conv)
                       for cid, conv in reversed(list(self.state.conversations.items()))
                       if conv.get("messages") or conv.get("history_file") or cid == self.state.active_id
                       ]
            for cid, conv in visible:
                prefix = "⏳ " if cid in self.state.jobs else ""
                if st.button(
                    prefix + self.state.short_label(conv["title"]),
                    key=f"history_{cid}",
                    type="primary" if cid == self.state.active_id else "secondary",
                    width="stretch"):
                    self.state.active_id = cid
                    st.switch_page(self.chat_page)
            if not visible:
                st.caption("Your investigations will appear here.")
            st.markdown("</div>", unsafe_allow_html=True)

    def run(self) -> None:
        st.set_page_config(
            page_title="Figure out · LOGIQ",
            page_icon=self.icon,
            layout="wide",
            initial_sidebar_state="expanded",)
        self.state.reap_completed_jobs()
        st.markdown(f"<style>{_load_css(str(self.app_dir / 'ui' / 'styles.css'))}</style>", unsafe_allow_html=True)

        self.home_page = st.Page(self.render_home, title="Home", icon=":material/home:", url_path="home", default=True)
        self.chat_page = st.Page(self.render_chat, title="Chat", icon=":material/chat:", url_path="chat")
        self.settings_page = st.Page(self.render_settings, title="Settings", icon=":material/settings:", url_path="settings")

        current_page = st.navigation([self.home_page, self.chat_page, self.settings_page], position="top")
        self._render_sidebar()
        current_page.run()

