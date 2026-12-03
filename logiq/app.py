"""LOGIQ — a session-based learning studio for maths, physics, and chemistry."""

from __future__ import annotations

import html
import os
from pathlib import Path
from typing import Any
from uuid import uuid4

import streamlit as st

from agent import draft_blueprint, route_task, solve_with_blueprint
from graphing import GRAPH_FUNCTIONS, build_expression_graph, build_graph_data


APP_DIR = Path(__file__).resolve().parent
st.set_page_config(
    page_title="LOGIQ | Learn the thinking",
    page_icon=str(APP_DIR / "assets" / "favicon.png"),
    layout="wide",
    initial_sidebar_state="expanded",
    menu_items={"About": "LOGIQ helps you work through maths, physics, and chemistry problems, one clear step at a time."},
)

st.markdown(
    """
    <style>
    :root { --ink:#f4f5ef; --muted:#a3a79d; --subtle:#777d73; --lime:#c9f36b; --panel:#1b1e1a; --line:rgba(236,242,224,.09); }
    html { scroll-behavior:smooth; }
    .stApp { color:var(--ink); background:radial-gradient(ellipse at 71% 1%,rgba(201,243,107,.075),transparent 26rem),#151714; font-family:Inter,ui-sans-serif,system-ui,-apple-system,"Segoe UI",sans-serif; }
    [data-testid="stHeader"] { background:rgba(21,23,20,.72); }
    .block-container { max-width:1180px; padding-top:1.55rem; padding-bottom:4rem; }
    [data-testid="stSidebar"] { background:#171916; border-right:1px solid var(--line); }
    [data-testid="stSidebar"]>div:first-child { padding-top:1.2rem; }
    [data-testid="stSidebar"] [data-testid="stMarkdownContainer"] p,[data-testid="stSidebar"] [data-testid="stCaptionContainer"] { color:var(--muted); }
    [data-testid="stSidebar"] hr { border-color:var(--line); margin:1.15rem 0; }
    [data-testid="stNavigation"] { background:#151714; }
    .topline,.brand-lockup,.hero-overline,.hero-meta,.section-heading,.section-label,.answer-heading,.side-status,.footer-note { display:flex; align-items:center; }
    .topline { justify-content:space-between; border-bottom:1px solid var(--line); padding:.1rem 0 1rem; margin-bottom:1rem; }
    .brand-lockup { gap:.62rem; color:var(--ink); font-size:1rem; font-weight:750; letter-spacing:.14em; }
    .brand-lockup .brand-q,.side-brand strong { color:var(--lime); }
    .brand-mark { display:inline-block; width:31px; height:31px; overflow:hidden; border-radius:10px; box-shadow:0 0 22px rgba(201,243,107,.12); vertical-align:middle; }
    .brand-mark svg { display:block; width:100%; height:100%; }
    .topline-note { color:var(--subtle); font-size:.68rem; letter-spacing:.16em; text-transform:uppercase; }
    .hero { padding:3.15rem 0 2rem; animation:rise-in .55s ease both; }
    .hero-overline { gap:.55rem; margin-bottom:1.1rem; color:var(--lime); font-size:.67rem; font-weight:700; letter-spacing:.16em; text-transform:uppercase; }
    .live-dot { display:inline-block; width:7px; height:7px; border-radius:50%; background:var(--lime); box-shadow:0 0 13px rgba(201,243,107,.65); animation:breathe 2.8s ease-in-out infinite; }
    .hero h1 { max-width:760px; margin:0; color:var(--ink); font-size:clamp(2.6rem,6vw,4.65rem); font-weight:570; letter-spacing:-.065em; line-height:.99; }
    .hero h1 em { color:var(--lime); font-style:normal; }
    .hero-copy { max-width:650px; margin:1.2rem 0 0; color:#b0b4aa; font-size:1.02rem; line-height:1.75; }
    .hero-meta { flex-wrap:wrap; gap:.55rem; margin-top:1.45rem; }
    .hero-meta span { padding:.4rem .63rem; border:1px solid var(--line); border-radius:999px; color:#b8bcb2; font-size:.6rem; font-weight:650; letter-spacing:.11em; }
    .hero-meta .meta-accent { border-color:rgba(201,243,107,.25); color:var(--lime); background:rgba(201,243,107,.055); }
    .section-heading { justify-content:space-between; gap:1rem; margin:1.4rem 0 .75rem; }
    .section-label { gap:.55rem; color:#e6e9e0; font-size:.75rem; font-weight:720; letter-spacing:.11em; text-transform:uppercase; }
    .section-label::before { content:""; width:17px; height:1px; background:var(--lime); }
    .section-hint { color:var(--subtle); font-size:.72rem; }
    [data-testid="stTextArea"] label,[data-testid="stTextInput"] label,[data-testid="stSelectbox"] label,[data-testid="stSlider"] label { color:#aeb3a8 !important; font-size:.73rem !important; }
    [data-testid="stTextArea"] textarea,[data-testid="stTextInput"] input { border:1px solid rgba(236,242,224,.12); border-radius:13px; background:#1b1e1a; color:var(--ink); line-height:1.65; transition:border-color .2s,box-shadow .2s,background .2s; }
    [data-testid="stTextArea"] textarea:focus,[data-testid="stTextInput"] input:focus { border-color:rgba(201,243,107,.68); background:#1d201c; box-shadow:0 0 0 3px rgba(201,243,107,.09); }
    [data-testid="stTextArea"] textarea::placeholder,[data-testid="stTextInput"] input::placeholder { color:#71776e; }
    [data-testid="stSelectbox"] [data-baseweb="select"]>div { border-color:rgba(236,242,224,.12); border-radius:10px; background:#1b1e1a; }
    div[data-testid="stButton"] button,div[data-testid="stFormSubmitButton"] button { min-height:2.65rem; border-radius:10px; font-weight:680; transition:transform .18s,box-shadow .18s,border-color .18s,background .18s; }
    div[data-testid="stButton"] button:hover,div[data-testid="stFormSubmitButton"] button:hover { transform:translateY(-1px); }
    div[data-testid="stButton"] button[kind="primary"],div[data-testid="stFormSubmitButton"] button[kind="primary"] { border:1px solid var(--lime); background:var(--lime); color:#161912; box-shadow:0 8px 28px rgba(201,243,107,.13); }
    div[data-testid="stButton"] button[kind="primary"]:hover,div[data-testid="stFormSubmitButton"] button[kind="primary"]:hover { background:#d4fa83; box-shadow:0 11px 34px rgba(201,243,107,.2); }
    div[data-testid="stButton"] button[kind="secondary"] { border:1px solid var(--line); background:rgba(255,255,255,.025); color:#dfe2d9; }
    div[data-testid="stButton"] button[kind="secondary"]:hover { border-color:rgba(201,243,107,.4); background:rgba(201,243,107,.055); }
    [data-testid="stVerticalBlockBorderWrapper"] { border-color:var(--line) !important; border-radius:14px !important; background:linear-gradient(145deg,rgba(31,34,29,.76),rgba(24,26,23,.86)); }
    .answer-heading { justify-content:space-between; align-items:end; margin-bottom:1rem; }
    .answer-kicker,.inside-label { margin:0 0 .55rem; color:var(--lime); font-size:.64rem; font-weight:730; letter-spacing:.15em; text-transform:uppercase; }
    .answer-title { margin:0; color:var(--ink); font-size:1.15rem; font-weight:650; }
    .summary-copy { color:#d4d8cd; font-size:.94rem; line-height:1.7; }
    .step-number { display:inline-flex; width:28px; height:28px; align-items:center; justify-content:center; border:1px solid rgba(201,243,107,.25); border-radius:50%; background:rgba(201,243,107,.06); color:var(--lime); font-size:.65rem; font-weight:750; }
    .step-title { margin:.08rem 0 .3rem; color:#f0f2eb; font-size:.92rem; font-weight:690; }
    .step-copy { color:#b7bcb1; font-size:.88rem; line-height:1.7; }
    .final-answer-box { padding:.9rem 1rem; border:1px solid rgba(201,243,107,.22); border-radius:12px; background:linear-gradient(110deg,rgba(201,243,107,.09),rgba(201,243,107,.025)); }
    .final-answer-box p { margin:0; color:#f4f6ee; font-size:1rem; line-height:1.65; }
    .concept-title { color:var(--lime); font-size:.86rem; font-weight:720; }
    .concept-copy,.check-copy { margin-top:.35rem; color:#aeb3a8; font-size:.81rem; line-height:1.6; }
    .side-brand { display:flex; align-items:center; gap:.6rem; margin:0 0 1.1rem; color:var(--ink); font-size:.92rem; font-weight:760; letter-spacing:.14em; }
    .side-eyebrow { margin:0 0 .55rem; color:#8b9186; font-size:.62rem; font-weight:720; letter-spacing:.16em; text-transform:uppercase; }
    .side-status { gap:.45rem; margin:.3rem 0 .2rem; color:#a9afa2; font-size:.68rem; }
    .side-status .live-dot { width:6px; height:6px; }
    .history-list div[data-testid="stButton"] button { min-height:2.25rem; padding:.25rem .5rem; font-size:.72rem; text-align:left; }
    .thinking-row { display:flex; align-items:center; gap:.9rem; padding:.5rem .1rem .75rem; color:#dce1d4; }
    .thinking-dots { display:flex; gap:5px; align-items:center; }
    .thinking-dots i { display:block; width:7px; height:7px; border-radius:50%; background:var(--lime); animation:think-bounce 1s ease-in-out infinite; }
    .thinking-dots i:nth-child(2) { animation-delay:.14s; }
    .thinking-dots i:nth-child(3) { animation-delay:.28s; }
    .thinking-copy { color:#9da497; font-size:.78rem; line-height:1.55; }
    .footer-note { justify-content:center; gap:.4rem; margin-top:3rem; color:#687065; font-size:.65rem; letter-spacing:.06em; }
    .footer-note span { color:var(--lime); }
    @keyframes rise-in { from { opacity:0; transform:translateY(10px); } to { opacity:1; transform:translateY(0); } }
    @keyframes breathe { 0%,100% { opacity:.68; } 50% { opacity:1; } }
    @keyframes think-bounce { 0%,60%,100% { transform:translateY(0); opacity:.55; } 30% { transform:translateY(-5px); opacity:1; } }
    @media(max-width:720px) { .block-container{padding-top:1rem}.hero{padding-top:2.5rem}.topline-note{display:none}.hero-copy{font-size:.94rem} }
    @media(prefers-reduced-motion:reduce) { *,*::before,*::after { scroll-behavior:auto !important; animation-duration:.01ms !important; animation-iteration-count:1 !important; transition-duration:.01ms !important; } }
    </style>
    """,
    unsafe_allow_html=True,
)


