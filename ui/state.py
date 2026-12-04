# ui/state.py
from __future__ import annotations

import os, threading, json, copy

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any
from uuid import uuid4
from dotenv import load_dotenv
import streamlit as st

@dataclass
class BackgroundJob:
    cid: str
    msg_idx: int
    is_resume: bool = False
    logs: list[str] = field(default_factory=list)
    stage_label: str = "LOGIQ · Initializing pipeline…"
    done: bool = False
    error: str | None = None
    artifact: dict[str, Any] | None = None
    lock: threading.Lock = field(default_factory=threading.Lock)


class SessionStateManager:

    DEFAULT_ENGINE_CONFIG: dict[str, Any] = {
        "sandbox_timeout": 25,
        "sandbox_memory_mb": 512,
        "sandbox_keep_files": 20,
        "max_coder_attempts": 3,
        "max_falsifier_attempts": 3,
        "enable_falsifier": True,
        "enable_repair_gate": True,
        "use_search": True,
        "tier_overrides": {
            "heavy": {"timeout": 50, "thinking": "high"},
            "coding": {"timeout": 35, "thinking": "medium"},
            "fast": {"timeout": 15, "thinking": "low"},
        },
    }

    PROVIDER_ENV_MAP = {"Gemini": "GEMINI", "Groq": "GROQ", "OpenRouter": "OPENROUTER"}

    def __init__(self, history_dir: Path | None = None, env_path: Path | None = None) -> None:
        load_dotenv()
        self.history_dir = history_dir or Path("History")
        self.env_path = env_path or Path(".env")

        if "conversations" not in st.session_state:
            st.session_state["conversations"] = self._index_disk_history()
        if "active_conversation_id" not in st.session_state:
            st.session_state["active_conversation_id"] = None
        if "selected_model" not in st.session_state:
            st.session_state["selected_model"] = None
        if "engine_config" not in st.session_state:
            st.session_state["engine_config"] = copy.deepcopy(self.DEFAULT_ENGINE_CONFIG)
        if "jobs" not in st.session_state:
            st.session_state["jobs"] = {}

    def set_provider_keys(self, prefix: str, csv_value: str, persist_env: bool = False) -> int:
        keys = list(dict.fromkeys(k.strip() for k in csv_value.split(",") if k.strip()))
        os.environ.pop(f"{prefix}_API_KEY", None)
        for i in range(1, 6):
            os.environ.pop(f"{prefix}_API_KEY_{i}", None)
        if keys:
            os.environ[f"{prefix}_API_KEYS"] = ",".join(keys)
        else:
            os.environ.pop(f"{prefix}_API_KEYS", None)
        if persist_env:
            self._write_env_var(prefix, ",".join(keys))
        return len(keys)
    
    def _write_env_var(self, prefix: str, value: str) -> None:
        lines = self.env_path.read_text(encoding="utf-8").splitlines() if self.env_path.exists() else []
        stale_prefixes = (f"{prefix}_API_KEYS=", f"{prefix}_API_KEY=") + tuple(
            f"{prefix}_API_KEY_{i}=" for i in range(1, 6)
        )
        updated = [line for line in lines if not line.strip().startswith(stale_prefixes)]
        if value:
            updated.append(f"{prefix}_API_KEYS={value}")
        self.env_path.write_text("\n".join(updated) + "\n", encoding="utf-8")
    
    def ensure_loaded(self, cid: str) -> None:
        """Lazy-loads JSON payload from disk on demand when a chat is opened."""
        conv = self.conversations.get(cid)
        if not conv or conv.get("loaded", True):
            return
        hist_path = Path(conv["history_file"])
        try:
            artifact = json.loads(hist_path.read_text(encoding="utf-8"))
            prompt = str(artifact.get("prompt") or conv["title"])
            conv["messages"] = [
                {"role": "user", "content": prompt, "status": "answered"},
                {"role": "assistant", "artifact": artifact},
            ]
        except Exception as exc:
            conv["messages"] = [{"role": "user", "content": conv["title"], "status": "error", "error": str(exc)}]
        conv["loaded"] = True

    def reap_completed_jobs(self) -> bool:
        """Merges finished background thread results back into conversations cleanly."""
        changed = False
        for cid in list(self.jobs):
            job = self.jobs[cid]
            with job.lock:
                if not job.done:
                    continue
                artifact, err, idx, is_resume = job.artifact, job.error, job.msg_idx, job.is_resume

            conv = self.conversations.get(cid)
            if conv and idx < len(conv["messages"]):
                msg = conv["messages"][idx]
                if err:
                    msg["status"] = "error"
                    msg["error"] = err
                elif artifact is not None:
                    msg["status"] = "answered"
                    if is_resume and idx + 1 < len(conv["messages"]) and conv["messages"][idx + 1]["role"] == "assistant":
                        conv["messages"][idx + 1]["artifact"] = artifact
                    else:
                        conv["messages"].insert(idx + 1, {"role": "assistant", "artifact": artifact})
            self.jobs.pop(cid, None)
            changed = True
        return changed

    @staticmethod
    def short_label(text: str, limit: int = 34) -> str:
        return text if len(text) <= limit else text[: limit - 1].rstrip() + "…"

    @staticmethod
    def mask_key(key: str) -> str:
        return f"{key[:6]}…{key[-4:]}" if len(key) > 12 else "***"

    def get_provider_keys(self, prefix: str) -> list[str]:
        raw: list[str] = []
        if csv_keys := os.getenv(f"{prefix}_API_KEYS"):
            raw.extend(k.strip() for k in csv_keys.split(",") if k.strip())
        if single := os.getenv(f"{prefix}_API_KEY"):
            raw.append(single.strip())
        for i in range(1, 6):
            if indexed := os.getenv(f"{prefix}_API_KEY_{i}"):
                raw.append(indexed.strip())
        return list(dict.fromkeys(raw))

    def configured_providers(self) -> dict[str, int]:
        return {name: len(self.get_provider_keys(prefix)) for name, prefix in self.PROVIDER_ENV_MAP.items()}

    def _index_disk_history(self) -> dict[str, dict[str, Any]]:
        """Lazy index with mtime title cache so startup avoids re-parsing old JSONs."""
        indexed: dict[str, dict[str, Any]] = {}
        if not self.history_dir.exists():
            return indexed

        cache_file = self.history_dir / ".index_cache.json"
        cache: dict[str, dict[str, Any]] = {}
        if cache_file.exists():
            try:
                cache = json.loads(cache_file.read_text(encoding="utf-8"))
            except Exception:
                cache = {}

        cache_dirty = False
        for path in sorted(self.history_dir.glob("result_history_*.json")):
            mtime = path.stat().st_mtime
            cached = cache.get(path.name)
            if cached and cached.get("mtime") == mtime:
                title = cached["title"]
            else:
                try:
                    raw = json.loads(path.read_text(encoding="utf-8"))
                    title = self.short_label(str(raw.get("prompt") or "Saved investigation"), 36)
                    cache[path.name] = {"mtime": mtime, "title": title}
                    cache_dirty = True
                except Exception:
                    continue

            indexed[path.stem] = {
                "title": title,
                "history_file": str(path),
                "loaded": False,
                "messages": [],
            }

        if cache_dirty:
            cache_file.write_text(json.dumps(cache), encoding="utf-8")
        return indexed

    @property
    def conversations(self) -> dict[str, dict[str, Any]]:
        return st.session_state["conversations"]

    @property
    def jobs(self) -> dict[str, BackgroundJob]:
        return st.session_state["jobs"]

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

    @property
    def engine_config(self) -> dict[str, Any]:
        return st.session_state["engine_config"]

    def reset_engine_config(self) -> None:
        st.session_state["engine_config"] = copy.deepcopy(self.DEFAULT_ENGINE_CONFIG)

    def _find_empty_conversation(self) -> str | None:
        for cid, conv in self.conversations.items():
            if conv.get("loaded", True) and not conv["messages"]:
                return cid
        return None

    def get_active_conversation(self) -> tuple[str, dict[str, Any]]:
        cid = self.active_id
        if not cid or cid not in self.conversations:
            cid = self.new_conversation()
        self.ensure_loaded(cid)
        return cid, self.conversations[cid]

    def new_conversation(self, first_message: str = "") -> str:
        text = first_message.strip()
        if empty_cid := self._find_empty_conversation():
            if text:
                self.conversations[empty_cid] = {
                    "title": self.short_label(text, 36),
                    "loaded": True,
                    "messages": [{"role": "user", "content": text, "status": "pending"}],
                }
            self.active_id = empty_cid
            return empty_cid

        cid = uuid4().hex
        messages = [{"role": "user", "content": text, "status": "pending"}] if text else []
        self.conversations[cid] = {
            "title": self.short_label(text, 36) if text else "New investigation",
            "loaded": True,
            "messages": messages,
        }
        self.active_id = cid
        return cid

    def add_user_message(self, cid: str, prompt: str) -> None:
        text = prompt.strip()
        if not text or cid not in self.conversations:
            return
        self.ensure_loaded(cid)
        conv = self.conversations[cid]
        conv["messages"].append({"role": "user", "content": text, "status": "pending"})
        if conv["title"] == "New investigation":
            conv["title"] = self.short_label(text, 36)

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
                    history_lines.append(f"Previous result: {str(out)[:300]}")
        if not history_lines:
            return current
        return "Prior context:\n" + "\n".join(history_lines) + f"\n\nCurrent question:\n{current}"