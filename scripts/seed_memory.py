from __future__ import annotations

import asyncio
import sys
from pathlib import Path
from typing import Any, Dict, List

ROOT_DIR = Path(__file__).resolve().parents[1]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from backend.app.config import get_settings
from backend.app.data.repository import DataRepository
from backend.app.data.schemas import DeploymentEvent, IncidentRecord, Runbook
from backend.app.memory.hindsight_service import HindsightService


def format_incident_memory(inc: IncidentRecord) -> str:
    failed_text = " | ".join(inc.failed_attempts) if inc.failed_attempts else "None"
    timeline_text = " ; ".join(f"[{t.author}] {t.message}" for t in inc.timeline)
    return (
        f"Incident {inc.incident_id} ({inc.severity}) on service {inc.service} at {inc.occurred_at}. "
        f"Title: {inc.title}. "
        f"Symptoms: {inc.symptoms} "
        f"Error Signature: {inc.error_signature}. "
        f"Error Logs: {inc.error_logs} "
        f"Metrics: p99={inc.metrics.p99_latency_ms}ms, error_rate={inc.metrics.error_rate_pct}%, "
        f"cpu={inc.metrics.cpu_pct}%, mem={inc.metrics.memory_pct}%. "
        f"Related Deploy: {inc.related_deploy_id or 'None'}. "
        f"Root Cause: {inc.root_cause_summary} "
        f"Runbook Used: {inc.runbook_used} (Outcome: {inc.runbook_outcome}). "
        f"Failed Attempts: {failed_text}. "
        f"Final Resolution: {inc.resolution} "
        f"Time to Resolve: {inc.time_to_resolve_min} minutes. "
        f"Resolved by Engineer: {inc.engineer}. "
        f"Slack Timeline: {timeline_text}"
    )


def format_deployment_memory(dep: DeploymentEvent) -> str:
    outcome = (
        f"FOLLOWED BY INCIDENT {dep.followed_by_incident_id} (ROLLED BACK={dep.rolled_back})"
        if dep.followed_by_incident_id
        else "No incident followed this deployment."
    )
    return (
        f"Deployment {dep.deploy_id} on {dep.service} version {dep.version} "
        f"at {dep.deployed_at} ({dep.day_of_week}) by {dep.author}. "
        f"Change: {dep.change_summary}. Outcome: {outcome}"
    )


def format_runbook_memory(rb: Runbook) -> str:
    steps = " -> ".join(rb.steps)
    warn = f" Historical Warning: {rb.historical_warnings}" if rb.historical_warnings else ""
    return (
        f"Runbook {rb.runbook_id}: {rb.title} (Service: {rb.service}, Risk: {rb.risk_level}). "
        f"Summary: {rb.summary} Steps: {steps}.{warn}"
    )


async def seed_all(refresh_models: bool = True) -> int:
    settings = get_settings()
    repo = DataRepository(settings.data_dir)
    hs = HindsightService(settings=settings)

    incidents = repo.list_historical_incidents()
    deployments = repo.list_deployments()
    runbooks = repo.list_runbooks()

    if not incidents:
        print("[FAIL] No synthetic data found in /data. Run scripts/generate_data.py first.")
        return 1

    print("=== DéjàOps Hindsight Memory Seeder ===")
    print(f"Target bank: {settings.hindsight_bank_id} @ {settings.hindsight_base_url}")

    bank_info = await hs.ensure_bank()
    print(f"[1/5] Bank & directives configured: {bank_info['bank_id']}")

    # Retain Runbooks
    print(f"[2/5] Retaining {len(runbooks)} runbooks (including trap RB-12)...")
    total_redactions = 0
    for rb in runbooks:
        res = await hs.retain_item(
            content=format_runbook_memory(rb),
            document_id=f"runbook-{rb.runbook_id.lower()}",
            context="northwind-pay sre runbook catalog",
            tags=[f"service:{rb.service}", "scope:runbook", "env:prod"],
            timestamp="2025-12-15T00:00:00Z",
        )
        total_redactions += res["redactions"]

    # Retain Deployments
    print(f"[3/5] Retaining {len(deployments)} deployments...")
    for idx, dep in enumerate(deployments, start=1):
        tags = [f"service:{dep.service}", "scope:deploy", f"day:{dep.day_of_week.lower()}", "env:prod"]
        if dep.followed_by_incident_id:
            tags.append("deploy_regression:true")
        res = await hs.retain_item(
            content=format_deployment_memory(dep),
            document_id=f"deploy-{dep.deploy_id.lower()}",
            context="production deployment audit log",
            tags=tags,
            timestamp=dep.deployed_at,
        )
        total_redactions += res["redactions"]
        if idx % 10 == 0 or idx == len(deployments):
            print(f"      Retained {idx}/{len(deployments)} deployments")

    # Retain Historical Incidents + Explicit Outcome Memories for RB-12 failures
    print(f"[4/5] Retaining {len(incidents)} historical incidents & runbook outcome records...")
    for idx, inc in enumerate(incidents, start=1):
        res = await hs.retain_item(
            content=format_incident_memory(inc),
            document_id=inc.incident_id.lower(),
            context=f"historical incident {inc.incident_id}",
            tags=[
                f"service:{inc.service}",
                f"severity:{inc.severity}",
                f"root_cause:{inc.root_cause_slug}",
                "scope:incident",
                f"env:{inc.env}",
            ],
            timestamp=inc.occurred_at,
        )
        total_redactions += res["redactions"]

        # Retain explicit runbook outcome records for failed attempts & resolutions
        if inc.failed_attempts:
            outcome_text = (
                f"Runbook outcome feedback for {inc.incident_id} ({inc.service}, {inc.occurred_at}): "
                + " ".join(inc.failed_attempts)
                + f" What actually fixed {inc.incident_id}: {inc.resolution} (Engineer: {inc.engineer}, TTR: {inc.time_to_resolve_min}m)."
            )
            await hs.retain_item(
                content=outcome_text,
                document_id=f"outcome-{inc.incident_id.lower()}-failed",
                context="engineer runbook outcome feedback",
                tags=[
                    f"service:{inc.service}",
                    f"severity:{inc.severity}",
                    f"root_cause:{inc.root_cause_slug}",
                    "scope:outcome",
                    "outcome:failed",
                    f"env:{inc.env}",
                ],
                timestamp=inc.resolved_at,
            )

        if idx % 10 == 0 or idx == len(incidents):
            print(f"      Retained {idx}/{len(incidents)} incidents")

    print(f"      Pre-retain redactor scrubbed {total_redactions} sensitive secrets/tokens/URLs.")

    # Create & refresh mental models
    print("[5/5] Creating/refreshing Hindsight Mental Models...")
    mm_results = await hs.ensure_mental_models(refresh=refresh_models)
    for mm in mm_results:
        print(f"      Mental Model '{mm['name']}': {mm['status']}")

    # Verification Recall Query for the Hero Alert
    print("\n=== Verification Recall Check (HikariPool-1 / RB-12 Trap) ===")
    memories, status = await hs.recall_for_alert(
        alert_text="checkout-api p99 latency > 4s, errors: HikariPool-1 - Connection is not available",
        service="checkout-api",
        error_signature="HikariPool-1 - Connection is not available",
    )
    print(f"Memory Status: {status} | Retrieved {len(memories)} memories")
    for m in memories[:6]:
        print(f"  - [{m.memory_type}] ({m.date or 'n/a'}) {m.source_incident_id or m.document_id}: {m.text[:140]}...")

    await hs.close()
    print("=== Seeding Complete ===")
    return 0


if __name__ == "__main__":
    raise SystemExit(asyncio.run(seed_all()))
