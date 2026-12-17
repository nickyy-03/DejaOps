# DéjàOps — Complete Client Handover & Demo Guidebook

**Project:** DéjàOps — On-Call SRE Agent with Persistent Hindsight Memory  
**Persona / Scenario:** Northwind Pay (Fintech Production Operations)  
**Tech Stack:** Python 3.11+ · FastAPI · Hindsight (`hindsight-client`) · Groq (`openai/gpt-oss-120b` + `qwen/qwen3.8-27b` / `qwen/qwen3-32b`) · React + Vite + Tailwind CSS + Recharts

> [!IMPORTANT]
> **Mandatory Hackathon Rules & Private Sharing Security:**
> 1. **Download & Use Band AI Desktop:** The hackathon rules require all participants to download and use **Band AI Desktop** (`https://www.band.ai`, docs at `https://docs.band.ai`). Before submitting, install Band AI Desktop on your system, sign in with your registered hackathon account, and open/use the project workspace there for submission verification. *(Your DéjàOps application code does not need to change.)*
> 2. **Content Deliverables:** In addition to the GitHub repo, Demo Video, and Live Demo, ensure you complete the **Article**, **Social Media post**, and **Video** deliverables required by the Hackathon Content Guide, along with an explanation of how Hindsight memory is used (already documented in `README.md` and Section 1 below).
> 3. **Private Sharing & GitHub Key Safety:** Because this handover ZIP includes `.env` and live API keys in Section 3 for your convenience, **keep the ZIP private and never upload it publicly**. Before pushing to a **public GitHub repo**, confirm `.env` is excluded (already in `.gitignore`) and **delete the live API keys from `CLIENT_GUIDEBOOK.md`** (or don't push `CLIENT_GUIDEBOOK.md`) so your keys are never exposed or revoked by GitHub secret scanning.

---

## 1. What DéjàOps Is — Clear Project Overview

### One-Line Pitch
**"An on-call SRE agent that remembers every incident your team has ever had, learns which fixes actually work, and gets smarter every time it is used."**

### Plain-English Explanation (How to Explain It to Anyone)
Imagine a fictional fintech company called **Northwind Pay** with 6 production microservices (`checkout-api`, `payments-db`, `auth-service`, `redis-cache`, `kafka-ledger`, `notification-worker`).  
When a production alert fires at 2 AM:
- A normal AI assistant (**Memory OFF**) only sees the current error message. It gives generic textbook advice and has no idea what your team already tried last month—so it easily walks engineers into dangerous traps (like `RB-12: Restart payments-db`, which looks right on paper but actually failed **3 out of 4 times** in past outages!).
- **DéjàOps (Memory ON)** connects the LLM (Groq) to **Hindsight** persistent team memory (`northwind-sre`). It recalls similar past incidents, correlates recent Friday deployments, warns engineers **"DO NOT DO RB-12"** with exact incident citations (`INC-2210`, `INC-2284`, `INC-2398`), ranks the proven fix (`RB-01: Rollback deploy + tune HikariPool`) `#1`, tells you **who fixed it last time**, and **learns from your feedback** so every resolved incident makes the next response smarter.

### The Core Learning Loop (6 Steps)
1. **Alert Arrives:** Simulated Hero Alert, one of 20 scripted alerts, or a custom alert/stack trace.
2. **Triage:** Extracts service, severity (`SEV1`–`SEV3`), and canonical error signature.
3. **Dual-Pass Hindsight Recall + Reflect:** Searches past incidents, deployments, runbook outcomes, and 90-day patterns, then synthesizes a grounded briefing under strict rules (cite incident IDs, warn on destructive actions, `skepticism = 4`).
4. **Memory OFF vs ON Split View:** Runs the **same alert** on the **same Groq LLM** with and without Hindsight so judges/clients immediately see the difference.
5. **Engineer Feedback (`Worked` / `Partially` / `Failed`):** Retained back into Hindsight (after secret/PII redaction) so future alerts re-rank actions automatically.
6. **Auto-Draft Post-Mortem:** On resolution, Scribe drafts a timeline, root cause, fix, and prevention checklist and retains it into Hindsight, refreshing team **Mental Models**.

### How Hindsight Memory Primitives Are Used
| Hindsight Concept | What It Does in DéjàOps |
| :--- | :--- |
| **Memory Bank (`northwind-sre`)** | Isolated team brain configured with a Mission, `skepticism = 4`, and 3 strict Directives (always cite `INC-` IDs, never recommend destructive DB actions without warnings, never fabricate incidents). |
| **Retain (`aretain`)** | Saves 50 historical incidents, 30 deployments, 11 runbooks, live engineer feedback, and post-mortems using idempotent `document_id`s and pre-retain secret/PII redaction. |
| **Recall (`arecall`)** | Dual-pass retrieval (high-budget semantic + 90-day temporal/deploy correlation) returning `world`, `experience`, and `observation` memories with dates and incident IDs. |
| **Reflect (`areflect`)** | Synthesizes recalled facts + mental models + directives into a concise root-cause & action ranking. |
| **Mental Models & Observations** | Hindsight automatically consolidates patterns (e.g., Friday deploy leaks) and maintains two live Mental Models: *Recurring root causes per service* and *Runbook reliability scoreboard*. |

### Project Folder Map (What Each Part Does)
- `backend/app/api/` — FastAPI HTTP endpoints (`/api/alerts/*`, `/api/incidents/*`, `/api/memory/*`, `/api/learning-curve/replay`).
- `backend/app/agents/` — `triage.py` (classifier), `investigator.py` (Memory OFF vs ON), `scribe.py` (auto post-mortem generator).
- `backend/app/memory/` — `hindsight_service.py` (Hindsight SDK wrapper) and `redactor.py` (strips passwords/JWTs/API keys/emails before retaining).
- `backend/app/llm/` — `groq_client.py` (retries, JSON repair, model fallback, graceful degradation).
- `backend/app/services/` — `incident_service.py` (full workflow + Learning Curve replay).
- `data/` — Deterministic Northwind Pay synthetic telemetry (`incidents.json`, `deployments.json`, `runbooks.json`, `demo_alerts.json`).
- `frontend/` — Dark SRE ops dashboard (React + Vite + Tailwind CSS + Recharts).
- `scripts/` — `smoke_test.py`, `generate_data.py`, `seed_memory.py`.

---

## 2. Before Sending the ZIP File (Important Checklist)

When creating the `.zip` archive to send to your client:
1. **Exclude heavy generated folders** so the `.zip` stays small (~1–2 MB instead of 500+ MB):
   - Exclude `.venv/`
   - Exclude `frontend/node_modules/`
   - Exclude `frontend/dist/`, `__pycache__/`, `.pytest_cache/`
2. **Protect your API keys (`.env`):**
   - **Never** push `.env` to a public GitHub repo (`.gitignore` already blocks `.env`).
   - If you send the ZIP privately to your client, either keep `.env.example` in the ZIP and send the API keys separately, or include `.env` only over a private channel if you intend for them to use your keys directly.
3. **Ensure these folders/files ARE inside the ZIP:**
   - `backend/`
   - `frontend/` (without `node_modules`)
   - `data/` (`incidents.json`, `deployments.json`, `runbooks.json`, `demo_alerts.json`)
   - `scripts/` (`smoke_test.py`, `generate_data.py`, `seed_memory.py`)
   - `docs/screenshots/`
   - `.env.example`, `.gitignore`, `pyproject.toml`, `Makefile`, `docker-compose.yml`, `README.md`, `DECISIONS.md`, `CLIENT_GUIDEBOOK.md`

---

## 3. How to Set Up & Run on the Client's System (Step-by-Step)

### Prerequisites on the Client Machine
- **Python 3.11+** (tested on Python 3.13) — check with `python --version`
- **Node.js 20+ & npm** — check with `node --version` and `npm --version`
- **Hindsight Cloud API Key** (from https://ui.hindsight.vectorize.io) **and Groq API Key** (from https://console.groq.com)  
  *(Optional fallback: Docker Desktop if running self-hosted Hindsight OSS via `docker-compose.yml`)*

### Step 1: Extract the ZIP & Open Terminal
1. Extract the `.zip` to a clean folder (for example `C:\Projects\dejaops`).
2. Open **PowerShell** inside that extracted folder.

### Step 2: Configure Environment Variables (`.env`)
If `.env` is already inside the ZIP you received, you can skip creating it. Otherwise, copy `.env.example` to `.env`:
```powershell
Copy-Item .env.example .env
```
Here are the exact environment values & API keys configured for this project *(for your friend's private setup only—do not commit these to public GitHub)*:
```env
# Hindsight Cloud
HINDSIGHT_BASE_URL=https://api.hindsight.ai
HINDSIGHT_API_KEY=hsk_ce265035fd47071e1b0c7110ad2777f8_ec93b1923c75e095
HINDSIGHT_BANK_ID=northwind-sre
HINDSIGHT_TIMEOUT_SECONDS=30

# Groq API
GROQ_API_KEY=YOUR_GROQ_API_KEY
GROQ_PRIMARY_MODEL=openai/gpt-oss-120b
GROQ_FALLBACK_MODEL=qwen/qwen3.8-27b
GROQ_MAX_RETRIES=3
GROQ_TIMEOUT_SECONDS=45

# App Settings
APP_ENV=development
LOG_LEVEL=INFO
BACKEND_HOST=0.0.0.0
BACKEND_PORT=8000
CORS_ORIGINS=http://localhost:5173,http://127.0.0.1:5173
VITE_API_BASE_URL=http://localhost:8000
```
*(Note: Because `northwind-sre` on Hindsight Cloud is already seeded under this key, your friend can skip `seed_memory.py` unless they want to re-seed or use a new bank/key! Also, if their Groq tier supports `qwen/qwen3-32b`, `ResilientGroqClient` supports it; on this key `qwen/qwen3.8-27b` and `openai/gpt-oss-20b` are active fallbacks.)*

### Step 3: Install Backend & Frontend Dependencies
In the project root (`dejaops`):
```powershell
python -m venv .venv
.\.venv\Scripts\pip.exe install -r backend\requirements.txt
cd frontend
npm install
cd ..
```
*(macOS / Linux equivalent: `python3 -m venv .venv && .venv/bin/pip install -r backend/requirements.txt && cd frontend && npm install && cd ..`)*

### Step 4: Verify Connectivity & Seed Hindsight Memory
1. Test Hindsight + Groq keys:
   ```powershell
   .\.venv\Scripts\python.exe scripts/smoke_test.py
   ```
   Confirm you see `=== All Phase 1 smoke checks PASSED ===`.
2. Seed the `northwind-sre` Hindsight memory bank *(only needed once per Hindsight account/bank)*:
   ```powershell
   .\.venv\Scripts\python.exe scripts/seed_memory.py
   ```
   This seeds 11 runbooks (`RB-01`..`RB-10` + `RB-12`), 30 deployments, and 50 historical incidents (with PII/secret redaction) and creates the 2 Mental Models.
3. *(Optional)* Run the automated test suite:
   ```powershell
   .\.venv\Scripts\pytest.exe backend/tests -v
   ```

### Step 5: Run the Application (Two Terminals)
- **Terminal 1 (Backend FastAPI on port 8000):**
  ```powershell
  cd <path-to-dejaops>
  .\.venv\Scripts\uvicorn.exe backend.app.main:app --reload --host 127.0.0.1 --port 8000
  ```
- **Terminal 2 (Frontend Vite on port 5173):**
  ```powershell
  cd <path-to-dejaops>\frontend
  npm run dev
  ```
- Open **http://localhost:5173/** in Chrome or Edge.

### Alternative: One-Command Docker Compose (If Docker Is Installed)
```bash
docker compose up --build
```
*(Ensure `.env` exists before running Docker Compose.)*

---

## 4. Complete UI Feature & Button Reference

### Top Navigation Bar
- **Incident Feed:** Home dashboard for firing alerts and browsing historical telemetry.
- **OFF vs ON Triage:** Opens the currently selected alert's side-by-side comparison, Memory Recall panel, feedback form, and post-mortem drawer.
- **Learning Curve:** Live replay comparing early (`#1`), mid (`#5`), and mature (`#20`) memory stages with Recharts visualizations.
- **What Agent Learned:** Live view of Hindsight bank stats, Mental Models, Consolidated Observations, and Directives.
- **Hindsight Status Pill (`Hindsight: northwind-sre`):** Confirms backend connection to your Hindsight bank.
- **Demo Mode (`60s Story`):** Guided 5-step walkthrough bar across the entire workflow.

---

### Screen 1: Incident Feed
- **Simulate Hero Alert (`HikariPool SEV1`):** Fires Northwind Pay's flagship Friday-deploy incident:  
  `checkout-api p99 latency > 4s, errors: HikariPool-1 - Connection is not available`
- **Scripted Alert Picker (`#1`–`#20` + `Run`):** Select any of the 20 pre-built fintech incidents (`auth-service` TLS cert expiry, `redis-cache` OOM eviction storm, `kafka-ledger` rebalance lag, `notification-worker` disk full, etc.).
- **+ Custom Alert:** Expand a form to enter a custom service, severity (`SEV1`–`SEV3`), deploy hint, alert summary, and stack trace. All secrets/PII are automatically redacted before touching Hindsight.
- **Bottom Ledger Tabs:**
  - **Live Alerts:** Alerts triggered during the current session (click any card to reopen its triage view).
  - **Historical Incidents (50):** Browse the 12-month Northwind Pay incident archive.
  - **Deployments (30):** Inspect production releases, highlighting Friday deploys that triggered incidents.
  - **Runbooks (11):** View `RB-01`–`RB-10` and the highlighted `RB-12` trap runbook.

---

### Screen 2: OFF vs ON Triage (Alert Detail)
- **Telemetry & Stack Trace Box:** Displays raw error logs, exception trace, and Grafana metrics (`active_db_connections`, `hikari_pending_threads`).
- **Status Banners:**
  - `Memory updating...` appears automatically while Hindsight consolidates new outcomes or refreshes mental models.
  - `Cold Start` / `Hindsight Memory Unavailable` / `Degraded Mode Notice` appear gracefully if the bank is empty, unreachable, or an LLM falls back.
- **Memory OFF vs ON Comparison (Hero Feature):**
  - View toggle: **Split View (OFF vs ON)** | **Memory ON** | **Memory OFF**.
  - **Left (`Memory OFF · Stateless Baseline`):** Runs the exact same Groq LLM *without* Hindsight. Confidence is low (~45%), zero incidents are cited, and it commonly suggests `RB-12: Restart payments-db`.
  - **Right (`Memory ON · Hindsight Powered`):**
    - **Likely Root Cause** & **Confidence %**
    - **Who Fixed This Last Time** (engineer/team attribution) & **Deploy Correlation** (e.g., `checkout-api v2.43.0 deployed 19 minutes ago`)
    - **Red `DO NOT DO THIS` Warning Card:** Flags `RB-12` with historical failure counts and cited incidents (`INC-2210`, `INC-2284`, `INC-2398`, `INC-2341`).
    - **Top Ranked Actions:** Ranks `RB-01` (rollback deploy + tune HikariPool) `#1` with `worked / failed` badges and clickable evidence incident tags.
- **Hindsight Memory Recall Panel (Bottom-Left):**
  - **Hindsight Reflect Synthesis:** Full multi-section synthesis generated with bank `skepticism = 4` and active directives.
  - **Retrieved Memory Cards:** Every recalled item labeled with its Hindsight type badge (`WORLD`, `EXPERIENCE`, `OBSERVATION`), retrieval pass (`semantic` vs `temporal_90d`), date, and source incident ID.
- **Engineer Outcome Feedback & Post-Mortem (Bottom-Right):**
  - Select the runbook executed, engineer name, time-to-resolve, and notes, then click **Worked**, **Partially**, or **Failed** to retain a new outcome memory into Hindsight.
  - Click **Re-run Briefing (Test Learning)** to re-query Hindsight + Groq with the newly retained outcome.
  - Click **Resolve & Draft Post-Mortem** to auto-generate a timeline, root cause, fix applied, and prevention checklist and retain it as `postmortem-...` in Hindsight.

---

### Screen 3: Learning Curve
- Automatically runs `/api/learning-curve/replay` across **Alert #1 (Jan · Cold/Early)** → **Alert #5 (Mar · Mid-Curve)** → **Alert #20 (Dec · Mature Bank)**.
- **Chart 1:** *Recommendation Quality & Agent Confidence (%)* climbing from ~42% to 96%.
- **Chart 2:** *Hindsight Memory Growth Over Time* showing Facts, Consolidated Observations, and Mental Models accumulating.
- **Stage Cards:** Shows exact progression from `No Trap Awareness` on Alert `#1` to `RB-12 Trap Avoided` with cited incident IDs on `#5` and `#20`.

---

### Screen 4: What Agent Learned
- **Memory Counters:** Live totals of `World Facts`, `Experience Memories`, `Consolidated Observations`, and `Mental Models` inside `northwind-sre`.
- **Hindsight Mental Models:**
  - **Runbook reliability scoreboard** (table of worked vs failed counts per runbook with cited incidents)
  - **Recurring root causes per service** (cross-service failure summary including Friday deploy correlations)
- **Consolidated Observations:** Atomic insights synthesized automatically by Hindsight across multiple incidents.
- **Bank Directives:** Enforced rules (`cite-incident-ids`, `warn-destructive-actions`, `never-fabricate-incidents`).
- **Refresh Mental Models button:** Recomputes both mental models on demand after new feedback.

---

## 5. Step-by-Step Live Demonstration Script (For Judges / Clients)

1. **Hook (10s):** Open `Incident Feed`. Explain: *"At Northwind Pay, Friday deploys keep exhausting our checkout DB connection pool. When an outage hits, generic AI recommends restarting the database (`RB-12`), which actually failed 3 out of 4 times in production."*
2. **Hero Alert & Split View (20s):** Click **Simulate Hero Alert (HikariPool SEV1)** (or **Demo Mode**). Point to **Left (Memory OFF)** recommending `RB-12` with 0 citations, vs **Right (Memory ON)** flagging **DO NOT DO `RB-12`**, linking the `19m ago` deploy, and ranking **`RB-01` rollback** `#1` with cited `INC-` IDs.
3. **Show the Memory (10s):** Scroll to **Hindsight Memory Recall** showing `OBSERVATION` and `WORLD` memories + Hindsight `Reflect` synthesis.
4. **Close the Learning Loop (10s):** Click **Worked** on `RB-01`, then **Resolve & Draft Post-Mortem** to retain both into Hindsight.
5. **Prove Growth Over Time (10s):** Switch to **Learning Curve** (`42% -> 96%` quality) and **What Agent Learned** (live `Runbook reliability scoreboard` Mental Model).

---

## 6. What to Include in Your Submission / Demo Video (2–3 Minutes)

Keep the video crisp, screen-recorded at 1080p, structured around the hackathon judging rubric:
1. **0:00–0:25 — Problem & Pitch (Real-World Impact 10%):** Introduce Northwind Pay's on-call problem (tribal knowledge loss, repeating failed fixes like `RB-12`, slow Slack/ticket archaeology) and DéjàOps's pitch.
2. **0:25–1:15 — Live Hero Demo: Memory OFF vs ON (Innovation 30% + UX 15%):**
   - Trigger the Hero Alert live.
   - Highlight the **Memory OFF vs ON** split screen side-by-side.
   - Show the `DO NOT DO RB-12` trap detection, deploy correlation, and cited `INC-` evidence.
3. **1:15–2:00 — Under the Hood: Hindsight Memory Architecture (Use of Hindsight 25%):**
   - Show the **Memory Recall** panel (`world`, `experience`, `observation` badges + Reflect synthesis).
   - Submit **Worked** feedback and **Resolve & Draft Post-Mortem**, showing live retention.
   - Open **What Agent Learned** (Mental Models & Consolidated Observations) and **Learning Curve** (Alert `#1` → `#5` → `#20`).
4. **2:00–2:30 — Engineering Quality & Reliability (Technical Implementation 20%):**
   - Briefly show code structure (`api / services / memory / llm / agents`), pre-retain secret redaction, Groq fallback/JSON-repair, and `pytest` passing (including the automated learning-loop test).

---

## 7. What to Push to GitHub

### Before Pushing — Security Check
Verify `.gitignore` excludes `.env`, `.venv/`, `frontend/node_modules/`, `frontend/dist/`, and `__pycache__/`.  
Run `git status` before committing and **make sure `.env` is NEVER staged or pushed** (only `.env.example` should be in Git).  
**Important:** Also **remove the live API keys from `CLIENT_GUIDEBOOK.md`** (or don't push `CLIENT_GUIDEBOOK.md`) before pushing to a public GitHub repository, otherwise GitHub secret scanning will flag/revoke the keys!

### Files to Include in GitHub
```text
dejaops/
├── .env.example
├── .gitignore
├── DECISIONS.md
├── Makefile
├── README.md
├── CLIENT_GUIDEBOOK.md
├── docker-compose.yml
├── pyproject.toml
├── backend/
│   ├── Dockerfile
│   ├── requirements.txt
│   ├── app/ ...
│   └── tests/ ...
├── data/
│   ├── demo_alerts.json
│   ├── deployments.json
│   ├── incidents.json
│   └── runbooks.json
├── docs/
│   └── screenshots/
│       ├── 1_feed.png
│       ├── 2_split_view.png
│       ├── 3_feedback_postmortem.png
│       ├── 4_learning_curve.png
│       └── 5_learned_memory.png
├── frontend/
│   ├── Dockerfile
│   ├── index.html
│   ├── package.json
│   ├── package-lock.json
│   ├── postcss.config.js
│   ├── tailwind.config.js
│   ├── vite.config.js
│   └── src/ ...
└── scripts/
    ├── generate_data.py
    ├── seed_memory.py
    └── smoke_test.py
```
*(Optional: delete `data/active_incidents.json` before committing so the repo starts with a clean Live Alerts feed.)*

### Suggested Git Commands
```powershell
git init
git add .
git status   # Confirm .env, .venv, and node_modules are NOT listed!
git commit -m "feat: DejaOps on-call SRE agent with persistent Hindsight memory"
git branch -M main
git remote add origin https://github.com/<your-username>/<your-repo>.git
git push -u origin main
```
