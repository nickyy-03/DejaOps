# DéjàOps — On-Call SRE Agent with Persistent Hindsight Memory

> **"An on-call agent that remembers every incident your team has ever had, learns which fixes actually work, and gets smarter every time it is used."**

Built for **Northwind Pay** (fictional fintech), **DéjàOps** eliminates incident amnesia during high-pressure production outages. Instead of repeating failed fixes or hunting through stale Slack threads and tickets, on-call engineers receive grounded, cited briefings powered by **Hindsight** persistent memory and **Groq** inference.

---

## The Problem
During production incidents:
- Engineers waste critical minutes searching old PagerDuty tickets, Jira post-mortems, and `#inc-war-room` Slack threads.
- Official runbooks go stale — a fix that looks intuitive on paper (e.g., `RB-12: Restart payments-db`) can repeatedly fail in production while tribal knowledge about the real fix walks out the door when engineers rotate off-call or leave.
- Stateless LLM assistants give generic advice with **zero institutional memory** and confidently walk engineers straight into known traps.

---

## Architecture

```mermaid
flowchart LR
    Alert[Incoming Alert / Hero Simulator] --> Triage[Triage Agent\nService · Severity · Signature]
    Triage --> Off[Memory OFF Baseline\nGroq LLM Only]
    Triage --> Recall[Hindsight Dual-Pass Recall\nSemantic + 90-Day Temporal]
    Recall --> Reflect[Hindsight Reflect\nMission · Directives · Skepticism 4]
    Reflect --> On[Memory ON Investigator\nGroq + Tool Calls + Citations]
    Off --> SplitUI[OFF vs ON Split View UI]
    On --> SplitUI
    SplitUI --> Feedback[Engineer Outcome Feedback\nWorked / Failed / Partially]
    Feedback -->|Redacted + Idempotent Retain| Bank[(Hindsight Bank: northwind-sre)]
    Feedback --> Resolve[Scribe Agent\nAuto-Draft Post-Mortem]
    Resolve -->|Retain Post-Mortem + Refresh| MM[Mental Models & Observations]
    MM --> Bank
```

### Layered Codebase
- `backend/app/api/` — FastAPI routes (`/api/alerts/*`, `/api/incidents/*`, `/api/memory/*`, `/api/learning-curve/replay`)
- `backend/app/agents/` — `triage.py` (classifier/signature extractor), `investigator.py` (`memory_off` vs `memory_on`), `scribe.py` (post-mortem generator)
- `backend/app/memory/` — `hindsight_service.py` (bank bootstrap, dual-pass recall, reflect, mental models, operation polling) + `redactor.py` (pre-retain secret & PII scrubbing)
- `backend/app/llm/` — `groq_client.py` (`openai/gpt-oss-120b` primary, `qwen/qwen3.8-27b` / `qwen/qwen3-32b` fallback, exponential backoff, `<think>` & JSON repair, tool-call recovery)
- `backend/app/services/` — `incident_service.py` (orchestration, feedback loop, chronological learning-curve replay)
- `frontend/` — Dark SRE ops dashboard (React + Vite + Tailwind CSS + Recharts)

---

## How Hindsight Memory Is Used

Memory is the centerpiece of DéjàOps, isolated in team bank **`northwind-sre`**:

### 1. Bank Mission, Disposition & Directives
- **Mission:** *"Institutional memory of this SRE team: incidents, root causes, what fixed them, what failed."*
- **Disposition:** `skepticism = 4` (questions unverified remediation steps and weighs past failures heavily).
- **Directives:**
  1. Always cite exact incident IDs (e.g., `INC-2210`, `INC-2398`).
  2. Never recommend destructive actions (like force-restarting production DBs via `RB-12`) without an explicit warning citing past failure counts.
  3. Never fabricate incident IDs, metrics, or outcomes.

### 2. What Is Retained (`retain`) — Redacted & Idempotent
Before any record hits Hindsight, `redact_sensitive_text()` strips Postgres credentials, Bearer/JWT tokens, API keys (`gsk_`, `hsk_`), emails, and card numbers. Every `aretain()` uses a deterministic `document_id`, ISO timestamp, `context`, and tags (`service:`, `severity:`, `root_cause:`, `env:prod`):
- **Historical Incidents (`inc-2104`..`inc-2452`):** 50 incidents across `checkout-api`, `payments-db`, `auth-service`, `redis-cache`, `kafka-ledger`, `notification-worker`.
- **Deployment Events (`dep-1002`..`dep-1211`):** 30 production deployments, highlighting Friday afternoon `checkout-api` releases linked to DB pool exhaustion.
- **Runbooks (`runbook-rb-01`..`runbook-rb-12`):** Standard SOPs plus the planted trap `RB-12` ("Restart payments-db").
- **Engineer Outcome Feedback (`outcome-inc-...`):** Live `Worked` / `Failed` / `Partially` feedback submitted during triage.
- **Auto-Drafted Post-Mortems (`postmortem-inc-...`):** Structured post-mortems retained upon resolution.

### 3. Dual-Pass `recall` + `reflect`
On every alert, DéjàOps runs two concurrent Hindsight `arecall` passes:
1. **Semantic High-Budget Pass (`budget="high"`):** Matches alert symptoms, service tags, and extracted error signature across `world`, `experience`, and `observation` memories.
2. **Temporal / Deploy-Correlation Pass (`budget="mid"`):** Surfaces 90-day recurrences and recent deployment regressions.

