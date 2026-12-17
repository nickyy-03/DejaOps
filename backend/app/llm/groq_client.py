from __future__ import annotations

import asyncio
import json
import re
from typing import Any, Callable, Dict, List, Optional, Tuple, Type, TypeVar

from groq import AsyncGroq
from pydantic import BaseModel

from backend.app.config import Settings, get_settings
from backend.app.errors import ConfigurationError, LLMGenerationError
from backend.app.logging import get_logger

logger = get_logger(__name__)

T = TypeVar("T", bound=BaseModel)

_THINK_RE = re.compile(r"<think>.*?</think>", re.DOTALL | re.IGNORECASE)
_FENCE_RE = re.compile(r"```(?:json)?\s*(.*?)```", re.DOTALL | re.IGNORECASE)
_TRAILING_COMMA_RE = re.compile(r",(\s*[}\]])")


def repair_json_text(raw: str) -> str:
    """Repair common LLM JSON output defects: <think> blocks, markdown fences, prose wrappers, trailing commas."""
    text = (raw or "").strip()
    text = _THINK_RE.sub("", text).strip()

    fence_match = _FENCE_RE.search(text)
    if fence_match:
        text = fence_match.group(1).strip()

    start = text.find("{")
    end = text.rfind("}")
    if start != -1 and end != -1 and end > start:
        text = text[start : end + 1]

    text = _TRAILING_COMMA_RE.sub(r"\1", text)
    return text


def parse_and_validate_json(raw: str, schema: Type[T]) -> T:
    """Parse possibly malformed JSON into a validated Pydantic model."""
    repaired = repair_json_text(raw)
    data = json.loads(repaired)
    return schema.model_validate(data)


