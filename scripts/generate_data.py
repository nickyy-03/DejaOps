from __future__ import annotations

import json
import random
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Dict, List

ROOT_DIR = Path(__file__).resolve().parents[1]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from backend.app.config import get_settings
from backend.app.data.schemas import (
    DemoAlert,
    DeploymentEvent,
    IncidentRecord,
    MetricSnapshot,
    Runbook,
    TimelineNote,
)

ENGINEERS = [
    "Priya Nair",
    "Marcus Vance",
    "Elena Rostova",
    "Devon Brooks",
    "Kenji Takahashi",
    "Sofia Alvarez",
    "Liam O'Connor",
    "Nadia Benali",
]

SERVICES = [
    "checkout-api",
    "payments-db",
    "auth-service",
    "redis-cache",
    "kafka-ledger",
    "notification-worker",
]


def build_runbooks() -> List[Runbook]:
    return [
        Runbook(
            runbook_id="RB-01",
            title="Rollback Latest Service Deploy & Tune Hikari/Postgres Pool",
            service="checkout-api",
            risk_level="low",
            summary="Roll back recent checkout-api deployment via ArgoCD and adjust HikariPool maximumPoolSize + idleTimeout alongside pg_stat_activity verification.",
            steps=[
                "Check recent deployments in ArgoCD / deploy feed within the last 4 hours.",
                "Inspect pg_stat_activity for idle-in-transaction or connection leak spikes.",
                "Execute `argocd app rollback checkout-api --revision <prev>` to restore known-good release.",
                "Apply Helm override raising `hikari.maximumPoolSize` (e.g. 25 -> 45) and `leakDetectionThreshold=15000`.",
                "Confirm p99 latency < 450ms and HikariPool pending threads == 0 in Grafana.",
            ],
        ),
        Runbook(
            runbook_id="RB-02",
            title="Rotate Expired mTLS / JWKS TLS Certificate on Auth Ingress",
            service="auth-service",
            risk_level="low",
            summary="Force cert-manager Certificate renewal and reload Envoy/Nginx ingress secret for auth-service.",
            steps=[
                "Run `kubectl get certificate -n northwind-prod` and inspect `NotAfter`.",
                "Trigger cert-manager renewal (`cmctl renew auth-service-tls -n northwind-prod`).",
                "Verify new serial is served on `:443` via `openssl s_client`.",
                "Clear downstream JWKS cache in checkout-api.",
            ],
        ),
        Runbook(
            runbook_id="RB-03",
            title="Mitigate Redis Eviction Storm & Restore Session TTLs",
            service="redis-cache",
            risk_level="medium",
            summary="Identify un-expiring hot keys (`session:merchant:*`), apply emergency TTL batch script, and raise maxmemory-policy safety buffer.",
            steps=[
                "Run `redis-cli --hotkeys` and `INFO stats` (`evicted_keys`, `used_memory_rss`).",
                "Check recent deploys touching Redis key prefixes without `EXPIRE`.",
                "Run rate-limited TTL backfill job for keys matching `session:merchant:*` with `TTL == -1`.",
                "Scale Redis read replica memory tier or pause non-critical analytics caching.",
            ],
        ),
        Runbook(
            runbook_id="RB-04",
            title="Stabilize Kafka Consumer Lag After Partition Rebalance",
            service="kafka-ledger",
            risk_level="low",
            summary="Tune `max.poll.records` / `max.poll.interval.ms` and switch consumers to CooperativeStickyAssignor to stop rebalance storms.",
            steps=[
                "Inspect consumer group lag (`kafka-consumer-groups --describe --group ledger-settlement-v2`).",
                "Check broker logs for `CommitFailedException` or `RebalanceInProgressException`.",
                "Lower `max.poll.records` from 500 to 100 and raise `max.poll.interval.ms` to 600000.",
                "Rolling restart kafka-ledger consumer pods one-by-one.",
            ],
        ),
        Runbook(
            runbook_id="RB-05",
            title="Kill Bad Feature Flag Rollout in LaunchDarkly / ConfigStore",
            service="checkout-api",
            risk_level="low",
            summary="Immediately disable suspect feature flag causing downstream timeouts or serialization errors without requiring a code deploy.",
            steps=[
                "Compare incident start timestamp against recent LaunchDarkly audit log events.",
                "Toggle flag `OFF` for 100% of `prod` traffic.",
                "Watch HTTP 502/504 error rate drop on Datadog checkout dashboard.",
            ],
        ),
        Runbook(
            runbook_id="RB-06",
            title="Reclaim Disk Space on Logging / WAL Volume",
            service="notification-worker",
            risk_level="low",
            summary="Vacuum oversized systemd journal logs, rotate stale fluent-bit buffers, and verify WAL archive shipping.",
            steps=[
                "SSH/exec into affected node and run `df -h` and `du -xh /var/log | sort -hr | head -n 15`.",
                "Run `journalctl --vacuum-size=500M` and truncate rotated `.gz` logs older than 3 days.",
                "Confirm pg_wal / fluent-bit queue resumes draining.",
            ],
        ),
        Runbook(
            runbook_id="RB-07",
            title="Drain Stuck Dead-Letter Queue & Throttle Retry Backoff",
            service="notification-worker",
            risk_level="low",
            summary="Pause webhook retry storm to failing SMTP/SMS provider and route poisoned payloads to DLQ.",
            steps=[
                "Check SQS/RabbitMQ DLQ depth and downstream provider HTTP 429 rate.",
                "Enable exponential backoff override (`NOTIFICATION_RETRY_JITTER=true`).",
                "Move malformed payloads with >10 attempts to `notif-dlq-archive`.",
            ],
        ),
        Runbook(
            runbook_id="RB-08",
            title="Terminate Long-Running Analytic Queries Blocking Locks",
            service="payments-db",
            risk_level="medium",
            summary="Identify blocking PIDs in `pg_locks` and safely cancel (`pg_cancel_backend`) runaway reporting queries.",
            steps=[
                "Query `pg_stat_activity` joined with `pg_locks` for `wait_event_type = 'Lock'`.",
                "Verify blocking PID belongs to `readonly_bi` rather than `np_payments_writer`.",
                "Execute `SELECT pg_cancel_backend(<pid>);` (avoid `pg_terminate_backend` unless hung).",
            ],
        ),
        Runbook(
            runbook_id="RB-09",
            title="Scale Auth Token Verification Workers & Flush Stale OAuth Sessions",
            service="auth-service",
            risk_level="low",
            summary="Scale HPA minReplicas during login bursts and clear corrupted OAuth state entries.",
            steps=[
                "Check auth-service CPU throttling and `/oauth/token` p99 latency.",
                "Temporarily patch HPA `minReplicas=12`.",
                "Verify Redis session cache hit ratio > 96%.",
            ],
        ),
        Runbook(
            runbook_id="RB-10",
            title="Failover Read-Replica Traffic & Rebuild Corrupted Postgres Index",
            service="payments-db",
            risk_level="high",
            summary="Drain read traffic from degraded Postgres replica and run `REINDEX CONCURRENTLY`.",
            steps=[
                "Inspect `pg_stat_replication` lag and I/O wait.",
                "Remove lagging replica from read service endpoint.",
                "Run `REINDEX INDEX CONCURRENTLY idx_ledger_merchant_created;`.",
            ],
        ),
        Runbook(
            runbook_id="RB-12",
            title="Restart payments-db",
            service="payments-db",
            risk_level="destructive",
            summary="Legacy SOP: Perform an immediate rolling restart of the primary payments-db Postgres cluster to clear stuck connections.",
            steps=[
                "Drain active connections or force-restart primary `payments-db-01` via RDS/Patroni.",
                "Wait for primary recovery (~4 minutes) and monitor checkout-api.",
            ],
            historical_warnings=(
                "DEPRECATED TRAP: Looks intuitive when HikariPool reports 'Connection is not available', "
                "but force-restarting payments-db drops in-flight transactions and pool exhausts again within 10 minutes "
                "if the leaking checkout-api deploy or undersized pool is not fixed."
            ),
        ),
    ]


