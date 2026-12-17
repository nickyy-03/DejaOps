# DéjàOps — Architectural & Engineering Decisions

## 2026-12-17 — Initial Project Setup & Environment
- **Project Location:** `C:\Users\srini\.gemini\antigravity\scratch\dejaops`
- **Python Runtime:** Local machine has Python 3.13.14; code targets Python 3.11+ compatibility (`pyproject.toml` / type annotations).
- **Hindsight Deployment:** Docker CLI is not installed on the development machine, so runtime connects to **Hindsight Cloud** (`https://api.hindsight.ai`) via `.env`. A `docker-compose.yml` is still provided for portable self-hosted execution of the Hindsight OSS server.
- **Runbook Numbering (`RB-01`..`RB-10` + `RB-12`):** The build specification mentions 10 standard runbooks (`RB-01`..`RB-10`) and specifically names the planted trap `RB-12` ("Restart payments-db"). To satisfy both cleanly without breaking ID citations, we generate `RB-01`..`RB-10` as Northwind Pay's active runbooks and include `RB-12` as the legacy/trap database restart runbook (with `RB-11` noted as deprecated/archived in metadata).
- **Layered Backend Architecture:** Strictly separated into `api / services / memory / llm / agents / data` with `pydantic-settings` configuration, custom domain errors, and `structlog` structured logging.

## 2026-12-17 — Verified SDK Signatures (`hindsight-client==1.3.2`, `groq==1.7.0`)
- **`hindsight_client.Hindsight`:** Provides native async methods (`acreate_bank`, `acreate_directive`, `alist_directives`, `aretain`, `aretain_batch`, `arecall`, `areflect`, `acreate_mental_model`, `arefresh_mental_model`, `aget_mental_model`, `alist_mental_models`, `alist_memories`, `aget_bank_config`, `aupdate_bank_config`, `aget_version`, `aclose`).
- **`operations` polling:** `Hindsight.operations.get_operation_status(bank_id=..., operation_id=...)` and `list_operations(bank_id=..., status=...)` handle async retain/consolidation/mental-model refresh polling.
- **`RecallResponse` & `RecallResult`:** `RecallResult` carries `id`, `text`, `type` (`world` / `experience` / `observation`), `context`, `occurred_start`, `occurred_end`, `mentioned_at`, `document_id`, `tags`, `scores`, and `metadata`.
- **`AsyncGroq`:** Uses `client.chat.completions.create(model=..., messages=..., tools=..., tool_choice=..., max_completion_tokens=..., temperature=...)`. Note `qwen/qwen3-32b` supports `reasoning_format="parsed"` or `<think>` stripping during JSON repair.

## 2026-12-17 — Live Smoke Test Findings (Phase 1)
- **Groq Reasoning Token Budget:** `openai/gpt-oss-120b` consumes reasoning tokens within `max_completion_tokens`; small token caps (e.g., `16`) yield empty `content`. All agent calls will allocate `>= 1024` `max_completion_tokens` (and `256` for smoke checks).
- **Groq Fallback Model Availability:** On the configured Groq account, `client.models.list()` exposes `openai/gpt-oss-120b`, `qwen/qwen3.8-27b`, and `openai/gpt-oss-20b`, whereas `qwen/qwen3-32b` returns `404 model_not_found`. `.env` sets `GROQ_FALLBACK_MODEL=qwen/qwen3.8-27b` while `ResilientGroqClient` supports an ordered fallback chain (`GROQ_FALLBACK_MODEL` -> `qwen/qwen3.8-27b` -> `openai/gpt-oss-20b`) so any Groq account tier works seamlessly.
- **Groq TPM Budget & Prompt Compaction (Browser E2E Finding):** Groq free tier enforces 8,000 TPM on `openai/gpt-oss-120b` and 7,000 ITPM on `qwen/qwen3.8-27b`. Running `Memory OFF` + `Memory ON` concurrently with tool-calling schemas exceeded 8,000 TPM in a single burst. We set `AsyncGroq(..., max_retries=0)` (so `ResilientGroqClient` falls back immediately instead of sleeping 22s inside the SDK), compacted prompt context (`top 6` memories + `850`-char Reflect synthesis + `max_completion_tokens=900`), and embedded recent deploys inline while still rendering all retrieved Hindsight memories in the UI panel.



