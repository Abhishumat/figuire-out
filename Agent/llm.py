# llm.py
import os, json, logging
from dataclasses import dataclass, field
from typing import Any, List
from dotenv import load_dotenv
from google import genai
from google.genai import types
from openai import OpenAI

load_dotenv()
logger = logging.getLogger("FiguireLogger")


@dataclass
class LLMResponse:
    data: Any
    model_used: str
    fallback_triggered: bool = False
    failed_attempts: List[str] = field(default_factory=list)
    sources: List[str] = field(default_factory=list)


class LLMRouter:
    DEFAULT_ROUTE = [
        "gemini:gemini-3.8-flash",
        "gemini:gemini-3.5-flash-lite",
        "groq:openai/gpt-oss-120b",
        "openrouter:openrouter/free",
    ]

    def __init__(self, model: str | None = None, timeout: int = 20):
        self.route = [model] if model else self.DEFAULT_ROUTE
        self.timeout = timeout

        self.gemini_client = (
            genai.Client(
                api_key=os.getenv("GEMINI_API_KEY"),
                http_options=types.HttpOptions(timeout=timeout * 1000),
            )
            if os.getenv("GEMINI_API_KEY") else None
        )

        self.openai_clients = {}
        if os.getenv("GROQ_API_KEY"):
            self.openai_clients["groq"] = OpenAI(
                base_url="https://api.groq.com/openai/v1",
                api_key=os.getenv("GROQ_API_KEY"),
                timeout=float(timeout),
                max_retries=0,
            )
        if os.getenv("OPENROUTER_API_KEY"):
            self.openai_clients["openrouter"] = OpenAI(
                base_url="https://openrouter.ai/api/v1",
                api_key=os.getenv("OPENROUTER_API_KEY"),
                timeout=float(timeout),
                max_retries=0,
            )

    def _clean(self, text: str) -> str:
        text = text.strip()
        if "```" in text:
            text = text.split("```", 1)[1]
            if text.startswith(("json", "python")):
                text = text.split("\n", 1)[1]
            text = text.rsplit("```", 1)[0].strip()
        return text

    def _call_provider(self, provider: str, model_id: str, prompt: str, schema=None, use_search: bool = False):
        sources = []

        if provider == "gemini":
            if not self.gemini_client:
                raise RuntimeError("GEMINI_API_KEY missing")

            cfg = {}
            if use_search:
                cfg["tools"] = [types.Tool(google_search=types.GoogleSearch())]
            if schema:
                cfg["response_mime_type"] = "application/json"
                cfg["response_schema"] = schema

            res = self.gemini_client.models.generate_content(
                model=model_id,
                contents=prompt,
                config=types.GenerateContentConfig(**cfg) if cfg else None,
            )
            text = res.text or ""
            # Extract cited URLs if Google Search actually ran
            try:
                chunks = res.candidates[0].grounding_metadata.grounding_chunks
                if chunks:
                    sources = [c.web.uri for c in chunks if getattr(c, "web", None) and c.web.uri]
            except Exception:
                pass
            return text, sources

        # OpenAI-compatible fallbacks (Groq / OpenRouter)
        client = self.openai_clients.get(provider)
        if not client:
            raise RuntimeError(f"API key missing for {provider}")

        final_prompt = prompt
        if schema:
            final_prompt += f"\n\nReturn ONLY raw JSON matching:\n{json.dumps(schema.model_json_schema())}"

        kwargs = {"response_format": {"type": "json_object"}} if (schema and provider == "groq") else {}
        res = client.chat.completions.create(
            model=model_id,
            messages=[{"role": "user", "content": final_prompt}],
            **kwargs,
        )
        return (res.choices[0].message.content or ""), sources

    def ask(self, prompt: str, schema=None, code_only: bool = False, use_search: bool = False) -> LLMResponse:
        failed_attempts = []

        for idx, target in enumerate(self.route):
            #enumerate is used make a temporary variable with index without the need to use range(len()) and indexing.
            
            provider, model_id = target.split(":", 1) if ":" in target else ("gemini", target)
            try:
                text, sources = self._call_provider(provider, model_id, prompt, schema, use_search)
                if not text.strip():
                    raise ValueError("Empty response")

                if schema:
                    data = schema.model_validate_json(self._clean(text))
                else:
                    data = self._clean(text) if code_only else text.strip()

                if idx > 0:
                    logger.warning(f"[Fallback Active] Succeeded with {target} after failing: {failed_attempts}")

                return LLMResponse(
                    data=data,
                    model_used=target,
                    fallback_triggered=(idx > 0),
                    failed_attempts=failed_attempts,
                    sources=sources,
                )

            except Exception as e:
                err_msg = f"{target} -> {type(e).__name__}: {e}"
                failed_attempts.append(err_msg)
                logger.warning(f"[LLMRouter] {err_msg}")

        raise RuntimeError(f"All models failed: {failed_attempts}")