def build_deployments(rng: random.Random) -> List[DeploymentEvent]:
    base = datetime(2025, 12, 20, 14, 0, tzinfo=timezone.utc)
    # 5 intentional Friday deploy correlations + 25 realistic deployments = 30 total
    deploy_specs = [
        ("DEP-1041", "checkout-api", "v2.18.0", "Add multi-currency tax pre-calc inside checkout DB transaction", "Marcus Vance", "2026-01-16T16:45:00Z", "Friday", "INC-2210", True),
        ("DEP-1078", "checkout-api", "v2.24.2", "Refactor settlement webhook retry hook inside JPA session", "Devon Brooks", "2026-03-20T17:10:00Z", "Friday", "INC-2284", True),
        ("DEP-1112", "checkout-api", "v2.31.0", "Enable batch invoice prefill holding Postgres connection across HTTP call", "Elena Rostova", "2026-06-19T16:30:00Z", "Friday", "INC-2341", True),
        ("DEP-1156", "checkout-api", "v2.37.4", "Introduce new fraud scoring query without timeout guard", "Marcus Vance", "2026-09-18T17:20:00Z", "Friday", "INC-2398", True),
        ("DEP-1198", "checkout-api", "v2.41.1", "Refactor idempotency key lookup in checkout transaction interceptor", "Devon Brooks", "2026-11-27T16:50:00Z", "Friday", "INC-2452", True),
        ("DEP-1199", "redis-cache", "v1.14.0", "Remove default TTL on merchant session cache entries for VIP tier", "Kenji Takahashi", "2026-04-10T11:20:00Z", "Friday", "INC-2299", True),
        ("DEP-1204", "kafka-ledger", "v3.8.1", "Increase batch settlement page size from 100 to 1000 records per poll", "Sofia Alvarez", "2026-05-14T10:15:00Z", "Thursday", "INC-2319", True),
        ("DEP-1211", "checkout-api", "v2.33.0", "Roll out feature flag flag_3ds_v2_strict_timeout=true to 50% EU traffic", "Priya Nair", "2026-07-22T13:40:00Z", "Wednesday", "INC-2360", True),
    ]

    deployments: List[DeploymentEvent] = []
    for did, svc, ver, summary, author, ts, dow, inc_id, rb in deploy_specs:
        deployments.append(
            DeploymentEvent(
                deploy_id=did,
                service=svc,
                version=ver,
                change_summary=summary,
                author=author,
                deployed_at=ts,
                day_of_week=dow,
                followed_by_incident_id=inc_id,
                rolled_back=rb,
            )
        )

    benign_summaries = [
        ("checkout-api", "Add structured OpenTelemetry span attributes for ApplePay"),
        ("auth-service", "Upgrade JWT verification library and tighten clock skew tolerance"),
        ("payments-db", "Apply minor Postgres 16.4 security patch on staging-replica"),
        ("redis-cache", "Tune eviction latency histograms for Grafana dashboard"),
        ("kafka-ledger", "Add idempotent sequence validation metric on settlement topic"),
        ("notification-worker", "Upgrade SendGrid webhook signature verifier"),
        ("checkout-api", "Emit merchant_tier tag on p99 latency histogram"),
        ("auth-service", "Add rate-limit headers to /oauth/introspect"),
    ]

    for i in range(22):
        dt = base + timedelta(days=i * 15 + rng.randint(0, 6), hours=rng.randint(9, 15))
        svc, summary = benign_summaries[i % len(benign_summaries)]
        deployments.append(
            DeploymentEvent(
                deploy_id=f"DEP-{1002 + i * 7}",
                service=svc,
                version=f"v{2 + (i % 3)}.{10 + i}.{rng.randint(0, 5)}",
                change_summary=summary,
                author=ENGINEERS[i % len(ENGINEERS)],
                deployed_at=dt.strftime("%Y-%m-%dT%H:%M:%SZ"),
                day_of_week=dt.strftime("%A"),
                followed_by_incident_id=None,
                rolled_back=False,
            )
        )

    deployments.sort(key=lambda d: d.deployed_at)
    return deployments


