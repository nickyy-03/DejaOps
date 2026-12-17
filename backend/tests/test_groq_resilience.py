from __future__ import annotations

from types import SimpleNamespace
from typing import Any, List

import pytest
from pydantic import BaseModel

from backend.app.config import Settings
from backend.app.errors import LLMGenerationError
from backend.app.llm.groq_client import ResilientGroqClient, parse_and_validate_json, repair_json_text


class _SampleSchema(BaseModel):
    root_cause: str
    score: int


def test_repair_json_handles_think_fences_and_trailing_commas() -> None:
    raw = """<think>Analyzing incident...</think>
    Here is your JSON:
    ```json
    {
      "root_cause": "HikariPool exhausted",
      "score": 95,
    }
    ```"""
    repaired = repair_json_text(raw)
    parsed = parse_and_validate_json(repaired, _SampleSchema)
    assert parsed.root_cause == "HikariPool exhausted"
    assert parsed.score == 95


class _FakeCompletions:
    def __init__(self, handler):
        self._handler = handler

    async def create(self, **kwargs):
        return await self._handler(**kwargs)


class _FakeGroqClient:
    def __init__(self, handler):
        self.chat = SimpleNamespace(completions=_FakeCompletions(handler))


@pytest.mark.asyncio
async def test_fallback_from_primary_to_secondary_model() -> None:
    calls: List[str] = []

    async def handler(**kwargs: Any):
        model = kwargs["model"]
        calls.append(model)
        if model == "openai/gpt-oss-120b":
            raise RuntimeError("tool_use_failed: primary rate limited")
        return SimpleNamespace(
            choices=[
                SimpleNamespace(
                    message=SimpleNamespace(
                        content='<think>ok</think>{"root_cause": "Fallback worked", "score": 88}',
                        tool_calls=None,
                    )
                )
            ]
        )

    settings = Settings(
        groq_api_key="gsk_test_dummy",
        groq_primary_model="openai/gpt-oss-120b",
        groq_fallback_model="qwen/qwen3.8-27b",
        groq_max_retries=2,
    )
    llm = ResilientGroqClient(settings=settings, client=_FakeGroqClient(handler))
    parsed, used_model = await llm.generate_structured(
        system_prompt="Return JSON",
        user_prompt="Test",
        schema=_SampleSchema,
    )
    assert parsed.root_cause == "Fallback worked"
    assert used_model == "qwen/qwen3.8-27b"
    assert calls.count("openai/gpt-oss-120b") == 2


@pytest.mark.asyncio
async def test_all_models_fail_raises_domain_error() -> None:
    async def handler(**kwargs: Any):
        raise RuntimeError("503 upstream down")

    settings = Settings(
        groq_api_key="gsk_test_dummy",
        groq_primary_model="openai/gpt-oss-120b",
        groq_fallback_model="qwen/qwen3.8-27b",
        groq_max_retries=1,
    )
    llm = ResilientGroqClient(settings=settings, client=_FakeGroqClient(handler))
    with pytest.raises(LLMGenerationError):
        await llm.generate_structured(
            system_prompt="Return JSON",
            user_prompt="Test",
            schema=_SampleSchema,
        )
