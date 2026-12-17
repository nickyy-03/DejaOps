from __future__ import annotations

from typing import Any, Dict, List, Literal, Optional
from pydantic import BaseModel, Field


Severity = Literal["SEV1", "SEV2", "SEV3"]
OutcomeStatus = Literal["worked", "failed", "partially"]


class TimelineNote(BaseModel):
    timestamp: str
    author: str
    channel: str = "#inc-war-room"
    message: str


class MetricSnapshot(BaseModel):
    p99_latency_ms: float
    error_rate_pct: float
    cpu_pct: float
    memory_pct: float
    extra: Dict[str, Any] = Field(default_factory=dict)


class IncidentRecord(BaseModel):
    incident_id: str
    title: str
    service: str
    severity: Severity
    env: str = "prod"
    root_cause_slug: str
    root_cause_summary: str
    symptoms: str
    error_signature: str
    error_logs: str
    metrics: MetricSnapshot
    timeline: List[TimelineNote] = Field(default_factory=list)
    runbook_used: Optional[str] = None
    runbook_outcome: Optional[OutcomeStatus] = None
    failed_attempts: List[str] = Field(default_factory=list)
    resolution: str
    time_to_resolve_min: int
    engineer: str
    related_deploy_id: Optional[str] = None
    occurred_at: str
    resolved_at: str
    status: Literal["open", "mitigated", "resolved"] = "resolved"


class DeploymentEvent(BaseModel):
    deploy_id: str
    service: str
    version: str
    change_summary: str
    author: str
    env: str = "prod"
    deployed_at: str
    day_of_week: str
    followed_by_incident_id: Optional[str] = None
    rolled_back: bool = False


class Runbook(BaseModel):
    runbook_id: str
    title: str
    service: str
    risk_level: Literal["low", "medium", "high", "destructive"]
    summary: str
    steps: List[str]
    historical_warnings: Optional[str] = None


class DemoAlert(BaseModel):
    alert_number: int
    alert_id: str
    title: str
    service: str
    severity: Severity
    env: str = "prod"
    alert_text: str
    error_logs: str
    metrics: MetricSnapshot
    recent_deploy_hint: Optional[str] = None
    is_hero: bool = False
    replay_stage: Optional[Literal["early", "mid", "mature"]] = None
    expected_trap_runbook: Optional[str] = None
    recommended_fix_hint: Optional[str] = None


class RecalledMemoryItem(BaseModel):
    id: str
    text: str
    memory_type: str = "world"  # world | experience | observation
    date: Optional[str] = None
    source_incident_id: Optional[str] = None
    document_id: Optional[str] = None
    context: Optional[str] = None
    tags: List[str] = Field(default_factory=list)
    score: Optional[float] = None
    retrieval_pass: str = "semantic"  # semantic | temporal


class RankedAction(BaseModel):
    rank: int
    action: str
    runbook_id: Optional[str] = None
    rationale: str
    cited_incidents: List[str] = Field(default_factory=list)
    success_count: int = 0
    failure_count: int = 0
    is_destructive: bool = False
    warning: Optional[str] = None


class DoNotDoWarning(BaseModel):
    runbook_id: str
    action: str
    reason: str
    cited_incidents: List[str] = Field(default_factory=list)
    failure_rate_text: str = ""


class AgentBriefing(BaseModel):
    mode: Literal["memory_on", "memory_off"]
    model_used: str
    degraded: bool = False
    degraded_reason: Optional[str] = None
    memory_status: Literal["online", "cold_start", "updating", "unavailable"] = "online"
    service: str
    severity: Severity
    error_signature: str
    likely_root_cause: str
    confidence: float = Field(ge=0.0, le=1.0)
    ranked_actions: List[RankedAction] = Field(default_factory=list)
    do_not_do: List[DoNotDoWarning] = Field(default_factory=list)
    who_fixed_last_time: Optional[str] = None
    deploy_correlation: Optional[str] = None
    recalled_memories: List[RecalledMemoryItem] = Field(default_factory=list)
    reflect_summary: Optional[str] = None
    latency_ms: int = 0


class ActiveIncident(BaseModel):
    incident_id: str
    alert_id: Optional[str] = None
    title: str
    service: str
    severity: Severity
    env: str = "prod"
    alert_text: str
    error_logs: str
    error_signature: str
    metrics: Optional[MetricSnapshot] = None
    created_at: str
    status: Literal["open", "feedback_recorded", "resolved"] = "open"
    memory_on_briefing: Optional[AgentBriefing] = None
    memory_off_briefing: Optional[AgentBriefing] = None
    feedback_history: List[Dict[str, Any]] = Field(default_factory=list)
    post_mortem: Optional[Dict[str, Any]] = None
