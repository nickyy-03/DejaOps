from __future__ import annotations

import asyncio
import re
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional, Tuple

from hindsight_client import Hindsight

from backend.app.config import Settings, get_settings
from backend.app.data.schemas import RecalledMemoryItem
from backend.app.errors import ConfigurationError, MemoryOperationError, MemoryUnavailableError
from backend.app.logging import get_logger
from backend.app.memory.redactor import redact_sensitive_text

logger = get_logger(__name__)

_INC_ID_RE = re.compile(r"\bINC-\d{3,6}\b")

BANK_MISSION = (
    "Institutional memory of this SRE team: incidents, root causes, "
    "what fixed them, what failed."
)

BANK_DIRECTIVES = [
    {
        "name": "cite-incident-ids",
        "content": (
            "Always cite exact incident IDs (for example INC-2210, INC-2398) "
            "for every root cause claim, action recommendation, or historical reference."
        ),
        "priority": 10,
    },
    {
        "name": "warn-destructive-actions",
        "content": (
            "Never recommend destructive actions (dropping data, truncating tables, "
            "or force-restarting production databases such as payments-db via RB-12) "
            "without an explicit warning citing past failure rates and consequences."
        ),
        "priority": 10,
    },
    {
        "name": "never-fabricate-incidents",
        "content": (
            "Never fabricate incident IDs, metrics, runbook outcomes, or engineer names. "
            "If memory contains no matching evidence, state clearly that no historical match exists."
        ),
        "priority": 10,
    },
]

MENTAL_MODEL_SPECS = [
    {
        "id": "recurring-root-causes-per-service",
        "name": "Recurring root causes per service",
        "source_query": (
            "Summarize all recurring root causes per service at Northwind Pay "
            "(checkout-api, payments-db, auth-service, redis-cache, kafka-ledger, notification-worker), "
            "including deployment timing patterns (such as Friday deploys), cited incident IDs, and frequency."
        ),
    },
    {
        "id": "runbook-reliability-scoreboard",
        "name": "Runbook reliability scoreboard",
        "source_query": (
            "Compile a runbook reliability scoreboard for RB-01 through RB-12 showing worked vs failed vs "
            "partially-worked counts, cited incident IDs, and explicit warnings against runbooks that repeatedly failed (especially RB-12)."
        ),
    },
]