class ResilientGroqClient:
    """Async Groq client with tool-calling support, exponential backoff, JSON repair, and model fallback."""

    def __init__(self, settings: Optional[Settings] = None, client: Optional[AsyncGroq] = None) -> None:
        self.settings = settings or get_settings()
        self._external_client = client
        self._client: Optional[AsyncGroq] = client

    def _get_client(self) -> AsyncGroq:
        if self._client is not None:
            return self._client
        if not self.settings.groq_api_key or self.settings.groq_api_key.startswith("gsk_your_"):
            raise ConfigurationError("GROQ_API_KEY is not configured in .env")
        self._client = AsyncGroq(
            api_key=self.settings.groq_api_key,
            timeout=self.settings.groq_timeout_seconds,
            max_retries=0,
        )
        return self._client

    async def close(self) -> None:
        if self._client is not None and self._external_client is None:
            await self._client.close()
            self._client = None

    def model_candidates(self) -> List[str]:
        ordered = [
            self.settings.groq_primary_model,
            self.settings.groq_fallback_model,
            "qwen/qwen3.8-27b",
            "openai/gpt-oss-20b",
        ]
        deduped: List[str] = []
        for m in ordered:
            if m and m not in deduped:
                deduped.append(m)
        return deduped

    async def generate_structured(
        self,
        *,
        system_prompt: str,
        user_prompt: str,
        schema: Type[T],
        tools: Optional[List[Dict[str, Any]]] = None,
        tool_handlers: Optional[Dict[str, Callable[..., Any]]] = None,
        temperature: float = 0.2,
        max_completion_tokens: int = 1100,
    ) -> Tuple[T, str]:
        """Call Groq with retries + tool-call loop + JSON repair + fallback model.

        Returns (validated_pydantic_model, model_name_used).
        Raises LLMGenerationError if all candidate models fail.
        """
        client = self._get_client()
        candidates = self.model_candidates()
        errors: List[str] = []

        for model_name in candidates:
            for attempt in range(self.settings.groq_max_retries):
                try:
                    messages: List[Dict[str, Any]] = [
                        {"role": "system", "content": system_prompt},
                        {"role": "user", "content": user_prompt},
                    ]
                    raw_text = await self._run_with_tools(
                        client=client,
                        model_name=model_name,
                        messages=messages,
                        tools=tools,
                        tool_handlers=tool_handlers,
                        temperature=temperature,
                        max_completion_tokens=max_completion_tokens,
                    )
                    parsed = parse_and_validate_json(raw_text, schema)
                    return parsed, model_name
                except Exception as exc:
                    err_str = str(exc)
                    errors.append(f"{model_name}[attempt {attempt + 1}]: {err_str}")
                    logger.warning(
                        "groq_attempt_failed",
                        model=model_name,
                        attempt=attempt + 1,
                        error=err_str[:220],
                    )
                    # Do not retry 404 model_not_found; on rate limits, wait briefly only if short, else switch model
                    if "model_not_found" in err_str or "does not exist" in err_str:
                        break
                    if "rate_limit_exceeded" in err_str or "429" in err_str:
                        m_wait = re.search(r"try again in\s+(\d+(?:\.\d+)?)s", err_str, re.I)
                        if m_wait and float(m_wait.group(1)) <= 3.5 and attempt == 0:
                            await asyncio.sleep(float(m_wait.group(1)) + 0.3)
                            continue
                        break
                    if attempt < self.settings.groq_max_retries - 1:
                        await asyncio.sleep(0.6 * (2 ** attempt))

        raise LLMGenerationError("All Groq models failed: " + " | ".join(errors[-4:]))

    async def _run_with_tools(
        self,
        *,
        client: AsyncGroq,
        model_name: str,
        messages: List[Dict[str, Any]],
        tools: Optional[List[Dict[str, Any]]],
        tool_handlers: Optional[Dict[str, Callable[..., Any]]],
        temperature: float,
        max_completion_tokens: int,
    ) -> str:
        """Execute chat completion with up to 3 tool-call rounds, handling tool_use_failed gracefully."""
        use_tools = bool(tools and tool_handlers)
        for _round in range(3):
            kwargs: Dict[str, Any] = {
                "model": model_name,
                "messages": messages,
                "temperature": temperature,
                "max_completion_tokens": max_completion_tokens,
            }
            if model_name.startswith("openai/gpt-oss"):
                kwargs["reasoning_effort"] = "low"
                if not use_tools:
                    kwargs["response_format"] = {"type": "json_object"}
            if use_tools:
                kwargs["tools"] = tools
                kwargs["tool_choice"] = "auto"

            try:
                resp = await client.chat.completions.create(**kwargs)
            except Exception as exc:
                # If Groq raises tool_use_failed / 400 on tool calling, retry round without tools
                if use_tools and ("tool_use_failed" in str(exc) or "tool" in str(exc).lower()):
                    logger.warning("groq_tool_call_fallback_no_tools", model=model_name, error=str(exc)[:180])
                    use_tools = False
                    kwargs.pop("tools", None)
                    kwargs.pop("tool_choice", None)
                    resp = await client.chat.completions.create(**kwargs)
                else:
                    raise

            msg = resp.choices[0].message
            tool_calls = getattr(msg, "tool_calls", None)
            if use_tools and tool_calls:
                messages.append(
                    {
                        "role": "assistant",
                        "content": msg.content or "",
                        "tool_calls": [
                            {
                                "id": tc.id,
                                "type": "function",
                                "function": {
                                    "name": tc.function.name,
                                    "arguments": tc.function.arguments,
                                },
                            }
                            for tc in tool_calls
                        ],
                    }
                )
                for tc in tool_calls:
                    fn_name = tc.function.name
                    handler = (tool_handlers or {}).get(fn_name)
                    try:
                        args = json.loads(repair_json_text(tc.function.arguments or "{}"))
                    except Exception:
                        args = {}
                    if handler is None:
                        result_obj: Any = {"error": f"Unknown tool: {fn_name}"}
                    else:
                        result = handler(**args)
                        if asyncio.iscoroutine(result):
                            result = await result
                        result_obj = result
                    messages.append(
                        {
                            "role": "tool",
                            "tool_call_id": tc.id,
                            "name": fn_name,
                            "content": json.dumps(result_obj, default=str),
                        }
                    )
                continue

            content = (msg.content or "").strip()
            if not content:
                raise ValueError("Empty completion content returned by model")
            return content

        raise ValueError("Exceeded maximum tool-call rounds without final JSON answer")