def _get_api_key() -> str:
    key = st.session_state.get("gemini_api_key", "").strip()
    if key:
        return key
    env_key = os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY")
    if env_key:
        return env_key.strip()
    try:
        return str(st.secrets.get("GEMINI_API_KEY", "")).strip()
    except Exception:
        return ""


def _short_label(text: str, limit: int = 34) -> str:
    return text if len(text) <= limit else text[: limit - 1].rstrip() + "…"


def _new_conversation(first_message: str = "") -> str:
    conversation_id = uuid4().hex
    title = _short_label(first_message.strip(), 38) if first_message.strip() else "New chat"
    messages: list[dict[str, Any]] = []
    if first_message.strip():
        messages.append({"role": "user", "content": first_message.strip(), "status": "pending"})
    st.session_state["conversations"][conversation_id] = {"title": title, "messages": messages}
    st.session_state["active_conversation_id"] = conversation_id
    st.session_state["chat_drafts"][conversation_id] = ""
    return conversation_id


def _save_home_draft() -> None:
    st.session_state["home_question"] = st.session_state.get("_home_question_widget", "")


def _save_chat_draft(conversation_id: str, widget_key: str) -> None:
    st.session_state["chat_drafts"][conversation_id] = st.session_state.get(widget_key, "")


def _queue_chat_message(conversation_id: str, widget_key: str) -> None:
    question = st.session_state.get(widget_key, "").strip()
    if not question:
        return
    conversation = st.session_state["conversations"].get(conversation_id)
    if not conversation:
        return
    conversation["messages"].append({"role": "user", "content": question, "status": "pending"})
    if conversation["title"] == "New chat":
        conversation["title"] = _short_label(question, 38)
    st.session_state["chat_drafts"][conversation_id] = ""
    st.session_state[widget_key] = ""