Both passes feed into Hindsight's `areflect()` (with `apply_all_directives=True`) and Groq structured tool-calling so the agent cites exact incidents, surfaces **"Who fixed this last time"**, flags **"DO NOT DO THIS"** warnings, and renders every retrieved memory with its type badge (`world` / `experience` / `observation`), date, and source incident ID.

### 4. Mental Models & Consolidated Observations
- **`Recurring root causes per service`**: Continuously tracks failure patterns across all 6 services (e.g., HikariPool exhaustion after Friday deploys).
- **`Runbook reliability scoreboard`**: Tracks worked vs. failed counts per runbook, explicitly exposing why `RB-12` failed in 3 of 4 uses while `RB-01` (deploy rollback + pool sizing) succeeded.
- Consolidated `observation` memories and both mental models are displayed live in the **"What Agent Learned"** tab.

---

## Setup & Quick Start

### Prerequisites
- Python 3.11+ (tested on 3.13)
- Node.js 20+ and npm
- Hindsight Cloud API key (or local Hindsight OSS via `docker-compose.yml`)
- Groq API key

### 1. Configure Environment
```bash
cp .env.example .env
# Edit .env and set HINDSIGHT_API_KEY and GROQ_API_KEY
```

### 2. Install Dependencies
```bash
python -m venv .venv
# Windows:
.venv\Scripts\pip install -r backend\requirements.txt
# macOS/Linux:
# .venv/bin/pip install -r backend/requirements.txt

cd frontend && npm install && cd ..
```

### 3. Smoke Test, Generate Data & Seed Hindsight
```bash
python scripts/smoke_test.py
python scripts/generate_data.py
python scripts/seed_memory.py
```

### 4. Run Backend & Frontend
Terminal 1 (Backend):
```bash
uvicorn backend.app.main:app --reload --host 0.0.0.0 --port 8000
```
Terminal 2 (Frontend):
```bash
cd frontend && npm run dev
```
Open **http://localhost:5173**.

### Run Tests
```bash
pytest backend/tests -v
```
Includes unit tests for pre-retain secret redaction, Groq retry/JSON-repair/fallback, Hindsight graceful degradation, and a live end-to-end **learning-loop test** proving engineer feedback alters subsequent ranking.

### Docker Compose (Self-Hosted OSS Fallback)
```bash
docker compose up --build
```

---

## 60-Second Hackathon Demo Script
1. Click **Demo Mode (60s Story)** in the top bar (or **Simulate Hero Alert**) to fire:
   > `checkout-api p99 latency > 4s, errors: HikariPool-1 - Connection is not available`
2. Inspect the **Memory OFF vs ON** split view:
   - **Left (Memory OFF):** Stateless Groq gives generic DB advice and has zero awareness of `RB-12`'s failure history.
   - **Right (Memory ON):** Hindsight cites `INC-2210`, `INC-2284`, `INC-2398`, warns **DO NOT DO `RB-12` (Failed 3 of 4 past uses)**, ranks **`RB-01` (Rollback latest Friday deploy + tune HikariPool)** #1, and highlights **Who fixed this last time (`Priya Nair`)**.
3. Scroll to **Hindsight Memory Recall** to inspect each retrieved `world`, `experience`, and `observation` memory with date and source incident ID.
4. Submit **Worked** outcome feedback for `RB-01` -> observe the `"Memory updating..."` consolidation banner and re-run briefing.
5. Click **Resolve & Draft Post-Mortem** to auto-generate and retain a structured post-mortem.
6. Switch to **Learning Curve** (Alert `#1` -> `#5` -> `#20` Recharts replay) and **What Agent Learned** (Mental Models & Observations).

---

## Screenshots
- **Incident Feed:** [`docs/screenshots/1_feed.png`](docs/screenshots/1_feed.png)
- **Memory OFF vs ON Split View + Recall Panel:** [`docs/screenshots/2_split_view.png`](docs/screenshots/2_split_view.png)
- **Engineer Feedback & Auto-Drafted Post-Mortem:** [`docs/screenshots/3_feedback_postmortem.png`](docs/screenshots/3_feedback_postmortem.png)
- **Learning Curve Replay (`#1` → `#5` → `#20`):** [`docs/screenshots/4_learning_curve.png`](docs/screenshots/4_learning_curve.png)
- **What Agent Learned (Mental Models & Observations):** [`docs/screenshots/5_learned_memory.png`](docs/screenshots/5_learned_memory.png)

---

## Known Limitations
- Hindsight Cloud consolidation of newly retained memories into `observation` units and refreshed Mental Models happens asynchronously (typically a few seconds after `retain`); DéjàOps surfaces an `"updating"` status indicator during consolidation lag.
- On Groq tiers where `qwen/qwen3-32b` is deprecated or disabled, the resilient LLM client automatically falls back to `qwen/qwen3.8-27b` / `openai/gpt-oss-20b` (see `DECISIONS.md`).
- Synthetic Northwind Pay telemetry is deterministically generated in `/data` rather than wired to live PagerDuty/Datadog webhooks.