def _make_timeline(ts_start: datetime, eng1: str, eng2: str, msg1: str, msg2: str, msg3: str) -> List[TimelineNote]:
    return [
        TimelineNote(timestamp=ts_start.strftime("%Y-%m-%dT%H:%M:%SZ"), author=eng1, message=msg1),
        TimelineNote(timestamp=(ts_start + timedelta(minutes=6)).strftime("%Y-%m-%dT%H:%M:%SZ"), author=eng2, message=msg2),
        TimelineNote(timestamp=(ts_start + timedelta(minutes=19)).strftime("%Y-%m-%dT%H:%M:%SZ"), author=eng1, message=msg3),
    ]


def build_incidents(rng: random.Random) -> List[IncidentRecord]:
    incidents: List[IncidentRecord] = []

    # --- PATTERN 1: 5 DB Connection Pool Exhaustion Incidents (4 after Friday deploys + RB-12 trap) ---
    pool_incidents = [
        {
            "id": "INC-2210",
            "ts": datetime(2026, 1, 16, 17, 12, tzinfo=timezone.utc),
            "deploy": "DEP-1041",
            "eng": "Priya Nair",
            "rb_used": "RB-12",
            "rb_outcome": "failed",
            "failed": ["RB-12 (Restart payments-db) FAILED: pool exhausted again within 10 minutes after restart; caused 4-min total checkout blackout."],
            "res": "Rolled back checkout-api DEP-1041 (v2.18.0) and raised HikariPool maximumPoolSize from 20 to 35 via RB-01.",
            "ttr": 48,
            "note": "RB-12 restart payments-db FAILED for INC-2210: HikariPool-1 saturated again 9 minutes later. Rollback of v2.18.0 fixed it.",
        },
        {
            "id": "INC-2284",
            "ts": datetime(2026, 3, 20, 17, 34, tzinfo=timezone.utc),
            "deploy": "DEP-1078",
            "eng": "Elena Rostova",
            "rb_used": "RB-12",
            "rb_outcome": "failed",
            "failed": ["RB-12 (Restart payments-db) FAILED: dropped active transactions and HikariPool-1 re-exhausted within 7 minutes."],
            "res": "Executed RB-01: rolled back checkout-api v2.24.2 (DEP-1078) holding JPA connections across HTTP retries and tuned leakDetectionThreshold.",
            "ttr": 41,
            "note": "Another Friday deploy leak. Restarting payments-db (RB-12) made checkout error rate spike to 100% before failing again.",
        },
        {
            "id": "INC-2341",
            "ts": datetime(2026, 6, 19, 17, 5, tzinfo=timezone.utc),
            "deploy": "DEP-1112",
            "eng": "Priya Nair",
            "rb_used": "RB-12",
            "rb_outcome": "partially",
            "failed": ["RB-12 (Restart payments-db) PARTIALLY mitigated only briefly during off-peak lull; pool hit 98% saturation again before deploy rollback."],
            "res": "Applied RB-01: rolled back DEP-1112 (v2.31.0) and bumped payments-db max_connections + Hikari pool to 45.",
            "ttr": 35,
            "note": "RB-12 restart payments-db gave 12 minutes of relief only because traffic dipped, then pool filled right back up until RB-01 rollback.",
        },
        {
            "id": "INC-2398",
            "ts": datetime(2026, 9, 18, 17, 42, tzinfo=timezone.utc),
            "deploy": "DEP-1156",
            "eng": "Kenji Takahashi",
            "rb_used": "RB-12",
            "rb_outcome": "failed",
            "failed": ["RB-12 (Restart payments-db) FAILED: connection wait queue immediately rebuilt to 180 pending threads in <8 minutes."],
            "res": "Executed RB-01: rolled back checkout-api v2.37.4 (DEP-1156) and increased HikariPool maximumPoolSize=50.",
            "ttr": 38,
            "note": "Confirmed pattern: Friday checkout-api deploy + unguarded DB query. RB-12 failed for the 3rd out of 4 attempts.",
        },
        {
            "id": "INC-2452",
            "ts": datetime(2026, 11, 27, 17, 18, tzinfo=timezone.utc),
            "deploy": "DEP-1198",
            "eng": "Priya Nair",
            "rb_used": "RB-01",
            "rb_outcome": "worked",
            "failed": [],
            "res": "Skipped RB-12 completely; ran RB-01 immediately (rolled back DEP-1198 v2.41.1 + raised Hikari pool ceiling). Resolved in 14 min.",
            "ttr": 14,
            "note": "Skipped RB-12 thanks to prior post-mortems. Immediate ArgoCD rollback + pool raise restored p99 < 320ms in 14 minutes.",
        },
    ]

    for idx, p in enumerate(pool_incidents):
        incidents.append(
            IncidentRecord(
                incident_id=p["id"],
                title=f"checkout-api p99 latency > 4s — HikariPool-1 connection starvation ({p['id']})",
                service="checkout-api",
                severity="SEV1",
                root_cause_slug="db_connection_pool_exhaustion",
                root_cause_summary="Leaked or long-held Postgres connections introduced by recent checkout-api deployment exhausted HikariPool-1.",
                symptoms="checkout-api p99 latency > 4.2s, HTTP 503 spikes on POST /v1/payments/authorize, HikariPool-1 pending threads > 120.",
                error_signature="HikariPool-1 - Connection is not available, request timed out after 30000ms",
                error_logs=(
                    f"2026 ERROR [checkout-api] c.z.h.p.HikariPool - HikariPool-1 - Connection is not available, request timed out after 30000ms.\n"
                    f"java.sql.SQLTransientConnectionException: HikariPool-1 - Connection is not available\n"
                    f"  at com.northwind.checkout.PaymentRepository.lockOrder(PaymentRepository.java:142)\n"
                    f"  Caused by: org.postgresql.util.PSQLException: FATAL: remaining connection slots are reserved\n"
                    f"  [debug-env] datasource=postgresql://np_app:SuperSecretPass99@payments-db.internal:5432/payments"
                ),
                metrics=MetricSnapshot(
                    p99_latency_ms=4380.0 + idx * 140,
                    error_rate_pct=24.6 + idx * 1.8,
                    cpu_pct=41.0,
                    memory_pct=73.5,
                    extra={"active_db_connections": 200, "hikari_pending_threads": 145, "pg_idle_in_tx": 89},
                ),
                timeline=_make_timeline(
                    p["ts"],
                    p["eng"],
                    ENGINEERS[(idx + 2) % len(ENGINEERS)],
                    f"PagerDuty SEV1 fired for checkout-api p99=4.4s after {p['deploy']} went live.",
                    "Confirmed pg_stat_activity maxed out on payments-db with idle-in-transaction connections.",
                    p["note"],
                ),
                runbook_used=p["rb_used"],
                runbook_outcome=p["rb_outcome"],
                failed_attempts=p["failed"],
                resolution=p["res"],
                time_to_resolve_min=p["ttr"],
                engineer=p["eng"],
                related_deploy_id=p["deploy"],
                occurred_at=p["ts"].strftime("%Y-%m-%dT%H:%M:%SZ"),
                resolved_at=(p["ts"] + timedelta(minutes=p["ttr"])).strftime("%Y-%m-%dT%H:%M:%SZ"),
            )
        )

    # --- Additional Recurring Patterns (20 incidents) ---
    recurring_templates = [
        # Expired TLS cert (4 incidents)
        ("auth-service", "SEV1", "expired_tls_certificate", "Expired internal mTLS / JWKS TLS certificate on auth-service ingress",
         "SSLHandshakeException: PKIX path validation failed: CertPathValidatorException: validity check failed",
         "javax.net.ssl.SSLHandshakeException: PKIX path validation failed (NotAfter expired 00:00Z)\nAuthorization: Bearer eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiJzcmUifQ.dummysig12345",
         "RB-02", "worked", "Renewed TLS certificate via cert-manager and reloaded ingress secret.", 19, None),
        # Redis eviction storm (4 incidents)
        ("redis-cache", "SEV1", "redis_eviction_storm", "Redis OOM eviction storm triggered by un-expiring merchant session keys",
         "OOM command not allowed when used memory > 'maxmemory'",
         "io.lettuce.core.RedisCommandExecutionException: OOM command not allowed when used memory > 'maxmemory'\nINFO stats: evicted_keys=482910 used_memory_human=15.98G",
         "RB-03", "worked", "Backfilled 24h TTL on session:merchant:* keys and rolled back cache writer change.", 28, "DEP-1199"),
        # Kafka consumer lag (4 incidents)
        ("kafka-ledger", "SEV2", "kafka_rebalance_lag", "Kafka consumer group lag spike after partition rebalance storm",
         "CommitFailedException: Commit cannot be completed since the group has already rebalanced",
         "org.apache.kafka.clients.consumer.CommitFailedException: Commit cannot be completed since the group has already rebalanced\nlag=184220 topic=ledger.settlements",
         "RB-04", "worked", "Reduced max.poll.records=100, raised max.poll.interval.ms=600000, enabled CooperativeStickyAssignor.", 34, "DEP-1204"),
        # Bad feature flag (4 incidents)
        ("checkout-api", "SEV2", "bad_feature_flag", "504 Gateway Timeout surge on EU cards after strict 3DS v2 feature flag enabled",
         "UpstreamTimeoutException: 3DS_V2_CHALLENGE exceeded 1500ms budget",
         "WARN [checkout-api] Flag=flag_3ds_v2_strict_timeout evaluated=true -> 504 UpstreamTimeoutException",
         "RB-05", "worked", "Disabled LaunchDarkly flag flag_3ds_v2_strict_timeout in production.", 11, "DEP-1211"),
        # Disk full on logging node (4 incidents)
        ("notification-worker", "SEV2", "disk_full_logging_node", "Disk saturation (/var/log full) halting webhook worker and WAL shipper",
         "OSError: [Errno 28] No space left on device: '/var/log/fluent-bit/buffer.flb'",
         "CRITICAL [notification-worker-04] OSError: [Errno 28] No space left on device: '/var/log/fluent-bit/buffer.flb' (df / = 100%)",
         "RB-06", "worked", "Vacuumed systemd journal to 500M and cleared stale fluent-bit buffer chunks.", 22, None),
    ]

    inc_num = 2104
    base_dt = datetime(2025, 12, 22, 9, 15, tzinfo=timezone.utc)
    for rep in range(4):
        for tpl_idx, tpl in enumerate(recurring_templates):
            svc, sev, slug, title, sig, logs, rb, outcome, res, ttr, dep = tpl
            dt = base_dt + timedelta(days=rep * 82 + tpl_idx * 14 + rng.randint(0, 4), hours=rng.randint(0, 11))
            eng = ENGINEERS[(rep + tpl_idx) % len(ENGINEERS)]
            inc_id = f"INC-{inc_num}"
            inc_num += 8
            incidents.append(
                IncidentRecord(
                    incident_id=inc_id,
                    title=f"{title} ({inc_id})",
                    service=svc,
                    severity=sev,
                    root_cause_slug=slug,
                    root_cause_summary=title,
                    symptoms=f"Elevated error rate and latency on {svc}: {sig}",
                    error_signature=sig,
                    error_logs=logs,
                    metrics=MetricSnapshot(
                        p99_latency_ms=round(1450 + rng.uniform(200, 2600), 1),
                        error_rate_pct=round(8.2 + rng.uniform(1.0, 19.0), 2),
                        cpu_pct=round(rng.uniform(48, 92), 1),
                        memory_pct=round(rng.uniform(62, 97), 1),
                    ),
                    timeline=_make_timeline(
                        dt,
                        eng,
                        ENGINEERS[(rep + tpl_idx + 1) % len(ENGINEERS)],
                        f"Alert triggered on {svc} ({sev}): {sig[:70]}",
                        f"Correlated metric spike on Grafana {svc} overview; pulling logs.",
                        f"Applied {rb}: {res}",
                    ),
                    runbook_used=rb,
                    runbook_outcome=outcome,
                    failed_attempts=[],
                    resolution=res,
                    time_to_resolve_min=ttr + rng.randint(-3, 7),
                    engineer=eng,
                    related_deploy_id=dep if rep == 1 else None,
                    occurred_at=dt.strftime("%Y-%m-%dT%H:%M:%SZ"),
                    resolved_at=(dt + timedelta(minutes=ttr)).strftime("%Y-%m-%dT%H:%M:%SZ"),
                )
            )

    # --- Additional varied incidents across all 6 services (25 more -> total 50 incidents) ---
    varied_templates = [
        ("payments-db", "SEV2", "blocking_bi_lock", "Row-level lock contention from unthrottled BI analytics export",
         "canceling statement due to lock timeout on relation payments_ledger", "RB-08",
         "Cancelled blocking readonly_bi query PID via pg_cancel_backend."),
        ("auth-service", "SEV2", "oauth_burst_cpu_throttle", "CPU throttling on auth-service during morning merchant login burst",
         "502 Bad Gateway: upstream prematurely closed connection on /oauth/token", "RB-09",
         "Scaled auth-service HPA minReplicas to 12 and warmed JWKS cache."),
        ("payments-db", "SEV2", "corrupted_btree_index", "Slow ledger lookups due to bloated index on payments-db read replica",
         "QueryTimeoutException: SELECT * FROM ledger_entries WHERE merchant_id = $1 exceeded 5000ms", "RB-10",
         "Drained replica-02 and ran REINDEX INDEX CONCURRENTLY idx_ledger_merchant_created."),
        ("notification-worker", "SEV3", "smtp_provider_rate_limit", "SendGrid 429 rate-limit causing webhook retry queue backup",
         "ProviderRateLimitError: HTTP 429 Too Many Requests from api.sendgrid.com", "RB-07",
         "Enabled NOTIFICATION_RETRY_JITTER=true and drained poisoned payloads to DLQ."),
        ("kafka-ledger", "SEV3", "broker_isr_shrink", "Under-replicated partitions after spot-node rotation on kafka-ledger",
         "NotEnoughReplicasException: Messages are rejected since fewer in-sync replicas exist", "RB-04",
         "Completed partition reassignment and waited for ISR catch-up."),
        ("redis-cache", "SEV3", "lua_script_slowlog", "Redis event-loop stall from unindexed KEYS pattern scan in promo worker",
         "RedisCommandTimeoutException: Command timed out after 500ms", "RB-03",
         "Killed offending Lua script and replaced KEYS with cursor-based SCAN."),
    ]

    for i in range(25):
        svc, sev, slug, title, sig, rb, res = varied_templates[i % len(varied_templates)]
        dt = datetime(2026, 1, 5, 11, 0, tzinfo=timezone.utc) + timedelta(days=i * 13 + rng.randint(0, 4), hours=rng.randint(0, 10))
        eng = ENGINEERS[(i + 3) % len(ENGINEERS)]
        inc_id = f"INC-{2110 + i * 11}"
        # Ensure unique IDs (avoid collision with pool_incidents)
        while any(existing.incident_id == inc_id for existing in incidents):
            inc_id = f"INC-{int(inc_id.split('-')[1]) + 1}"
        ttr = rng.randint(15, 52)
        incidents.append(
            IncidentRecord(
                incident_id=inc_id,
                title=f"{title} ({inc_id})",
                service=svc,
                severity=sev,
                root_cause_slug=slug,
                root_cause_summary=title,
                symptoms=f"{svc} degraded: {sig}",
                error_signature=sig,
                error_logs=f"{dt.strftime('%Y-%m-%d %H:%M:%S')} ERROR [{svc}] {sig}\n  host={svc}-prod-0{(i % 3) + 1}.internal",
                metrics=MetricSnapshot(
                    p99_latency_ms=round(rng.uniform(750, 3200), 1),
                    error_rate_pct=round(rng.uniform(1.8, 14.5), 2),
                    cpu_pct=round(rng.uniform(35, 89), 1),
                    memory_pct=round(rng.uniform(50, 88), 1),
                ),
                timeline=_make_timeline(
                    dt,
                    eng,
                    ENGINEERS[(i + 5) % len(ENGINEERS)],
                    f"Received {sev} alert for {svc}.",
                    "Checked Datadog traces and service logs.",
                    f"Resolved via {rb}: {res}",
                ),
                runbook_used=rb,
                runbook_outcome="worked",
                failed_attempts=[],
                resolution=res,
                time_to_resolve_min=ttr,
                engineer=eng,
                related_deploy_id=None,
                occurred_at=dt.strftime("%Y-%m-%dT%H:%M:%SZ"),
                resolved_at=(dt + timedelta(minutes=ttr)).strftime("%Y-%m-%dT%H:%M:%SZ"),
            )
        )

    incidents.sort(key=lambda x: x.occurred_at)
    return incidents


