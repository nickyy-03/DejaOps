from __future__ import annotations

from typing import Optional

from fastapi import APIRouter, Depends, Request
from pydantic import BaseModel, Field

from backend.app.data.schemas import OutcomeStatus, Severity
from backend.app.errors import NotFoundError
from backend.app.services.incident_service import IncidentService

router = APIRouter(prefix="/api", tags=["dejaops"])


def get_incident_service(request: Request) -> IncidentService:
    return request.app.state.incident_service


class IngestAlertRequest(BaseModel):
    title: Optional[str] = None
    alert_text: str = Field(..., min_length=3)
    error_logs: str = ""
    service: Optional[str] = None
    severity: Optional[Severity] = None
    recent_deploy_hint: Optional[str] = None
    run_comparison: bool = True


class SimulateAlertRequest(BaseModel):
    alert_number: Optional[int] = None
    hero: bool = False


class FeedbackRequest(BaseModel):
    outcome: OutcomeStatus
    runbook_id: Optional[str] = None
    action_taken: Optional[str] = None
    notes: str = ""
    time_to_resolve_min: int = Field(default=15, ge=1, le=1440)
    engineer: str = "On-Call SRE"


class ResolveRequest(BaseModel):
    resolution_notes: str = ""
    engineer: str = "On-Call SRE"


@router.get("/dashboard/overview")
async def get_overview(svc: IncidentService = Depends(get_incident_service)) -> dict:
    """Return active incidents, historical incidents, deployments, runbooks, and scripted demo alerts."""
    active = svc.repo.list_active_incidents()
    historical = svc.repo.list_historical_incidents()
    deployments = svc.repo.list_deployments()
    runbooks = svc.repo.list_runbooks()
    demo_alerts = svc.repo.list_demo_alerts()
    return {
        "active_incidents": [a.model_dump() for a in active],
        "historical_incidents": [h.model_dump() for h in reversed(historical)],
        "deployments": [d.model_dump() for d in reversed(deployments)],
        "runbooks": [r.model_dump() for r in runbooks],
        "demo_alerts": [d.model_dump() for d in demo_alerts],
    }


@router.post("/alerts/ingest")
async def ingest_alert(
    payload: IngestAlertRequest,
    svc: IncidentService = Depends(get_incident_service),
) -> dict:
    incident = await svc.ingest_alert(
        title=payload.title,
        alert_text=payload.alert_text,
        error_logs=payload.error_logs,
        service=payload.service,
        severity=payload.severity,
        recent_deploy_hint=payload.recent_deploy_hint,
        run_comparison=payload.run_comparison,
    )
    return {"incident": incident.model_dump()}


@router.post("/alerts/simulate")
async def simulate_alert(
    payload: SimulateAlertRequest,
    svc: IncidentService = Depends(get_incident_service),
) -> dict:
    incident = await svc.simulate_demo_alert(alert_number=payload.alert_number, hero=payload.hero)
    return {"incident": incident.model_dump()}


@router.get("/incidents/{incident_id}")
async def get_incident(
    incident_id: str,
    svc: IncidentService = Depends(get_incident_service),
) -> dict:
    inc = svc.repo.get_active_incident(incident_id)
    if inc:
        return {"kind": "active", "incident": inc.model_dump()}
    for hist in svc.repo.list_historical_incidents():
        if hist.incident_id == incident_id:
            return {"kind": "historical", "incident": hist.model_dump()}
    raise NotFoundError(f"Incident {incident_id} not found")


@router.post("/incidents/{incident_id}/compare")
async def rerun_comparison(
    incident_id: str,
    svc: IncidentService = Depends(get_incident_service),
) -> dict:
    inc = await svc.rerun_comparison(incident_id)
    return {"incident": inc.model_dump()}


@router.post("/incidents/{incident_id}/feedback")
async def submit_feedback(
    incident_id: str,
    payload: FeedbackRequest,
    svc: IncidentService = Depends(get_incident_service),
) -> dict:
    res = await svc.submit_feedback(
        incident_id=incident_id,
        outcome=payload.outcome,
        runbook_id=payload.runbook_id,
        action_taken=payload.action_taken,
        notes=payload.notes,
        time_to_resolve_min=payload.time_to_resolve_min,
        engineer=payload.engineer,
    )
    return {
        "incident": res["incident"].model_dump(),
        "retained": res["retained"],
        "memory_status": res["memory_status"],
    }


@router.post("/incidents/{incident_id}/resolve")
async def resolve_incident(
    incident_id: str,
    payload: ResolveRequest,
    svc: IncidentService = Depends(get_incident_service),
) -> dict:
    inc = await svc.resolve_incident(
        incident_id=incident_id,
        resolution_notes=payload.resolution_notes,
        engineer=payload.engineer,
    )
    return {"incident": inc.model_dump()}


@router.get("/memory/learned")
async def get_learned_memory(svc: IncidentService = Depends(get_incident_service)) -> dict:
    return await svc.hindsight.get_learned_insights()


@router.post("/memory/refresh")
async def refresh_memory(svc: IncidentService = Depends(get_incident_service)) -> dict:
    models = await svc.hindsight.ensure_mental_models(refresh=True)
    return {"status": "refreshing", "mental_models": models}


@router.get("/memory/operations/{operation_id}")
async def check_operation_status(
    operation_id: str,
    svc: IncidentService = Depends(get_incident_service),
) -> dict:
    status = await svc.hindsight.poll_operation(operation_id, timeout_s=1.0)
    return {"operation_id": operation_id, "status": status}


@router.get("/learning-curve/replay")
async def learning_curve_replay(svc: IncidentService = Depends(get_incident_service)) -> dict:
    return await svc.replay_learning_curve()
