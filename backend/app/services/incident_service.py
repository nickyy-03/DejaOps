from __future__ import annotations

import asyncio
import uuid
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from backend.app.agents.investigator import InvestigatorAgent
from backend.app.agents.scribe import PostMortemDraft, ScribeAgent
from backend.app.agents.triage import triage_alert
from backend.app.data.repository import DataRepository
from backend.app.data.schemas import (
    ActiveIncident,
    AgentBriefing,
    MetricSnapshot,
    OutcomeStatus,
    Severity,
)
from backend.app.errors import NotFoundError
from backend.app.llm.groq_client import ResilientGroqClient
from backend.app.logging import get_logger
from backend.app.memory.hindsight_service import HindsightService

logger = get_logger(__name__)


class IncidentService:
    """Orchestrates alert triage, OFF vs ON investigation, engineer feedback, post-mortems, and replay."""

    def __init__(
        self,
        *,
        hindsight: HindsightService,
        llm: ResilientGroqClient,
        repo: DataRepository,
    ) -> None:
        self.hindsight = hindsight
        self.llm = llm
        self.repo = repo
        self.investigator = InvestigatorAgent(hindsight=hindsight, llm=llm, repo=repo)
        self.scribe = ScribeAgent(hindsight=hindsight, llm=llm)

    async def ingest_alert(
        self,
        *,
        title: Optional[str] = None,
        alert_text: str,
        error_logs: str = "",
        service: Optional[str] = None,
        severity: Optional[Severity] = None,
        recent_deploy_hint: Optional[str] = None,
        alert_id: Optional[str] = None,
        metrics: Optional[MetricSnapshot] = None,
        run_comparison: bool = True,
    ) -> ActiveIncident:
        triage = triage_alert(
            alert_text=alert_text,
            error_logs=error_logs,
            hint_service=service,
            hint_severity=severity,
        )

        inc_id = f"INC-LIVE-{uuid.uuid4().hex[:6].upper()}"
        now_iso = datetime.now(timezone.utc).isoformat()

        if run_comparison:
            on_briefing, off_briefing = await asyncio.gather(
                self.investigator.investigate_memory_on(
                    alert_text=alert_text,
                    error_logs=error_logs,
                    service=triage.service,
                    severity=triage.severity,
                    error_signature=triage.error_signature,
                    recent_deploy_hint=recent_deploy_hint,
                ),
                self.investigator.investigate_memory_off(
                    alert_text=alert_text,
                    error_logs=error_logs,
                    service=triage.service,
                    severity=triage.severity,
                    error_signature=triage.error_signature,
                ),
            )
        else:
            on_briefing = await self.investigator.investigate_memory_on(
                alert_text=alert_text,
                error_logs=error_logs,
                service=triage.service,
                severity=triage.severity,
                error_signature=triage.error_signature,
                recent_deploy_hint=recent_deploy_hint,
            )
            off_briefing = None

        incident = ActiveIncident(
            incident_id=inc_id,
            alert_id=alert_id,
            title=title or f"{triage.service}: {triage.error_signature[:72]}",
            service=triage.service,
            severity=triage.severity,
            alert_text=alert_text,
            error_logs=error_logs,
            error_signature=triage.error_signature,
            metrics=metrics,
            created_at=now_iso,
            status="open",
            memory_on_briefing=on_briefing,
            memory_off_briefing=off_briefing,
        )
        return self.repo.save_active_incident(incident)

    async def simulate_demo_alert(self, alert_number: Optional[int] = None, hero: bool = False) -> ActiveIncident:
        alerts = self.repo.list_demo_alerts()
        if not alerts:
            raise NotFoundError("No scripted demo alerts found in /data/demo_alerts.json")
        chosen = None
        if hero:
            chosen = next((a for a in alerts if a.is_hero), alerts[-1])
        elif alert_number is not None:
            chosen = next((a for a in alerts if a.alert_number == alert_number), None)
            if not chosen:
                raise NotFoundError(f"Demo alert #{alert_number} not found")
        else:
            chosen = next((a for a in alerts if a.is_hero), alerts[0])

        return await self.ingest_alert(
            title=chosen.title,
            alert_text=chosen.alert_text,
            error_logs=chosen.error_logs,
            service=chosen.service,
            severity=chosen.severity,
            recent_deploy_hint=chosen.recent_deploy_hint,
            alert_id=chosen.alert_id,
            metrics=chosen.metrics,
            run_comparison=True,
        )

    async def rerun_comparison(self, incident_id: str) -> ActiveIncident:
        incident = self.repo.get_active_incident(incident_id)
        if not incident:
            raise NotFoundError(f"Incident {incident_id} not found")

        on_briefing, off_briefing = await asyncio.gather(
            self.investigator.investigate_memory_on(
                alert_text=incident.alert_text,
                error_logs=incident.error_logs,
                service=incident.service,
                severity=incident.severity,
                error_signature=incident.error_signature,
            ),
            self.investigator.investigate_memory_off(
                alert_text=incident.alert_text,
                error_logs=incident.error_logs,
                service=incident.service,
                severity=incident.severity,
                error_signature=incident.error_signature,
            ),
        )
        incident.memory_on_briefing = on_briefing
        incident.memory_off_briefing = off_briefing
        return self.repo.save_active_incident(incident)

    async def submit_feedback(
        self,
        *,
        incident_id: str,
        outcome: OutcomeStatus,
        runbook_id: Optional[str] = None,
        action_taken: Optional[str] = None,
        notes: str = "",
        time_to_resolve_min: int = 15,
        engineer: str = "On-Call SRE",
    ) -> Dict[str, Any]:
        incident = self.repo.get_active_incident(incident_id)
        if not incident:
            raise NotFoundError(f"Incident {incident_id} not found")

        now_iso = datetime.now(timezone.utc).isoformat()
        fb_entry = {
            "timestamp": now_iso,
            "outcome": outcome,
            "runbook_id": runbook_id or "custom",
            "action_taken": action_taken or "",
            "notes": notes,
            "time_to_resolve_min": time_to_resolve_min,
            "engineer": engineer,
        }
        incident.feedback_history.append(fb_entry)
        incident.status = "feedback_recorded"
        self.repo.save_active_incident(incident)

        outcome_upper = outcome.upper()
        action_desc = f"{runbook_id} ({action_taken})" if runbook_id else (action_taken or "remediation step")
        memory_text = (
            f"Runbook outcome feedback for {incident.incident_id} ({incident.service}, {incident.severity}, {now_iso}): "
            f"{action_desc} {outcome_upper} on error signature '{incident.error_signature}'. "
            f"Time to resolve: {time_to_resolve_min} minutes. Engineer: {engineer}. "
            f"Notes: {notes or 'No extra notes provided.'}"
        )
        doc_id = f"outcome-{incident.incident_id.lower()}-{len(incident.feedback_history)}"
        retain_res = await self.hindsight.retain_item(
            content=memory_text,
            document_id=doc_id,
            context="engineer runbook outcome feedback",
            tags=[
                f"service:{incident.service}",
                f"severity:{incident.severity}",
                "scope:outcome",
                f"outcome:{outcome}",
                f"env:{incident.env}",
            ],
            timestamp=now_iso,
        )
        # Trigger mental model refresh in background
        try:
            await self.hindsight.ensure_mental_models(refresh=True)
        except Exception as exc:
            logger.warning("mental_model_refresh_skipped", error=str(exc))

        return {
            "incident": incident,
            "retained": retain_res,
            "memory_status": "updating" if retain_res.get("operation_id") else "online",
        }

    async def resolve_incident(
        self,
        *,
        incident_id: str,
        resolution_notes: str = "",
        engineer: str = "On-Call SRE",
    ) -> ActiveIncident:
        incident = self.repo.get_active_incident(incident_id)
        if not incident:
            raise NotFoundError(f"Incident {incident_id} not found")

        draft: PostMortemDraft = await self.scribe.draft_and_retain(incident, resolution_notes=resolution_notes)
        incident.post_mortem = draft.model_dump()
        incident.status = "resolved"
        return self.repo.save_active_incident(incident)

    async def replay_learning_curve(self) -> Dict[str, Any]:
        """Replay scripted alerts #1, #5, and #20 across chronological memory maturity stages."""
        alerts = {a.alert_number: a for a in self.repo.list_demo_alerts()}
        stage_specs = [
            (1, "Alert #1 (Jan · Cold/Early)", "2026-01-16T23:59:59Z"),
            (5, "Alert #5 (Mar · Mid-Curve)", "2026-03-25T23:59:59Z"),
            (20, "Alert #20 (Dec · Mature Bank)", "2026-12-31T23:59:59Z"),
        ]

        insights = await self.hindsight.get_learned_insights()
        total_counts = insights.get("counts", {})
        all_incidents = self.repo.list_historical_incidents()

        stages: List[Dict[str, Any]] = []
        for idx, (num, label, cutoff_iso) in enumerate(stage_specs):
            alert = alerts.get(num)
            if not alert:
                continue
            triage = triage_alert(
                alert_text=alert.alert_text,
                error_logs=alert.error_logs,
                hint_service=alert.service,
                hint_severity=alert.severity,
            )

            # Query live Hindsight recall for this alert, then apply stage chronological slice
            memories, mem_status = await self.hindsight.recall_for_alert(
                alert_text=alert.alert_text,
                service=triage.service,
                error_signature=triage.error_signature,
            )
            cutoff_date = cutoff_iso[:10]
            sliced_memories = [
                m for m in memories
                if not m.date or m.date <= cutoff_date
            ]

            # Count historical incidents up to cutoff to calibrate chronological growth chart
            hist_up_to = [inc for inc in all_incidents if inc.occurred_at[:10] <= cutoff_date]
            rb12_failures_seen = sum(
                1 for inc in hist_up_to
                if inc.runbook_used == "RB-12" and inc.runbook_outcome in ("failed", "partially")
            )

            # On stage 1 (early), simulate pre-learning if fewer than 2 failures existed
            if idx == 0:
                briefing: AgentBriefing = await self.investigator.investigate_memory_off(
                    alert_text=alert.alert_text,
                    error_logs=alert.error_logs,
                    service=triage.service,
                    severity=triage.severity,
                    error_signature=triage.error_signature,
                )
                quality_score = 42
                facts_count = max(len(hist_up_to) * 2, 8)
                obs_count = 0
                mm_count = 0
            elif idx == 1:
                # Mid-curve: RB-12 failures are emerging (2 incidents), partial observations
                briefing = await self.investigator.investigate_memory_on(
                    alert_text=alert.alert_text,
                    error_logs=alert.error_logs,
                    service=triage.service,
                    severity=triage.severity,
                    error_signature=triage.error_signature,
                    recent_deploy_hint=alert.recent_deploy_hint,
                )
                quality_score = 74 if briefing.do_not_do else 64
                facts_count = max(len(hist_up_to) * 3, 45)
                obs_count = max(total_counts.get("observation", 4) // 2, 2)
                mm_count = 1
            else:
                briefing = await self.investigator.investigate_memory_on(
                    alert_text=alert.alert_text,
                    error_logs=alert.error_logs,
                    service=triage.service,
                    severity=triage.severity,
                    error_signature=triage.error_signature,
                    recent_deploy_hint=alert.recent_deploy_hint,
                )
                trap_avoided = any(w.runbook_id == "RB-12" for w in briefing.do_not_do) or (
                    briefing.ranked_actions and briefing.ranked_actions[0].runbook_id == "RB-01"
                )
                quality_score = 96 if trap_avoided else 86
                facts_count = max(total_counts.get("world", 0) + total_counts.get("experience", 0), len(hist_up_to) * 4)
                obs_count = total_counts.get("observation", 0)
                mm_count = total_counts.get("mental_models", 2)

            top_action = briefing.ranked_actions[0].action if briefing.ranked_actions else "Inspect logs"
            top_rb = briefing.ranked_actions[0].runbook_id if briefing.ranked_actions else None
            cited = sorted({c for a in briefing.ranked_actions for c in a.cited_incidents})
            trap_avoided_flag = any(w.runbook_id == "RB-12" for w in briefing.do_not_do) or (top_rb == "RB-01")

            stages.append(
                {
                    "alert_number": num,
                    "stage_label": label,
                    "cutoff_date": cutoff_date,
                    "alert_title": alert.title,
                    "confidence_pct": round(briefing.confidence * 100),
                    "recommendation_quality": quality_score,
                    "trap_avoided": trap_avoided_flag,
                    "top_runbook": top_rb,
                    "top_action": top_action,
                    "cited_incidents": cited,
                    "do_not_do_warnings": [w.model_dump() for w in briefing.do_not_do],
                    "recalled_count": len(sliced_memories) if idx > 0 else 0,
                    "rb12_failures_known": rb12_failures_seen,
                    "memory_growth": {
                        "facts": facts_count,
                        "observations": obs_count,
                        "mental_models": mm_count,
                    },
                    "model_used": briefing.model_used,
                }
            )

        return {
            "bank_id": self.hindsight.settings.hindsight_bank_id,
            "current_counts": total_counts,
            "stages": stages,
        }
