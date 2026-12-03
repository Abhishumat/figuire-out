# ui/state.py
from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any
from uuid import uuid4
from dotenv import load_dotenv
import streamlit as st


class SessionStateManager:
    """Manages session conversations synced with backend History/ JSON artifacts."""

    def __init__(self, history_dir: Path | None = None) -> None:
        load_dotenv()
        self.history_dir = history_dir or Path("History")

        if "conversations" not in st.session_state:
            st.session_state["conversations"] = self._load_disk_history()
        if "active_conversation_id" not in st.session_state:
            st.session_state["active_conversation_id"] = None
        if "selected_model" not in st.session_state:
            st.session_state["selected_model"] = None

    def _load_disk_history(self) -> dict[str, dict[str, Any]]:
        """Loads saved backend History/ runs so browser refreshes preserve past work."""
        loaded: dict[str, dict[str, Any]] = {}
        if not self.history_dir.exists():
            return loaded

        for path in sorted(self.history_dir.glob("result_history_*.json")):
            try:
                artifact = json.loads(path.read_text(encoding="utf-8"))
                prompt = str(artifact.get("prompt") or "Saved investigation")
                loaded[path.stem] = {
                    "title": self.short_label(prompt, 38),
                    "messages": [
                        {"role": "user", "content": prompt, "status": "answered"},
                        {"role": "assistant", "artifact": artifact},
                    ],
                }
            except Exception:
                continue
        return loaded

    @staticmethod
    def short_label(text: str, limit: int = 34) -> str:
        return text if len(text) <= limit else text[: limit - 1].rstrip() + "…"

    @staticmethod
    def configured_providers() -> dict[str, bool]:
        return {
            "Gemini": bool(os.getenv("GEMINI_API_KEY")),
            "Groq": bool(os.getenv("GROQ_API_KEY")),
            "OpenRouter": bool(os.getenv("OPENROUTER_API_KEY")),
        }

    @property
    def conversations(self) -> dict[str, dict[str, Any]]:
        return st.session_state["conversations"]

    @property
    def active_id(self) -> str | None:
        return st.session_state["active_conversation_id"]

    @active_id.setter
    def active_id(self, value: str) -> None:
        st.session_state["active_conversation_id"] = value

    @property
    def selected_model(self) -> str | None:
        return st.session_state["selected_model"]

    @selected_model.setter
    def selected_model(self, value: str | None) -> None:
        st.session_state["selected_model"] = value

    def get_active_conversation(self) -> tuple[str, dict[str, Any]]:
        cid = self.active_id
        if not cid or cid not in self.conversations:
            cid = self.new_conversation()
        return cid, self.conversations[cid]

    def new_conversation(self, first_message: str = "") -> str:
        cid = uuid4().hex
        text = first_message.strip()
        messages = [{"role": "user", "content": text, "status": "pending"}] if text else []
        self.conversations[cid] = {
            "title": self.short_label(text, 38) if text else "New investigation",
            "messages": messages,
        }
        self.active_id = cid
        return cid

    def add_user_message(self, cid: str, prompt: str) -> None:
        text = prompt.strip()
        if not text or cid not in self.conversations:
            return
        conv = self.conversations[cid]
        conv["messages"].append({"role": "user", "content": text, "status": "pending"})
        if conv["title"] == "New investigation":
            conv["title"] = self.short_label(text, 38)

    def build_contextual_prompt(self, cid: str, up_to_index: int) -> str:
        messages = self.conversations[cid]["messages"]
        current = messages[up_to_index]["content"]
        history_lines: list[str] = []
        for msg in messages[:up_to_index][-4:]:
            if msg["role"] == "user":
                history_lines.append(f"Previous question: {msg['content']}")
            elif msg["role"] == "assistant":
                out = msg.get("artifact", {}).get("output", "")
                if out:
                    history_lines.append(f"Previous result: {out[:300]}")
        if not history_lines:
            return current
        return "Prior context:\n" + "\n".join(history_lines) + f"\n\nCurrent question:\n{current}"