def _retry_message(conversation_id: str, message_index: int) -> None:
    message = st.session_state["conversations"][conversation_id]["messages"][message_index]
    message["status"] = "approved" if message.get("blueprint_approved") else "pending"
    message.pop("error", None)


def _approve_blueprint(conversation_id: str, message_index: int) -> None:
    message = st.session_state["conversations"][conversation_id]["messages"][message_index]
    message["blueprint_approved"] = True
    message["status"] = "approved"


def _reject_blueprint(conversation_id: str, message_index: int) -> None:
    message = st.session_state["conversations"][conversation_id]["messages"][message_index]
    message["status"] = "cancelled"


def _record_telemetry(metrics: dict[str, Any]) -> None:
    records = st.session_state.setdefault("telemetry", [])
    records.append(metrics)
    del records[:-100]


def _render_telemetry(metrics_list: list[dict[str, Any]]) -> None:
    if not metrics_list:
        return
    with st.expander("Request telemetry", expanded=False):
        for metrics in metrics_list:
            token_text = (
                f"{metrics.get('input_tokens') if metrics.get('input_tokens') is not None else '—'} in · "
                f"{metrics.get('output_tokens') if metrics.get('output_tokens') is not None else '—'} out · "
                f"{metrics.get('total_tokens') if metrics.get('total_tokens') is not None else '—'} total"
            )
            st.caption(
                f"{metrics.get('stage', 'request').title()} · {metrics.get('tier', 'standard')} tier · "
                f"{metrics.get('model', 'model')} · {metrics.get('latency_ms', '—')} ms · {token_text} tokens"
            )


