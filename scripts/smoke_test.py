from __future__ import annotations

import asyncio
import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[1]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from groq import AsyncGroq
from hindsight_client import Hindsight

from backend.app.config import get_settings


async def smoke_test() -> int:
    settings = get_settings()
    print("=== DéjàOps Phase 1 Connectivity Smoke Test ===")
    print(f"Hindsight Base URL: {settings.hindsight_base_url}")
    print(f"Hindsight Bank ID:  {settings.hindsight_bank_id}")
    print(f"Groq Primary Model: {settings.groq_primary_model}")
    print(f"Groq Fallback:      {settings.groq_fallback_model}")

    if not settings.hindsight_api_key or settings.hindsight_api_key.startswith("hs_your_"):
        print("[FAIL] HINDSIGHT_API_KEY is missing or placeholder in .env")
        return 1
    if not settings.groq_api_key or settings.groq_api_key.startswith("gsk_your_"):
        print("[FAIL] GROQ_API_KEY is missing or placeholder in .env")
        return 1

    # 1. Test Hindsight Cloud connectivity + bank check
    hs = Hindsight(
        base_url=settings.hindsight_base_url,
        api_key=settings.hindsight_api_key,
        timeout=settings.hindsight_timeout_seconds,
    )
    try:
        version = await hs.aget_version()
        print(f"[PASS] Hindsight connected: {version}")
        bank = await hs.acreate_bank(
            bank_id=settings.hindsight_bank_id,
            name="Northwind Pay SRE",
            mission="Institutional memory of this SRE team: incidents, root causes, what fixed them, what failed.",
            disposition_skepticism=4,
            enable_observations=True,
        )
        print(f"[PASS] Bank ensured: {bank.bank_id} (name={bank.name})")
    except Exception as exc:
        print(f"[FAIL] Hindsight check failed: {exc}")
        return 1
    finally:
        await hs.aclose()

    # 2. Test Groq connectivity (primary + fallback)
    gclient = AsyncGroq(api_key=settings.groq_api_key, timeout=settings.groq_timeout_seconds)
    for model in (settings.groq_primary_model, settings.groq_fallback_model):
        try:
            resp = await gclient.chat.completions.create(
                model=model,
                messages=[{"role": "user", "content": "Reply with exactly: OK"}],
                max_completion_tokens=256,
                temperature=0.0,
            )
            text = (resp.choices[0].message.content or "").strip()
            print(f"[PASS] Groq {model} responded: {text!r}")
        except Exception as exc:
            print(f"[FAIL] Groq {model} failed: {exc}")
            return 1
    await gclient.close()

    print("=== All Phase 1 smoke checks PASSED ===")
    return 0


if __name__ == "__main__":
    raise SystemExit(asyncio.run(smoke_test()))