class HindsightService:
    """Async wrapper around hindsight_client.Hindsight with redaction, polling, and graceful degradation."""

    def __init__(self, settings: Optional[Settings] = None, client: Optional[Hindsight] = None) -> None:
        self.settings = settings or get_settings()
        self._external_client = client
        self._client: Optional[Hindsight] = client

    def _get_client(self) -> Hindsight:
        if self._client is not None:
            return self._client
        if not self.settings.hindsight_api_key or self.settings.hindsight_api_key.startswith("hs_your_"):
            raise ConfigurationError("HINDSIGHT_API_KEY is not configured in .env")
        self._client = Hindsight(
            base_url=self.settings.hindsight_base_url,
            api_key=self.settings.hindsight_api_key,
            timeout=self.settings.hindsight_timeout_seconds,
            max_attempts=3,
        )
        return self._client

    async def close(self) -> None:
        if self._client is not None and self._external_client is None:
            await self._client.aclose()
            self._client = None

    async def ensure_bank(self) -> Dict[str, Any]:
        """Create or update the northwind-sre bank, disposition, mission, directives, and mental models."""
        try:
            client = self._get_client()
            bank_id = self.settings.hindsight_bank_id
            bank = await client.acreate_bank(
                bank_id=bank_id,
                name="Northwind Pay SRE",
                mission=BANK_MISSION,
                disposition_skepticism=4,
                disposition_literalism=4,
                disposition_empathy=2,
                enable_observations=True,
                observations_mission=(
                    "Consolidate recurring incident root causes, deploy-triggered regressions, "
                    "and runbook success/failure rates across Northwind Pay services."
                ),
            )

            existing_directives = await client.alist_directives(bank_id=bank_id)
            existing_names = {
                getattr(d, "name", None) or (d.get("name") if isinstance(d, dict) else None)
                for d in (getattr(existing_directives, "items", None) or existing_directives or [])
            }
            for directive in BANK_DIRECTIVES:
                if directive["name"] not in existing_names:
                    await client.acreate_directive(
                        bank_id=bank_id,
                        name=directive["name"],
                        content=directive["content"],
                        priority=directive["priority"],
                        is_active=True,
                    )

            return {"bank_id": bank.bank_id, "name": bank.name, "mission": BANK_MISSION}
        except ConfigurationError:
            raise
        except Exception as exc:
            logger.error("hindsight_ensure_bank_failed", error=str(exc))
            raise MemoryUnavailableError(f"Failed to connect to Hindsight bank: {exc}") from exc

    async def ensure_mental_models(self, refresh: bool = False) -> List[Dict[str, Any]]:
        """Ensure the two required mental models exist and optionally trigger refresh."""
        try:
            client = self._get_client()
            bank_id = self.settings.hindsight_bank_id
            existing_resp = await client.alist_mental_models(bank_id=bank_id, detail="full")
            existing_items = getattr(existing_resp, "items", None) or []
            by_id: Dict[str, Any] = {}
            by_name: Dict[str, Any] = {}
            for item in existing_items:
                item_id = getattr(item, "id", None) or (item.get("id") if isinstance(item, dict) else None)
                item_name = getattr(item, "name", None) or (item.get("name") if isinstance(item, dict) else None)
                if item_id:
                    by_id[str(item_id)] = item
                if item_name:
                    by_name[str(item_name)] = item

            results: List[Dict[str, Any]] = []
            for spec in MENTAL_MODEL_SPECS:
                existing = by_id.get(spec["id"]) or by_name.get(spec["name"])
                if existing is None:
                    created = await client.acreate_mental_model(
                        bank_id=bank_id,
                        id=spec["id"],
                        name=spec["name"],
                        source_query=spec["source_query"],
                        trigger={"refresh_after_consolidation": True},
                    )
                    op_id = getattr(created, "operation_id", None)
                    results.append({"id": spec["id"], "name": spec["name"], "status": "created", "operation_id": op_id})
                else:
                    mm_id = getattr(existing, "id", None) or spec["id"]
                    if refresh:
                        ref = await client.arefresh_mental_model(bank_id=bank_id, mental_model_id=str(mm_id))
                        op_id = getattr(ref, "operation_id", None)
                        results.append({"id": str(mm_id), "name": spec["name"], "status": "refreshing", "operation_id": op_id})
                    else:
                        results.append({"id": str(mm_id), "name": spec["name"], "status": "exists"})
            return results
        except Exception as exc:
            logger.error("hindsight_mental_models_failed", error=str(exc))
            raise MemoryOperationError(f"Mental model setup failed: {exc}") from exc

    async def retain_item(
        self,
        *,
        content: str,
        document_id: str,
        context: str,
        tags: List[str],
        timestamp: Optional[str] = None,
        retain_async: bool = False,
    ) -> Dict[str, Any]:
        """Redact secrets/PII and retain a single memory item idempotently using document_id."""
        clean_content, redactions = redact_sensitive_text(content)
        if redactions:
            logger.info("redacted_before_retain", document_id=document_id, redactions=redactions)

        try:
            client = self._get_client()
            resp = await client.aretain(
                bank_id=self.settings.hindsight_bank_id,
                content=clean_content,
                document_id=document_id,
                context=context,
                tags=tags,
                timestamp=timestamp or datetime.now(timezone.utc).isoformat(),
                retain_async=retain_async,
            )
            return {
                "success": bool(resp.success),
                "document_id": document_id,
                "operation_id": resp.operation_id,
                "operation_ids": resp.operation_ids or [],
                "redactions": redactions,
            }
        except Exception as exc:
            logger.error("hindsight_retain_failed", document_id=document_id, error=str(exc))
            raise MemoryOperationError(f"Failed to retain {document_id}: {exc}") from exc

    async def retain_batch(
        self,
        items: List[Dict[str, Any]],
        *,
        document_id: Optional[str] = None,
        document_tags: Optional[List[str]] = None,
        retain_async: bool = False,
    ) -> Dict[str, Any]:
        """Redact sensitive text on every batch item and retain via aretain_batch."""
        sanitized_items: List[Dict[str, Any]] = []
        total_redactions = 0
        for item in items:
            copy_item = dict(item)
            clean_text, count = redact_sensitive_text(str(copy_item.get("content", "")))
            copy_item["content"] = clean_text
            total_redactions += count
            sanitized_items.append(copy_item)

        try:
            client = self._get_client()
            resp = await client.aretain_batch(
                bank_id=self.settings.hindsight_bank_id,
                items=sanitized_items,
                document_id=document_id,
                document_tags=document_tags,
                retain_async=retain_async,
            )
            return {
                "success": bool(resp.success),
                "items_count": resp.items_count,
                "operation_id": resp.operation_id,
                "operation_ids": resp.operation_ids or [],
                "redactions": total_redactions,
            }
        except Exception as exc:
            logger.error("hindsight_retain_batch_failed", error=str(exc))
            raise MemoryOperationError(f"Failed batch retain: {exc}") from exc

    def _to_recalled_item(self, r: Any, retrieval_pass: str) -> RecalledMemoryItem:
        text = getattr(r, "text", "") or ""
        doc_id = getattr(r, "document_id", None)
        tags = list(getattr(r, "tags", None) or [])
        occurred = getattr(r, "occurred_start", None) or getattr(r, "mentioned_at", None)
        date_str = str(occurred)[:10] if occurred else None

        inc_match = _INC_ID_RE.search(text) or (_INC_ID_RE.search(doc_id) if doc_id else None)
        if not inc_match and doc_id and doc_id.lower().startswith("inc-"):
            source_inc = doc_id.upper()
        elif inc_match:
            source_inc = inc_match.group(0)
        else:
            source_inc = None

        scores = getattr(r, "scores", None)
        score_val: Optional[float] = None
        if isinstance(scores, dict):
            for key in ("combined", "rerank", "semantic", "score"):
                if key in scores and isinstance(scores[key], (int, float)):
                    score_val = round(float(scores[key]), 4)
                    break

        return RecalledMemoryItem(
            id=str(getattr(r, "id", "")),
            text=text,
            memory_type=str(getattr(r, "type", "world") or "world"),
            date=date_str,
            source_incident_id=source_inc,
            document_id=doc_id,
            context=getattr(r, "context", None),
            tags=tags,
            score=score_val,
            retrieval_pass=retrieval_pass,
        )

    async def recall_for_alert(
        self,
        *,
        alert_text: str,
        service: str,
        error_signature: str,
    ) -> Tuple[List[RecalledMemoryItem], str]:
        """Run dual-pass recall (semantic high-budget + 90-day temporal/deploy pass).

        Returns (memories, memory_status) where memory_status is 'online', 'cold_start', 'updating', or 'unavailable'.
        """
        try:
            client = self._get_client()
            bank_id = self.settings.hindsight_bank_id
            primary_query = f"[{service}] {alert_text}\nError signature: {error_signature}"
            temporal_query = (
                f"Similar incidents in the last 90 days and recent deployment regressions "
                f"for {service} involving {error_signature} or failed runbooks"
            )

            pass1_coro = client.arecall(
                bank_id=bank_id,
                query=primary_query,
                budget="high",
                max_tokens=4096,
                tags=[f"service:{service}", "scope:runbook", "scope:outcome"],
                tags_match="any",
                types=["world", "experience", "observation"],
            )
            pass2_coro = client.arecall(
                bank_id=bank_id,
                query=temporal_query,
                budget="mid",
                max_tokens=2048,
                types=["world", "experience", "observation"],
            )

            pass1, pass2 = await asyncio.gather(pass1_coro, pass2_coro)

            merged: Dict[str, RecalledMemoryItem] = {}
            for item in (pass1.results or []):
                mapped = self._to_recalled_item(item, "semantic")
                merged[mapped.id] = mapped
            for item in (pass2.results or []):
                mapped = self._to_recalled_item(item, "temporal_90d")
                if mapped.id not in merged:
                    merged[mapped.id] = mapped

            items = list(merged.values())
            if not items:
                # Check if bank is genuinely empty (cold start)
                mem_check = await client.alist_memories(bank_id=bank_id, limit=1)
                if (mem_check.total or 0) == 0:
                    return [], "cold_start"
            # Check if pending background consolidation / retain ops exist
            pending = await self.has_pending_operations()
            return items, ("updating" if pending else "online")
        except Exception as exc:
            logger.warning("hindsight_recall_unavailable", error=str(exc))
            return [], "unavailable"

    async def reflect_for_alert(
        self,
        *,
        alert_text: str,
        service: str,
        error_signature: str,
        recent_deploy_hint: Optional[str] = None,
    ) -> Optional[str]:
        """Use Hindsight reflect (directives + disposition skepticism=4 + mental models) for grounded synthesis."""
        try:
            client = self._get_client()
            query = (
                f"Active incident on service '{service}': {alert_text}\n"
                f"Error signature: {error_signature}\n"
                f"Recent deploy signal: {recent_deploy_hint or 'unknown'}\n\n"
                "Synthesize: (1) most likely root cause with cited incident IDs, "
                "(2) top 3 ranked remediation actions with success/failure counts and cited incident IDs, "
                "(3) any runbooks we MUST NOT run based on past failures, and "
                "(4) who fixed similar incidents last time."
            )
            resp = await client.areflect(
                bank_id=self.settings.hindsight_bank_id,
                query=query,
                budget="mid",
                context=f"on-call triage for {service}",
                apply_all_directives=True,
            )
            return (resp.text or "").strip() or None
        except Exception as exc:
            logger.warning("hindsight_reflect_unavailable", error=str(exc))
            return None

    async def has_pending_operations(self) -> bool:
        try:
            client = self._get_client()
            ops = await client.operations.list_operations(
                bank_id=self.settings.hindsight_bank_id,
                status="pending",
                limit=5,
            )
            items = getattr(ops, "items", None) or getattr(ops, "operations", None) or []
            return len(items) > 0
        except Exception:
            return False

    async def poll_operation(self, operation_id: str, timeout_s: float = 10.0) -> str:
        """Poll a Hindsight async operation briefly; returns status ('completed', 'pending', 'failed', 'timeout')."""
        if not operation_id:
            return "completed"
        client = self._get_client()
        deadline = asyncio.get_running_loop().time() + timeout_s
        while asyncio.get_running_loop().time() < deadline:
            try:
                status_obj = await client.operations.get_operation_status(
                    bank_id=self.settings.hindsight_bank_id,
                    operation_id=operation_id,
                )
                status = str(getattr(status_obj, "status", "pending")).lower()
                if status in ("completed", "failed", "cancelled"):
                    return status
            except Exception:
                return "unknown"
            await asyncio.sleep(1.0)
        return "pending"

    async def get_learned_insights(self) -> Dict[str, Any]:
        """Return mental models, consolidated observations, directives, and memory counts."""
        try:
            client = self._get_client()
            bank_id = self.settings.hindsight_bank_id

            mm_resp, obs_resp, world_resp, exp_resp, dir_resp, pending = await asyncio.gather(
                client.alist_mental_models(bank_id=bank_id, detail="full"),
                client.alist_memories(bank_id=bank_id, type="observation", limit=50),
                client.alist_memories(bank_id=bank_id, type="world", limit=1),
                client.alist_memories(bank_id=bank_id, type="experience", limit=1),
                client.alist_directives(bank_id=bank_id),
                self.has_pending_operations(),
            )

            mental_models = []
            for mm in (getattr(mm_resp, "items", None) or []):
                mental_models.append(
                    {
                        "id": getattr(mm, "id", ""),
                        "name": getattr(mm, "name", ""),
                        "source_query": getattr(mm, "source_query", ""),
                        "content": getattr(mm, "content", None) or "Consolidating mental model...",
                        "last_refreshed_at": str(getattr(mm, "last_refreshed_at", "") or ""),
                    }
                )

            observations = []
            for obs in (getattr(obs_resp, "items", None) or []):
                observations.append(
                    {
                        "id": str(getattr(obs, "id", "")),
                        "text": getattr(obs, "text", ""),
                        "tags": list(getattr(obs, "tags", None) or []),
                        "created_at": str(getattr(obs, "created_at", "") or ""),
                    }
                )

            directives = []
            raw_dirs = getattr(dir_resp, "items", None) or dir_resp or []
            for d in raw_dirs:
                directives.append(
                    {
                        "name": getattr(d, "name", None) or (d.get("name") if isinstance(d, dict) else ""),
                        "content": getattr(d, "content", None) or (d.get("content") if isinstance(d, dict) else ""),
                    }
                )

            return {
                "status": "updating" if pending else "online",
                "bank_id": bank_id,
                "mission": BANK_MISSION,
                "skepticism": 4,
                "counts": {
                    "world": int(getattr(world_resp, "total", 0) or 0),
                    "experience": int(getattr(exp_resp, "total", 0) or 0),
                    "observation": int(getattr(obs_resp, "total", 0) or 0),
                    "mental_models": len(mental_models),
                },
                "directives": directives,
                "mental_models": mental_models,
                "observations": observations,
            }
        except Exception as exc:
            logger.warning("hindsight_insights_unavailable", error=str(exc))
            return {
                "status": "unavailable",
                "bank_id": self.settings.hindsight_bank_id,
                "mission": BANK_MISSION,
                "skepticism": 4,
                "counts": {"world": 0, "experience": 0, "observation": 0, "mental_models": 0},
                "directives": [],
                "mental_models": [],
                "observations": [],
                "error": str(exc),
            }
