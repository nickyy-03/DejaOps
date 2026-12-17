from __future__ import annotations

import pytest

from backend.app.config import get_settings
from backend.app.memory.hindsight_service import HindsightService


@pytest.mark.asyncio
async def test_unavailable_hindsight_degrades_gracefully() -> None:
    settings = get_settings().model_copy(
        update={
            "hindsight_base_url": "http://127.0.0.1:59999",
            "hindsight_api_key": "hs_invalid",
            "hindsight_timeout_seconds": 1.0,
        }
    )
    hs = HindsightService(settings=settings)
    memories, status = await hs.recall_for_alert(
        alert_text="checkout-api HikariPool-1 - Connection is not available",
        service="checkout-api",
        error_signature="HikariPool-1 - Connection is not available",
    )
    await hs.close()
    assert memories == []
    assert status == "unavailable"


@pytest.mark.asyncio
async def test_live_hindsight_recall_surfaces_rb12_trap() -> None:
    settings = get_settings()
    if not settings.hindsight_api_key or settings.hindsight_api_key.startswith("hs_your_"):
        pytest.skip("HINDSIGHT_API_KEY not configured")

    hs = HindsightService(settings=settings)
    try:
        memories, status = await hs.recall_for_alert(
            alert_text="checkout-api p99 latency > 4s, errors: HikariPool-1 - Connection is not available",
            service="checkout-api",
            error_signature="HikariPool-1 - Connection is not available",
        )
        assert status in ("online", "updating")
        assert len(memories) >= 1
        joined = " ".join(m.text for m in memories)
        assert "HikariPool" in joined or "RB-12" in joined or "INC-" in joined
    finally:
        await hs.close()
