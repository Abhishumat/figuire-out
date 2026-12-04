# Agent/llm.py
import json
import logging
import os,time
import threading

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List
from pydantic import BaseModel, Field
from ddgs import DDGS

from dotenv import load_dotenv
from google import genai
from google.genai import types
from openai import OpenAI




_TELEMETRY_LOCK = threading.Lock()
load_dotenv()
logger = logging.getLogger("FigureOutLogger")


@dataclass
class LLMResponse:
    data: Any
    model_used: str
    key_used: str = ""
    fallback_triggered: bool = False
    failed_attempts: List[str] = field(default_factory=list)
    sources: List[str] = field(default_factory=list)
    latency_ms: int = 0
    input_tokens: int = 0
    output_tokens: int = 0
    total_tokens: int = 0
    rate_limit_remaining: str | None = None

class WebSearchArgs(BaseModel):
    query: str = Field(..., min_length=2, max_length=200)

WEB_SEARCH_TOOL = {
    "type": "function",
    "function": {
        "name": "web_search",
        "description": "Search the web for physical constants, material limits (melting point, breakdown voltage, yield strength), or formulas.",
        "parameters": {
            "type": "object",
            "properties": {"query": {"type": "string", "description": "Concise physics/engineering search query"}},
            "required": ["query"],
        },
    },
}

def _run_web_search(query: str, max_results: int = 4) -> list[dict]:
    """Free keyless search via ddgs; gracefully handles rate limits."""
    try:
        rows = DDGS().text(query, max_results=max_results)
        return [{"title": r.get("title", ""), "url": r.get("href", ""), "snippet": r.get("body", "")} for r in rows]
    except Exception as e:
        return [{"error": f"Web search unavailable ({e}). Use established constants and flag unverified values."}]

