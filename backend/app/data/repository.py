from __future__ import annotations

import json
from pathlib import Path
from typing import List, Optional

from backend.app.config import get_settings
from backend.app.data.schemas import (
    ActiveIncident,
    DemoAlert,
    DeploymentEvent,
    IncidentRecord,
    Runbook,
)


class DataRepository:
    """Loads synthetic Northwind Pay SRE datasets and persists runtime active incidents."""

    def __init__(self, data_dir: Optional[Path] = None) -> None:
        self.data_dir = data_dir or get_settings().data_dir
        self.active_file = self.data_dir / "active_incidents.json"

    def _read_json(self, filename: str) -> list:
        path = self.data_dir / filename
        if not path.exists():
            return []
        with path.open("r", encoding="utf-8") as f:
            return json.load(f)

    def _write_json(self, path: Path, payload: list) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("w", encoding="utf-8") as f:
            json.dump(payload, f, indent=2)

    def list_historical_incidents(self) -> List[IncidentRecord]:
        return [IncidentRecord.model_validate(item) for item in self._read_json("incidents.json")]

    def list_deployments(self) -> List[DeploymentEvent]:
        return [DeploymentEvent.model_validate(item) for item in self._read_json("deployments.json")]

    def list_runbooks(self) -> List[Runbook]:
        return [Runbook.model_validate(item) for item in self._read_json("runbooks.json")]

    def list_demo_alerts(self) -> List[DemoAlert]:
        return [DemoAlert.model_validate(item) for item in self._read_json("demo_alerts.json")]

    def get_demo_alert(self, alert_number: int) -> Optional[DemoAlert]:
        for alert in self.list_demo_alerts():
            if alert.alert_number == alert_number:
                return alert
        return None

    def list_active_incidents(self) -> List[ActiveIncident]:
        if not self.active_file.exists():
            return []
        with self.active_file.open("r", encoding="utf-8") as f:
            raw = json.load(f)
        return [ActiveIncident.model_validate(item) for item in raw]

    def get_active_incident(self, incident_id: str) -> Optional[ActiveIncident]:
        for inc in self.list_active_incidents():
            if inc.incident_id == incident_id:
                return inc
        return None

    def save_active_incident(self, incident: ActiveIncident) -> ActiveIncident:
        items = self.list_active_incidents()
        updated = False
        for idx, existing in enumerate(items):
            if existing.incident_id == incident.incident_id:
                items[idx] = incident
                updated = True
                break
        if not updated:
            items.insert(0, incident)
        self._write_json(self.active_file, [i.model_dump() for i in items])
        return incident
