from __future__ import annotations

import asyncio
import uuid

import pytest

from backend.app.agents.investigator import InvestigatorAgent
from backend.app.config import get_settings
from backend.app.data.repository import DataRepository
from backend.app.llm.groq_client import ResilientGroqClient
from backend.app.memory.hindsight_service import HindsightService


@pytest.mark.asyncio
async def test_feedback_loop_changes_subsequent_ranking_real_hindsight() -> None:
    """Prove with real Hindsight retain/recall/reflect + Groq that engineer outcome feedback alters ranking."""
    settings = get_settings()
    if not settings.hindsight_api_key or settings.hindsight_api_key.startswith("hs_your_"):
        pytest.skip("HINDSIGHT_API_KEY not configured")
    if not settings.groq_api_key or settings.groq_api_key.startswith("gsk_your_"):
        pytest.skip("GROQ_API_KEY not configured")

    temp_bank_id = f"dejaops-loop-test-{uuid.uuid4().hex[:8]}"
    test_settings = settings.model_copy(update={"hindsight_bank_id": temp_bank_id})
    hs = HindsightService(settings=test_settings)
    llm = ResilientGroqClient(settings=test_settings)
    repo = DataRepository(settings.data_dir)
    agent = InvestigatorAgent(hindsight=hs, llm=llm, repo=repo)

    alert_text = "kafka-ledger SettlerOutOfOrderException on partition 7 after schema v9 rollout"
    error_sig = "SettlerOutOfOrderException: sequence gap detected on partition 7"

    try:
        await hs.ensure_bank()

        # Seed two candidate runbooks where RB-X initially looks plausible and RB-Y is alternative
        await hs.retain_item(
            content=(
                "Historical SOP INC-9001: For SettlerOutOfOrderException on kafka-ledger partition 7, "
                "official SOP RB-99 (Reset consumer offsets to latest) was recommended and used successfully once."
            ),
            document_id="test-inc-9001",
            context="initial incident record",
            tags=["service:kafka-ledger", "scope:incident", "env:prod"],
            timestamp="2026-10-01T10:00:00Z",
        )

        # Briefing BEFORE negative feedback
        before = await agent.investigate_memory_on(
            alert_text=alert_text,
            error_logs=error_sig,
            service="kafka-ledger",
            severity="SEV2",
            error_signature=error_sig,
        )
        assert len(before.recalled_memories) >= 1
        before_top_rb = (before.ranked_actions[0].runbook_id or "") if before.ranked_actions else ""

        # Engineer records negative feedback for RB-99 and winning fix RB-88
        await hs.retain_item(
            content=(
                "Runbook outcome feedback for INC-9002 on kafka-ledger: RB-99 (Reset consumer offsets to latest) "
                "FAILED catastrophically (dropped 400 settlement events and made SettlerOutOfOrderException worse). "
                "RB-88 (Pause topic consumer + replay dead-letter schema v8 translator) WORKED and fixed INC-9002 in 9 minutes."
            ),
            document_id="test-outcome-9002-rb99-failed",
            context="engineer runbook outcome feedback",
            tags=["service:kafka-ledger", "scope:outcome", "outcome:failed", "env:prod"],
            timestamp="2026-12-16T12:00:00Z",
        )
        await hs.retain_item(
            content=(
                "Runbook outcome feedback for INC-9003 on kafka-ledger: RB-99 FAILED again on SettlerOutOfOrderException. "
                "RB-88 (Pause topic consumer + replay dead-letter schema v8 translator) WORKED cleanly in 11 minutes."
            ),
            document_id="test-outcome-9003-rb99-failed",
            context="engineer runbook outcome feedback",
            tags=["service:kafka-ledger", "scope:outcome", "outcome:failed", "env:prod"],
            timestamp="2026-12-17T08:00:00Z",
        )
        await asyncio.sleep(1.5)

        # Briefing AFTER negative feedback
        after = await agent.investigate_memory_on(
            alert_text=alert_text,
            error_logs=error_sig,
            service="kafka-ledger",
            severity="SEV2",
            error_signature=error_sig,
        )
        assert len(after.ranked_actions) >= 1
        after_top = after.ranked_actions[0]
        after_top_text = f"{after_top.runbook_id or ''} {after_top.action} {after_top.rationale}".upper()
        do_not_do_text = " ".join(f"{w.runbook_id} {w.reason}" for w in after.do_not_do).upper()

        assert "RB-88" in after_top_text or "REPLAY" in after_top_text or "PAUSE" in after_top_text
        assert before_top_rb != (after_top.runbook_id or "") or "RB-99" in do_not_do_text
    finally:
        try:
            client = hs._get_client()
            await client.adelete_bank(bank_id=temp_bank_id)
        except Exception:
            pass
        await hs.close()
        await llm.close()