def _save_api_key() -> None:
    candidate = st.session_state.get("_gemini_api_key_draft", "").strip()
    if candidate:
        st.session_state["gemini_api_key"] = candidate
        st.session_state["settings_notice"] = "Gemini key saved for this app session only."
        st.session_state["_gemini_api_key_draft"] = ""
    else:
        st.session_state["settings_notice"] = "Paste a Gemini API key before saving."


def _clear_api_key() -> None:
    st.session_state.pop("gemini_api_key", None)
    st.session_state["_gemini_api_key_draft"] = ""
    st.session_state["settings_notice"] = "The session key was removed."


def _render_solution(solution: dict[str, Any]) -> None:
    st.markdown('<p class="answer-kicker">WORKED THROUGH</p>', unsafe_allow_html=True)
    with st.container(border=True):
        st.markdown('<p class="inside-label">THE CORE IDEA</p>', unsafe_allow_html=True)
        st.markdown(f'<div class="summary-copy">{html.escape(str(solution.get("summary", "")))}</div>', unsafe_allow_html=True)

    steps = solution.get("solution_steps", [])
    if steps:
        st.markdown('<div style="height:.6rem"></div>', unsafe_allow_html=True)
        st.markdown('<p class="inside-label">STEP BY STEP</p>', unsafe_allow_html=True)
    for index, step in enumerate(steps, start=1):
        if not isinstance(step, dict):
            continue
        number, content = st.columns([0.075, 0.925], vertical_alignment="top")
        with number:
            st.markdown(f'<div class="step-number">{index:02d}</div>', unsafe_allow_html=True)
        with content:
            st.markdown(f'<div class="step-title">{html.escape(str(step.get("title", "Work it through")))}</div>', unsafe_allow_html=True)
            st.markdown(f'<div class="step-copy">{html.escape(str(step.get("reasoning", "")))}</div>', unsafe_allow_html=True)
            if str(step.get("equation", "")).strip():
                st.latex(str(step["equation"]).strip())

    with st.container(border=True):
        st.markdown('<p class="inside-label">FINAL ANSWER</p>', unsafe_allow_html=True)
        st.markdown(f'<div class="final-answer-box"><p>{html.escape(str(solution.get("final_answer", "")))}</p></div>', unsafe_allow_html=True)

    for title, key, text_key in (
        ("KEY CONCEPTS", "key_concepts", "explanation"),
        ("TAKE THE IDEA FURTHER", "related_concepts", "connection"),
    ):
        items = [item for item in solution.get(key, []) if isinstance(item, dict)]
        if not items:
            continue
        st.markdown('<div style="height:.55rem"></div>', unsafe_allow_html=True)
        st.markdown(f'<p class="inside-label">{title}</p>', unsafe_allow_html=True)
        columns = st.columns(2, gap="small")
        for index, item in enumerate(items):
            with columns[index % 2]:
                with st.container(border=True):
                    st.markdown(f'<div class="concept-title">{html.escape(str(item.get("name", "Concept")))}</div>', unsafe_allow_html=True)
                    st.markdown(f'<div class="concept-copy">{html.escape(str(item.get(text_key, "")))}</div>', unsafe_allow_html=True)
    check = str(solution.get("check", "")).strip()
    if check:
        st.markdown('<div style="height:.4rem"></div>', unsafe_allow_html=True)
        with st.container(border=True):
            st.markdown('<p class="inside-label">QUICK CHECK</p>', unsafe_allow_html=True)
            st.markdown(f'<div class="check-copy">{html.escape(check)}</div>', unsafe_allow_html=True)