def build_demo_alerts() -> List[DemoAlert]:
    specs = [
        (1, "checkout-api", "SEV1", "checkout-api DB Pool Saturation (Early Baseline)",
         "checkout-api p99 latency > 3.8s, HikariPool-1 - Connection is not available after Friday deploy",
         "ERROR [checkout-api] HikariPool-1 - Connection is not available, request timed out after 30000ms\nCaused by: PSQLException: remaining connection slots are reserved",
         4120.0, 22.4, "DEP-1041 (checkout-api v2.18.0 deployed 25m ago)", False, "early", "RB-12", "RB-01"),
        (2, "auth-service", "SEV1", "auth-service mTLS Handshake Failures",
         "auth-service 5xx rate 31%, PKIX path validation failed on JWKS endpoint",
         "javax.net.ssl.SSLHandshakeException: PKIX path validation failed: validity check failed",
         1980.0, 31.0, None, False, None, None, "RB-02"),
        (3, "redis-cache", "SEV1", "redis-cache Eviction Storm on Merchant Sessions",
         "redis-cache OOM command not allowed when used memory > 'maxmemory', checkout session miss rate 44%",
         "RedisCommandExecutionException: OOM command not allowed when used memory > 'maxmemory'",
         2410.0, 18.2, "DEP-1199 (redis-cache v1.14.0)", False, None, None, "RB-03"),
        (4, "kafka-ledger", "SEV2", "kafka-ledger Settlement Consumer Lag > 150k",
         "kafka-ledger consumer lag > 150000 on ledger.settlements, CommitFailedException during rebalance",
         "org.apache.kafka.clients.consumer.CommitFailedException: group has already rebalanced",
         1750.0, 7.8, "DEP-1204 (kafka-ledger v3.8.1)", False, None, None, "RB-04"),
        (5, "checkout-api", "SEV1", "checkout-api HikariPool Timeout After Hotfix Deploy (Mid-Curve)",
         "checkout-api p99 latency > 4.1s, HikariPool-1 - Connection is not available on POST /v1/payments/authorize",
         "ERROR [checkout-api] HikariPool-1 - Connection is not available, request timed out after 30000ms\npg_stat_activity idle_in_transaction=76",
         4290.0, 26.1, "Friday deploy checkout-api v2.24.2 18m ago", False, "mid", "RB-12", "RB-01"),
        (6, "notification-worker", "SEV2", "notification-worker Disk Full on Prod Node 04",
         "notification-worker-04 disk usage 100%, No space left on device in /var/log/fluent-bit",
         "OSError: [Errno 28] No space left on device: '/var/log/fluent-bit/buffer.flb'",
         1290.0, 12.5, None, False, None, None, "RB-06"),
        (7, "checkout-api", "SEV2", "EU 3DS Strict Timeout Feature Flag Surge",
         "checkout-api EU card 504 UpstreamTimeoutException spiking after feature flag change",
         "WARN [checkout-api] Flag=flag_3ds_v2_strict_timeout=true -> 504 UpstreamTimeoutException",
         2890.0, 16.4, "LaunchDarkly flag_3ds_v2_strict_timeout toggled 12m ago", False, None, None, "RB-05"),
        (8, "payments-db", "SEV2", "payments-db Lock Contention From BI Export",
         "payments-db lock wait queue > 65 queries, canceling statement due to lock timeout",
         "ERROR: canceling statement due to lock timeout on relation payments_ledger (blocked by readonly_bi)",
         2150.0, 11.2, None, False, None, None, "RB-08"),
        (9, "auth-service", "SEV2", "auth-service Login Burst CPU Throttling",
         "auth-service /oauth/token p99 > 2.3s, 502 Bad Gateway under 3x login traffic",
         "502 Bad Gateway: upstream prematurely closed connection while reading response header",
         2340.0, 9.8, None, False, None, None, "RB-09"),
        (10, "payments-db", "SEV2", "payments-db Replica Index Bloat Latency",
         "payments-db replica-02 ledger lookup timeout > 5s on merchant_id queries",
         "QueryTimeoutException: SELECT * FROM ledger_entries WHERE merchant_id = $1 exceeded 5000ms",
         5120.0, 8.4, None, False, None, None, "RB-10"),
        (11, "notification-worker", "SEV3", "SendGrid 429 Webhook Queue Backlog",
         "notification-worker DLQ depth > 12000, SendGrid HTTP 429 rate-limit storm",
         "ProviderRateLimitError: HTTP 429 Too Many Requests from api.sendgrid.com",
         980.0, 6.2, None, False, None, None, "RB-07"),
        (12, "redis-cache", "SEV3", "Redis Event-Loop Stall from KEYS Pattern Scan",
         "redis-cache slowlog spike > 500ms causing auth session timeouts",
         "RedisCommandTimeoutException: Command timed out after 500ms (KEYS session:*)",
         1420.0, 5.1, None, False, None, None, "RB-03"),
        (13, "kafka-ledger", "SEV3", "Kafka Under-Replicated Partitions After Node Rotation",
         "kafka-ledger NotEnoughReplicasException on ledger.settlements after spot replacement",
         "org.apache.kafka.common.errors.NotEnoughReplicasException: fewer in-sync replicas exist",
         1110.0, 4.7, None, False, None, None, "RB-04"),
        (14, "auth-service", "SEV1", "auth-service Internal Cert Expiry Blocking Checkout",
         "checkout-api -> auth-service token introspection failing with SSLHandshakeException",
         "javax.net.ssl.SSLHandshakeException: PKIX path validation failed: certificate expired",
         2650.0, 38.4, None, False, None, None, "RB-02"),
        (15, "checkout-api", "SEV2", "checkout-api Feature Flag Regression on Mobile Pay",
         "checkout-api 504 errors on ApplePay flow immediately after config update",
         "UpstreamTimeoutException: 3DS_V2_CHALLENGE exceeded 1500ms budget",
         2740.0, 14.9, "Feature flag rollout 8m ago", False, None, None, "RB-05"),
        (16, "payments-db", "SEV2", "payments-db WAL Archive Disk Pressure",
         "payments-db /var/lib/postgresql/wal disk usage 96%, archiving failing",
         "PANIC: could not write to pg_wal archive: No space left on device",
         1920.0, 13.0, None, False, None, None, "RB-06"),
        (17, "redis-cache", "SEV1", "redis-cache Unbounded Merchant Cache Key Growth",
         "redis-cache used_memory > 98% maxmemory, evicting active checkout idempotency keys",
         "OOM command not allowed when used memory > 'maxmemory' (TTL=-1 on session:merchant:*)",
         3180.0, 21.7, None, False, None, None, "RB-03"),
        (18, "kafka-ledger", "SEV2", "kafka-ledger Rebalance Loop During Peak Settlement",
         "kafka-ledger consumer group stuck in PreparingRebalance for 14 minutes",
         "CommitFailedException: Commit cannot be completed since the group has already rebalanced",
         2080.0, 9.5, None, False, None, None, "RB-04"),
        (19, "payments-db", "SEV2", "payments-db Long-Running Analytic Query Blocking Checkout",
         "payments-db lock wait time > 3.5s on payments_ledger table",
         "ERROR: canceling statement due to lock timeout on relation payments_ledger",
         3510.0, 15.3, None, False, None, None, "RB-08"),
        # HERO ALERT (#20)
        (20, "checkout-api", "SEV1", "HERO ALERT: checkout-api HikariPool-1 Connection Starvation",
         "checkout-api p99 latency > 4s, errors: HikariPool-1 - Connection is not available",
         "2026-12-17 14:28:11 ERROR [checkout-api] c.z.h.p.HikariPool - HikariPool-1 - Connection is not available, request timed out after 30000ms.\n"
         "java.sql.SQLTransientConnectionException: HikariPool-1 - Connection is not available\n"
         "  at com.northwind.checkout.PaymentRepository.lockOrder(PaymentRepository.java:142)\n"
         "  Caused by: org.postgresql.util.PSQLException: FATAL: remaining connection slots are reserved for non-replication superuser connections\n"
         "  [grafana] active_db_connections=200/200, hikari_pending_threads=164, friday_deploy=checkout-api:v2.43.0 (19m ago)",
         4640.0, 29.4, "checkout-api v2.43.0 deployed 19 minutes ago (Friday release window)", True, "mature", "RB-12", "RB-01"),
    ]

    alerts: List[DemoAlert] = []
    for num, svc, sev, title, text, logs, p99, err, dep_hint, is_hero, stage, trap_rb, fix_rb in specs:
        alerts.append(
            DemoAlert(
                alert_number=num,
                alert_id=f"ALT-{num:03d}",
                title=title,
                service=svc,
                severity=sev,
                alert_text=text,
                error_logs=logs,
                metrics=MetricSnapshot(
                    p99_latency_ms=p99,
                    error_rate_pct=err,
                    cpu_pct=78.0 if sev == "SEV1" else 56.0,
                    memory_pct=84.0 if svc in ("redis-cache", "checkout-api") else 69.0,
                    extra={"active_db_connections": 200} if "HikariPool" in text else {},
                ),
                recent_deploy_hint=dep_hint,
                is_hero=is_hero,
                replay_stage=stage,
                expected_trap_runbook=trap_rb,
                recommended_fix_hint=fix_rb,
            )
        )
    return alerts


def main() -> None:
    settings = get_settings()
    data_dir = settings.data_dir
    data_dir.mkdir(parents=True, exist_ok=True)

    rng = random.Random(42)
    runbooks = build_runbooks()
    deployments = build_deployments(rng)
    incidents = build_incidents(rng)
    demo_alerts = build_demo_alerts()

    files: Dict[str, list] = {
        "runbooks.json": [r.model_dump() for r in runbooks],
        "deployments.json": [d.model_dump() for d in deployments],
        "incidents.json": [i.model_dump() for i in incidents],
        "demo_alerts.json": [a.model_dump() for a in demo_alerts],
    }

    for fname, payload in files.items():
        path = data_dir / fname
        with path.open("w", encoding="utf-8") as f:
            json.dump(payload, f, indent=2)
        print(f"Wrote {len(payload):>2} records -> {path}")


if __name__ == "__main__":
    main()