class LLMRouter:
    ROUTES = {
        "heavy": [
            "gemini:gemini-4-hydrogen",
            "gemini:gemini-3.8-flash",
            "gemini:gemini-3.6-flash",
            "groq:openai/gpt-oss-120b",
            "gemini:gemini-3-flash-preview",
            "gemini:gemini-3.5-flash-lite",
            "openrouter:openrouter/free",
        ],
        "coding": [
            "gemini:gemini-4-hydrogen",
            "groq:openai/gpt-oss-120b",
            "gemini:gemini-3.8-flash",
            "gemini:gemini-3.6-flash",
            "gemini:gemini-3.5-flash-lite",
            "openrouter:openrouter/free",
        ],
        "fast": [
            "gemini:gemini-3.5-flash-lite",
            "gemini:gemini-3.1-flash-lite",
            "groq:openai/gpt-oss-120b",
            "gemini:gemini-3.8-flash",
            "gemini:gemini-4-hydrogen",
            "openrouter:openrouter/free",
        ],
    }

    TIER_CONFIG = {
        "heavy":  {"timeout": 50, "thinking": "high"},
        "coding": {"timeout": 35, "thinking": "medium"},
        "fast":   {"timeout": 15, "thinking": "low"},
    }
    SHARED_COOLDOWNS: Dict[tuple[str, str], float] = {}

    def __init__(
        self,
        model: str | None = None,
        timeout: int = 35,
        telemetry_path: str = "Logs/key_telemetry.json",
        tier_overrides: dict | None = None,
    ):
        self.forced_model = model
        self.timeout = timeout
        self.telemetry_path = Path(telemetry_path)
        self.tier_config = {k: v.copy() for k, v in self.TIER_CONFIG.items()}
        if tier_overrides:
            for t, vals in tier_overrides.items():
                if t in self.tier_config:
                    self.tier_config[t].update(vals)

        self.pools: Dict[str, List[Dict[str, Any]]] = {"gemini": [], "groq": [], "openrouter": []}
        self._init_pools()
        self.cooldowns = self.SHARED_COOLDOWNS
        with _TELEMETRY_LOCK:
            self.stats: Dict[str, Dict[str, Any]] = self._load_telemetry()

        

    @staticmethod
    def _load_keys(prefix: str) -> List[str]:
        """Loads PROVIDER_API_KEYS (csv), PROVIDER_API_KEY, and PROVIDER_API_KEY_1..5."""
        raw: List[str] = []
        if csv_keys := os.getenv(f"{prefix}_API_KEYS"):
            raw.extend(k.strip() for k in csv_keys.split(",") if k.strip())
        if single := os.getenv(f"{prefix}_API_KEY"):
            raw.append(single.strip())
        for i in range(1, 6):
            if indexed := os.getenv(f"{prefix}_API_KEY_{i}"):
                raw.append(indexed.strip())
        # Deduplicate while preserving order
        return list(dict.fromkeys(raw))

    def _init_pools(self) -> None:
        for idx, key in enumerate(self._load_keys("GEMINI"), start=1):
            self.pools["gemini"].append({
                "label": f"gemini#{idx}",
                "client": genai.Client(api_key=key, http_options=types.HttpOptions(
                                timeout=self.timeout * 1000,
                                retry_options=types.HttpRetryOptions(attempts=1),
                            )),
            })

        for provider, prefix, url in (
            ("groq", "GROQ", "https://api.groq.com/openai/v1"),
            ("openrouter", "OPENROUTER", "https://openrouter.ai/api/v1"),
        ):
            for idx, key in enumerate(self._load_keys(prefix), start=1):
                self.pools[provider].append({
                    "label": f"{provider}#{idx}",
                    "client": OpenAI(base_url=url, api_key=key, timeout=float(self.timeout), max_retries=0),
                })

    def _load_telemetry(self) -> Dict[str, Dict[str, Any]]:
        if self.telemetry_path.exists():
            try:
                return json.loads(self.telemetry_path.read_text(encoding="utf-8"))
            except Exception:
                pass
        return {}

    def _record_telemetry(
        self, key_label: str, model_id: str, latency_ms: int, in_tok: int, out_tok: int,
        rate_limited: bool = False, failed: bool = False, remaining: str | None = None
    ) -> None:
        with _TELEMETRY_LOCK:
            self.stats = self._load_telemetry()
            entry = self.stats.setdefault(key_label, {
                "requests": 0, "failures": 0, "rate_limits_429": 0,
                "input_tokens": 0, "output_tokens": 0, "total_latency_ms": 0,
                "last_model": None, "last_remaining_requests": None,
            })
            entry["requests"] += 1
            entry["failures"] += int(failed)
            entry["rate_limits_429"] += int(rate_limited)
            entry["input_tokens"] += in_tok
            entry["output_tokens"] += out_tok
            entry["total_latency_ms"] += latency_ms
            entry["last_model"] = model_id
            if remaining is not None:
                entry["last_remaining_requests"] = remaining

            self.telemetry_path.parent.mkdir(parents=True, exist_ok=True)
            self.telemetry_path.write_text(json.dumps(self.stats, indent=2), encoding="utf-8")
    
    @staticmethod
    def _clean(text: str) -> str:
        text = text.strip()
        if "```" in text:
            text = text.split("```", 1)[1]
            if text.startswith(("json", "python")):
                text = text.split("\n", 1)[1]
            text = text.rsplit("```", 1)[0].strip()
        return text

    def _call_single(self, provider: str, client: Any, model_id: str, thinking_level: str, req_timeout: int, prompt: str, schema=None, use_search: bool = False):
        sources: List[str] = [] 
        in_tok = out_tok = 0
        remaining = None

        if provider == "gemini":
            cfg = {}
            if use_search:
                cfg["tools"] = [types.Tool(google_search=types.GoogleSearch())]
            if schema:
                cfg["response_mime_type"] = "application/json"
                cfg["response_schema"] = schema

            cfg["http_options"] = types.HttpOptions(
                                  timeout=req_timeout * 1000,
                                  retry_options=types.HttpRetryOptions(attempts=1),
                                )
            
            if any(m in model_id for m in ("gemini-4", "gemini-3.8", "gemini-3.6", "flash-lite")):
                cfg["thinking_config"] = types.ThinkingConfig(thinking_level=thinking_level)

            res = client.models.generate_content(
                model=model_id,
                contents=prompt,
                config=types.GenerateContentConfig(**cfg,) if cfg else None,
            )
            text = res.text or ""
            if usage := getattr(res, "usage_metadata", None):
                in_tok = getattr(usage, "prompt_token_count", 0) or 0
                out_tok = getattr(usage, "candidates_token_count", 0) or 0
            try:
                chunks = res.candidates[0].grounding_metadata.grounding_chunks
                if chunks:
                    sources = [c.web.uri for c in chunks if getattr(c, "web", None) and c.web.uri]
            except Exception:
                pass
            return text, sources, in_tok, out_tok, remaining

        # --- OpenAI-compatible (Groq / OpenRouter) ---
        final_prompt = prompt
        if schema:
            final_prompt += f"\n\nReturn ONLY raw JSON matching:\n{json.dumps(schema.model_json_schema())}"

        messages = [{"role": "user", "content": final_prompt}]
        in_tok = out_tok = 0
        remaining = None

        # Mini ReAct Tool Loop (max 3 tool turns if use_search=True)
        if use_search:
            for _ in range(3):
                raw = client.chat.completions.with_raw_response.create(
                    model=model_id,
                    messages=messages,
                    timeout=req_timeout,
                    tools=[WEB_SEARCH_TOOL],
                    tool_choice="auto",
                )
                remaining = raw.headers.get("x-ratelimit-remaining-requests")
                res = raw.parse()
                if usage := getattr(res, "usage", None):
                    in_tok += getattr(usage, "prompt_tokens", 0) or 0
                    out_tok += getattr(usage, "completion_tokens", 0) or 0

                msg = res.choices[0].message
                if not getattr(msg, "tool_calls", None):
                    return (msg.content or ""), list(dict.fromkeys(sources)), in_tok, out_tok, remaining

                # Clean assistant tool_calls dict (avoids Groq extra-field 400 errors)
                messages.append({
                    "role": "assistant",
                    "content": msg.content or "",
                    "tool_calls": [
                        {
                            "id": tc.id,
                            "type": "function",
                            "function": {"name": tc.function.name, "arguments": tc.function.arguments},
                        }
                        for tc in msg.tool_calls
                    ],
                })

                for tc in msg.tool_calls:
                    if tc.function.name == "web_search":
                        args = WebSearchArgs.model_validate_json(tc.function.arguments)
                        search_hits = _run_web_search(args.query)
                        sources.extend(h["url"] for h in search_hits if h.get("url"))
                        messages.append({"role": "tool", "tool_call_id": tc.id, "content": json.dumps(search_hits)})
                    else:
                        messages.append({"role": "tool", "tool_call_id": tc.id, "content": "Unknown tool."})

            # Force final answer without more tool calls after 3 search turns
            messages.append({"role": "user", "content": "Finalize your answer now. Output ONLY the final JSON/text."})

        # Standard final completion (non-search OR post-search finalization)
        kwargs = {"response_format": {"type": "json_object"}} if (schema and provider == "groq" and "gpt-oss" not in model_id) else {}
        extra = {"reasoning_effort": thinking_level} if "gpt-oss" in model_id else {}
        raw = client.chat.completions.with_raw_response.create(
            model=model_id,
            messages=messages,
            timeout=float(req_timeout),
            **extra,
            **kwargs,
        )
        remaining = raw.headers.get("x-ratelimit-remaining-requests")
        res = raw.parse()
        if usage := getattr(res, "usage", None):
            in_tok += getattr(usage, "prompt_tokens", 0) or 0
            out_tok += getattr(usage, "completion_tokens", 0) or 0
        return (res.choices[0].message.content or ""), list(dict.fromkeys(sources)), in_tok, out_tok, remaining
    
    def ask(self, prompt: str, schema=None, code_only: bool = False, use_search: bool = False, tier: str = "heavy") -> LLMResponse:
    
        route = [self.forced_model] if self.forced_model else self.ROUTES.get(tier, self.ROUTES["heavy"])
        failed_attempts: List[str] = []
        now = time.time()
        timeout =self.tier_config.get(tier, {}).get("timeout", 20)
        thinking_level =self.tier_config.get(tier, {}).get("thinking", "medium")
        for model_idx, target in enumerate(route):
            provider, model_id = target.split(":", 1) if ":" in target else ("gemini", target)
            keys = self.pools.get(provider, [])
            if not keys:
                failed_attempts.append(f"{target} -> No API keys configured")
                continue

            for key_info in keys:
                key_label, client = key_info["label"], key_info["client"]

                # Skip if this (key, model) or (key, "*") is cooling down
                if self.cooldowns.get((key_label, model_id), 0) > now or self.cooldowns.get((key_label, "*"), 0) > now:
                    continue

                t0 = time.perf_counter()
                try:
                    text, sources, in_tok, out_tok, remaining = self._call_single(provider, client, model_id,thinking_level, timeout, prompt, schema, use_search)
                    if not text.strip():
                        raise ValueError("Empty response")

                    data = schema.model_validate_json(self._clean(text)) if schema else (
                        self._clean(text) if code_only else text.strip()
                    )
                    latency_ms = int((time.perf_counter() - t0) * 1000)
                    self._record_telemetry(key_label, target, latency_ms, in_tok, out_tok, remaining=remaining)

                    fallback_used = bool(failed_attempts)
                    if fallback_used:
                        logger.warning(f"[Fallback Active] {target} ({key_label}) succeeded in {latency_ms}ms after: {failed_attempts}")

                    return LLMResponse(
                        data=data,
                        model_used=target,
                        key_used=key_label,
                        fallback_triggered=fallback_used,
                        failed_attempts=failed_attempts,
                        sources=sources,
                        latency_ms=latency_ms,
                        input_tokens=in_tok,
                        output_tokens=out_tok,
                        total_tokens=in_tok + out_tok,
                        rate_limit_remaining=remaining,
                    )

                except Exception as e:
                    latency_ms = int((time.perf_counter() - t0) * 1000)
                    err_str = str(e)
                    is_429 = any(k in err_str.upper() for k in ("429", "RESOURCE_EXHAUSTED", "RATE_LIMIT"))
                    is_auth = any(k in err_str.upper() for k in ("401", "403", "API_KEY_INVALID", "PERMISSION_DENIED"))

                    if is_429:
                        self.cooldowns[(key_label, model_id)] = time.time() + 60
                    elif is_auth:
                        self.cooldowns[(key_label, "*")] = time.time() + 3600

                    self._record_telemetry(key_label, target, latency_ms, 0, 0, rate_limited=is_429, failed=True)
                    err_msg = f"{target} [{key_label}] -> {type(e).__name__}: {err_str[:180]}"
                    failed_attempts.append(err_msg)
                    logger.warning(f"[LLMRouter] {err_msg}")

        raise RuntimeError(f"All models/keys failed: {failed_attempts}")