def _complete_pending_message(conversation_id: str) -> None:
    conversation = st.session_state["conversations"][conversation_id]
    messages = conversation["messages"]
    while True:
        pending_index = next(
            (
                index
                for index, message in enumerate(messages)
                if message.get("role") == "user" and message.get("status") in {"pending", "approved"}
            ),
            None,
        )
        if pending_index is None:
            return
        api_key = _get_api_key()
        if not api_key:
            return
        pending = messages[pending_index]
        status = None
        try:
            if pending.get("status") == "pending":
                with st.status("LOGIQ is preparing a plan…", expanded=True) as status:
                    st.markdown(
                        '<div class="thinking-row"><div class="thinking-dots"><i></i><i></i><i></i></div>'
                        '<div class="thinking-copy">Breaking the question into a few steps for you to review.</div></div>',
                        unsafe_allow_html=True,
                    )
                    blueprint, metrics, route = draft_blueprint(
                        pending["content"], api_key, messages[:pending_index]
                    )
                    status.update(label="Plan ready for your review", state="complete", expanded=False)
                pending["blueprint"] = blueprint
                pending["route"] = route
                pending["telemetry"] = [metrics]
                pending["status"] = "awaiting_approval"
                _record_telemetry(metrics)
                return

            route = pending.get("route") or route_task(pending["content"])
            with st.status("LOGIQ is working through the approved plan…", expanded=True) as status:
                st.markdown(
                    '<div class="thinking-row"><div class="thinking-dots"><i></i><i></i><i></i></div>'
                    '<div class="thinking-copy">Solving the question and checking the result.</div></div>',
                    unsafe_allow_html=True,
                )
                solution, metrics = solve_with_blueprint(
                    pending["content"], pending["blueprint"], api_key, messages[:pending_index], route
                )
                status.update(label="Solution ready", state="complete", expanded=False)
            pending["status"] = "answered"
            pending.setdefault("telemetry", []).append(metrics)
            _record_telemetry(metrics)
            messages.insert(
                pending_index + 1,
                {
                    "role": "assistant",
                    "solution": solution,
                    "telemetry": list(pending.get("telemetry", [])),
                    "route": route,
                },
            )
        except Exception as exc:
            if status is not None:
                status.update(label="LOGIQ couldn’t finish this step", state="error", expanded=False)
            pending["status"] = "error"
            # Never display raw SDK exceptions: they may contain request or credential details.
            pending["error"] = type(exc).__name__
            return


def render_home_page() -> None:
    st.markdown(
        '<section class="hero"><div class="hero-overline"><span class="live-dot"></span> YOUR SCIENCE + MATH THINKING PARTNER</div>'
        '<h1>Big questions,<br><em>clear thinking.</em></h1>'
        '<p class="hero-copy">Bring the problem you’re stuck on. LOGIQ will work it through with you, explain the ideas behind it, and point you toward what to explore next.</p></section>',
        unsafe_allow_html=True,
    )
    st.markdown('<div class="section-heading"><div class="section-label">Start with a question</div><div class="section-hint">Your solution will open in Chat.</div></div>', unsafe_allow_html=True)
    st.caption("Press Enter to open your question in Chat.")
    if "home_question_input" not in st.session_state and st.session_state.get("home_question"):
        st.session_state["home_question_input"] = st.session_state["home_question"]
    question = st.chat_input(
        "Type a maths, physics, or chemistry problem…",
        key="home_question_input",
    )
    if question and question.strip():
        question = question.strip()
        st.session_state["home_question"] = question
        _new_conversation(question)
        st.switch_page(_chat_page)


def render_chat_page() -> None:
    conversation_id = st.session_state.get("active_conversation_id")
    if not conversation_id or conversation_id not in st.session_state["conversations"]:
        conversation_id = _new_conversation()
    conversation = st.session_state["conversations"][conversation_id]
    st.markdown(
        '<div class="hero-overline"><span class="live-dot"></span> LOGIQ CHAT</div>'
        f'<h1 style="font-size:clamp(1.8rem,4vw,2.8rem);letter-spacing:-.045em">{html.escape(conversation["title"])}</h1>',
        unsafe_allow_html=True,
    )
    st.markdown('<p class="hero-copy" style="margin-top:.55rem">Ask a follow-up, challenge a step, or try another problem in this conversation.</p>', unsafe_allow_html=True)

    _complete_pending_message(conversation_id)
    for index, message in enumerate(conversation["messages"]):
        if message.get("role") == "user":
            with st.chat_message("user"):
                st.markdown(message.get("content", ""))
            if message.get("status") == "pending":
                if not _get_api_key():
                    st.warning("Add your Gemini key in Settings to get a plan.")
                else:
                    st.info("LOGIQ is preparing a plan. If this remains visible, use Retry.")
                    if st.button("Retry plan", key=f"retry_pending_{conversation_id}_{index}"):
                        _retry_message(conversation_id, index)
                        st.rerun()
            elif message.get("status") == "awaiting_approval":
                blueprint = message.get("blueprint", {})
                route = message.get("route", {})
                with st.container(border=True):
                    st.markdown(f"**Proposed plan · {html.escape(str(blueprint.get('title', 'Review the steps')))}**")
                    st.caption(
                        f"Task tier: {route.get('tier', 'standard')} · Model: {route.get('model', 'configured model')}"
                    )
                    for step_number, step in enumerate(blueprint.get("steps", []), start=1):
                        st.markdown(f"{step_number}. {html.escape(str(step))}")
                    assumptions = blueprint.get("assumptions", [])
                    if assumptions:
                        st.caption("Assumptions to check: " + " · ".join(html.escape(str(item)) for item in assumptions))
                    st.caption("LOGIQ will solve the question only after you approve this plan.")
                    approve_col, reject_col = st.columns(2)
                    with approve_col:
                        st.button(
                            "Approve plan & solve",
                            key=f"approve_{conversation_id}_{index}",
                            type="primary",
                            width="stretch",
                            disabled=not bool(_get_api_key()),
                            on_click=_approve_blueprint,
                            args=(conversation_id, index),
                        )
                    with reject_col:
                        st.button(
                            "Reject plan",
                            key=f"reject_{conversation_id}_{index}",
                            width="stretch",
                            on_click=_reject_blueprint,
                            args=(conversation_id, index),
                        )
                _render_telemetry(message.get("telemetry", []))
            elif message.get("status") == "cancelled":
                st.caption("Plan rejected. LOGIQ did not generate a solution from it; send a revised question to try again.")
            elif message.get("status") == "error":
                st.error("LOGIQ couldn’t finish this step. Check the Gemini key, connection, and model access.")
                if message.get("error"):
                    st.caption(f"Error type: {html.escape(str(message['error']))}. Sensitive request details are hidden.")
                if st.button("Try again", key=f"retry_{conversation_id}_{index}"):
                    _retry_message(conversation_id, index)
                    st.rerun()
        elif message.get("role") == "assistant":
            with st.chat_message("assistant", avatar=str(APP_DIR / "assets" / "favicon.png")):
                _render_solution(message.get("solution", {}))
                _render_telemetry(message.get("telemetry", []))

    widget_key = f"_chat_draft_{conversation_id}"
    if widget_key not in st.session_state:
        st.session_state[widget_key] = st.session_state["chat_drafts"].get(conversation_id, "")
    st.text_area(
        "Message LOGIQ",
        key=widget_key,
        on_change=_save_chat_draft,
        args=(conversation_id, widget_key),
        height=90,
        placeholder="Ask a follow-up or enter another problem…",
        label_visibility="collapsed",
    )
    _, send_column = st.columns([1.65, 1])
    with send_column:
        st.button(
            "Send message  ↗",
            type="primary",
            width="stretch",
            on_click=_queue_chat_message,
            args=(conversation_id, widget_key),
        )


def _save_graph_widget(storage_key: str, widget_key: str) -> None:
    st.session_state[storage_key] = st.session_state[widget_key]


def render_graph_page() -> None:
    st.markdown(
        '<div class="hero-overline"><span class="live-dot"></span> GRAPH LAB · SAFE MODE</div>'
        '<h1 style="font-size:clamp(2.3rem,5vw,3.8rem);letter-spacing:-.055em">See the shape<br><em>of an idea.</em></h1>'
        '<p class="hero-copy">Plot a preset or enter a math expression. Each expression is checked against a restricted syntax tree before LOGIQ samples it; Python code is never executed.</p>',
        unsafe_allow_html=True,
    )
    if "graph_mode" not in st.session_state:
        st.session_state["graph_mode"] = "Preset curves"
    if "graph_expression" not in st.session_state:
        st.session_state["graph_expression"] = "sin(x) + 0.2*x"
    if "_graph_kind_widget" not in st.session_state:
        st.session_state["_graph_kind_widget"] = st.session_state.get("graph_kind", "quadratic")
    if "_graph_range_widget" not in st.session_state:
        st.session_state["_graph_range_widget"] = st.session_state.get("graph_range", (-8.0, 8.0))
    if "approved_graph_spec" not in st.session_state:
        st.session_state["approved_graph_spec"] = {"mode": "preset", "kind": "quadratic", "x_range": [-8.0, 8.0]}
    if "_graph_mode_widget" not in st.session_state:
        st.session_state["_graph_mode_widget"] = st.session_state["graph_mode"]
    if "_graph_expression_widget" not in st.session_state:
        st.session_state["_graph_expression_widget"] = st.session_state["graph_expression"]
    st.radio(
        "GRAPH SOURCE",
        ["Preset curves", "Safe expression"],
        horizontal=True,
        key="_graph_mode_widget",
        on_change=_save_graph_widget,
        args=("graph_mode", "_graph_mode_widget"),
    )
    left, right = st.columns([1, 1.6], vertical_alignment="bottom")
    with left:
        if st.session_state["graph_mode"] == "Preset curves":
            selected_kind = st.selectbox(
                "FUNCTION",
                list(GRAPH_FUNCTIONS),
                format_func=lambda kind: GRAPH_FUNCTIONS[kind][0],
                index=list(GRAPH_FUNCTIONS).index(st.session_state["_graph_kind_widget"]),
                key="_graph_kind_widget",
                on_change=_save_graph_widget,
                args=("graph_kind", "_graph_kind_widget"),
            )
            graph_expression = ""
        else:
            selected_kind = ""
            graph_expression = st.text_input(
                "EXPRESSION IN x",
                key="_graph_expression_widget",
                on_change=_save_graph_widget,
                args=("graph_expression", "_graph_expression_widget"),
                help="Examples: x**3 - 2*x, sin(x), sqrt(abs(x)), exp(-0.4*x).",
                max_chars=240,
            )
    with right:
        x_range = st.slider(
            "X-AXIS RANGE",
            min_value=-10.0,
            max_value=10.0,
            value=st.session_state["_graph_range_widget"],
            step=0.5,
            key="_graph_range_widget",
            on_change=_save_graph_widget,
            args=("graph_range", "_graph_range_widget"),
        )
    if st.button("Approve & plot", type="primary", width="stretch"):
        try:
            if st.session_state["graph_mode"] == "Preset curves":
                approved_spec = {"mode": "preset", "kind": selected_kind, "x_range": list(x_range)}
                build_graph_data({"kind": selected_kind, "x_range": x_range})
            else:
                approved_spec = {"mode": "expression", "expression": graph_expression, "x_range": list(x_range)}
                build_expression_graph(graph_expression, x_range)
            st.session_state["approved_graph_spec"] = approved_spec
            st.session_state.pop("graph_error", None)
        except ValueError as exc:
            st.session_state["graph_error"] = str(exc)

    if st.session_state.get("graph_error"):
        st.error(st.session_state["graph_error"])
    spec = st.session_state["approved_graph_spec"]
    try:
        if spec["mode"] == "expression":
            graph_data = build_expression_graph(spec["expression"], spec["x_range"])
            graph_label = f"y = {spec['expression']}"
        else:
            graph_data = build_graph_data({"kind": spec["kind"], "x_range": spec["x_range"]})
            graph_label = GRAPH_FUNCTIONS[spec["kind"]][0]
        st.line_chart(
            graph_data,
            x="x",
            y="y",
            x_label="x",
            y_label="f(x)",
            color="#C9F36B",
            height=420,
            alt=f"Approved graph {graph_label} over x from {spec['x_range'][0]} to {spec['x_range'][1]}",
        )
        st.caption(f"Approved graph: {graph_label} · {len(graph_data)} sampled points")
    except ValueError as exc:
        st.error(str(exc))
    with st.expander("Allowed expression syntax and safety checks"):
        st.markdown("Expressions support numeric constants, `x`, `+`, `-`, `*`, `/`, powers with a bounded numeric exponent, and one-argument calls to `sin`, `cos`, `tan`, `exp`, `log`, `sqrt`, and `abs`. Attribute access, imports, indexing, loops, comprehensions, and arbitrary Python execution are rejected.")
        st.code("sin(x) + 0.2*x", language="text")


def render_settings_page() -> None:
    st.markdown(
        '<div class="hero-overline"><span class="live-dot"></span> PRIVATE TO THIS SESSION</div>'
        '<h1 style="font-size:clamp(2.3rem,5vw,3.7rem);letter-spacing:-.055em">Settings</h1>'
        '<p class="hero-copy">Manage the Gemini connection used by LOGIQ. A key entered here is kept in this app session only and is never displayed in the chat or written to project files.</p>',
        unsafe_allow_html=True,
    )
    api_key = _get_api_key()
    if api_key:
        source = "session key" if st.session_state.get("gemini_api_key") else "environment or Streamlit secrets"
        st.success(f"Gemini is configured from {source}.")
    else:
        st.info("No Gemini key is configured yet. Add one below to enable answers.")

    st.text_input(
        "Gemini API key",
        type="password",
        key="_gemini_api_key_draft",
        placeholder="Paste your key here",
        max_chars=512,
        help="The masked key is held in this app session and is not written to project files or telemetry.",
    )
    st.button("Save for this session", type="primary", width="stretch", on_click=_save_api_key)
    if st.session_state.get("settings_notice"):
        st.caption(st.session_state["settings_notice"])
    if st.session_state.get("gemini_api_key"):
        st.button("Remove session key", on_click=_clear_api_key)
    st.link_button("Create or manage a Gemini API key ↗", "https://aistudio.google.com/app/apikey", width="stretch")
    st.divider()
    st.markdown('<p class="inside-label">SESSION TELEMETRY</p>', unsafe_allow_html=True)
    telemetry = st.session_state.get("telemetry", [])
    known_tokens = [item["total_tokens"] for item in telemetry if item.get("total_tokens") is not None]
    average_latency = sum(float(item.get("latency_ms", 0)) for item in telemetry) / len(telemetry) if telemetry else 0
    metric_a, metric_b, metric_c = st.columns(3)
    metric_a.metric("Model calls", len(telemetry))
    metric_b.metric("Known tokens", sum(known_tokens) if known_tokens else "—")
    metric_c.metric("Mean latency", f"{average_latency:.0f} ms" if telemetry else "—")
    st.caption("Metrics contain model, task tier, duration, and token counts only. They do not include prompts or API keys.")
    st.caption("Chats, graph controls, telemetry, and the Home draft live in this app session; they are not saved to a database.")


for key, default in (
    ("home_question", ""),
    ("conversations", {}),
    ("active_conversation_id", None),
    ("chat_drafts", {}),
    ("graph_kind", "quadratic"),
    ("graph_range", (-8.0, 8.0)),
    ("settings_notice", ""),
    ("telemetry", []),
):
    if key not in st.session_state:
        st.session_state[key] = default


_home_page = st.Page(render_home_page, title="Home", icon=":material/home:", url_path="home", default=True)
_chat_page = st.Page(render_chat_page, title="Chat", icon=":material/chat:", url_path="chat")
_graph_page = st.Page(render_graph_page, title="Graph Lab", icon=":material/show_chart:", url_path="graph-lab")
_settings_page = st.Page(render_settings_page, title="Settings", icon=":material/settings:", url_path="settings")
_current_page = st.navigation([_home_page, _chat_page, _graph_page, _settings_page], position="top")

with st.sidebar:
    st.markdown(
        '<div class="side-brand"><span class="brand-mark"><svg viewBox="0 0 64 64" role="img" aria-label="LOGIQ mark">'
        '<rect width="64" height="64" rx="18" fill="#171916"/><circle cx="29" cy="29" r="18" fill="none" stroke="#c9f36b" stroke-width="6"/>'
        '<path d="M42 42 55 55" stroke="#c9f36b" stroke-width="7" stroke-linecap="round"/><circle cx="29" cy="29" r="4" fill="#f4f5ef"/>'
        '</svg></span>LOGI<strong>Q</strong></div>',
        unsafe_allow_html=True,
    )
    st.markdown('<p class="side-eyebrow">YOUR STUDY SPACE</p>', unsafe_allow_html=True)
    key_status = '<span class="live-dot"></span> Gemini ready' if _get_api_key() else '○ &nbsp; Set up Gemini in Settings'
    st.markdown(f'<div class="side-status">{key_status}</div>', unsafe_allow_html=True)
    st.divider()
    st.markdown('<p class="side-eyebrow">CHAT HISTORY</p>', unsafe_allow_html=True)
    if st.button("＋  New chat", type="primary", width="stretch", key="new_chat_button"):
        _new_conversation()
        st.switch_page(_chat_page)
    st.markdown('<div class="history-list">', unsafe_allow_html=True)
    for conversation_id, conversation in reversed(list(st.session_state["conversations"].items())):
        if st.button(
            _short_label(conversation["title"]),
            key=f"history_{conversation_id}",
            type="primary" if conversation_id == st.session_state["active_conversation_id"] else "secondary",
            width="stretch",
        ):
            st.session_state["active_conversation_id"] = conversation_id
            st.switch_page(_chat_page)
    if not st.session_state["conversations"]:
        st.caption("Your conversations will appear here during this session.")
    st.markdown("</div>", unsafe_allow_html=True)
    st.divider()
    st.caption("Chats stay in this app session.")

st.markdown(
    '<div class="topline"><div class="brand-lockup"><span class="brand-mark"><svg viewBox="0 0 64 64" role="img" aria-label="LOGIQ mark">'
    '<rect width="64" height="64" rx="18" fill="#171916"/><circle cx="29" cy="29" r="18" fill="none" stroke="#c9f36b" stroke-width="6"/>'
    '<path d="M42 42 55 55" stroke="#c9f36b" stroke-width="7" stroke-linecap="round"/><circle cx="29" cy="29" r="4" fill="#f4f5ef"/>'
    '</svg></span>LOGI<span class="brand-q">Q</span></div><div class="topline-note">A little more insight in every answer</div></div>',
    unsafe_allow_html=True,
)
_current_page.run()
