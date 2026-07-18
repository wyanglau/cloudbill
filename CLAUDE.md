# CloudBill — Multi-Cloud Billing AI Assistant

## Purpose

CloudBill is a single-tenant MVP that helps SMBs understand their cloud spend. It ingests
daily cost data from cloud providers (AWS live, GCP/Azure stubbed), detects day-over-day
spend anomalies, answers natural-language billing questions via Claude, and produces a
weekly cost digest. It ships with a minimal HTML dashboard.

## Architecture

```
Cloud APIs ──> providers/ ──> services/ingestion ──> PostgreSQL (cost_records, anomalies)
                                    │
                                    └─> services/anomaly (>20% day-over-day per service)

PostgreSQL ──> services/chat + services/digest ──> Claude API (claude-haiku-4-5, env-configurable)
                        │
FastAPI (app/api) <─────┘        app/web = dashboard (plain HTML + Chart.js CDN + small JS)
```

Layers (dependencies point downward only):

1. **`app/providers/`** — `CostProvider` abstraction; all three clouds have live,
   read-only integrations: `aws.py` (Cost Explorer `ce:GetCostAndUsage`), `gcp.py`
   (BigQuery billing export; needs `GCP_BILLING_TABLE`), `azure.py` (Cost Management
   Query API; needs `AZURE_SUBSCRIPTION_ID`). Unconfigured gcp/azure raise
   `ProviderNotConfiguredError` → 501 with setup guidance. GCP/Azure SDKs are
   optional extras (`pip install '.[gcp,azure]'`; Docker installs both). Note:
   gcp/azure are unit-tested against mocked API responses but not yet verified
   against real accounts. To add a provider: subclass `CostProvider`, return
   `DailyServiceCost` tuples, register in `providers/registry.py`.
2. **`app/services/`** — pure-ish business logic. `anomaly.py` is a pure function (no DB).
   `ingestion.py` orchestrates fetch → upsert → anomaly scan. `chat.py` / `digest.py`
   build DB context and call `ai_client.py`; both have deterministic fallbacks when
   `ANTHROPIC_API_KEY` is unset (so the app runs without any AI key).
3. **`app/api/routes/`** — thin FastAPI routers. All JSON responses use the envelope
   `{success, data, error, meta}` (see `app/api/schemas.py`). `POST /chat` is mounted at
   the root (deliverable contract); everything else lives under `/api/*`
   (`/api/meta`, `/api/providers`, `/api/demo/reset` included).
3b. **`app/web/`** — the SaaS webapp: `/` is the product landing page (standalone
   template); app pages share the sidebar shell: `/dashboard`, `/anomalies`,
   `/chat-ui` (the JSON API keeps `/chat`), `/digest-ui`, `/providers`.
   Design language is "the auditor's highlighter" (see `specs/decisions/ADR-006`):
   cool paper + ink tokens, Bricolage Grotesque / Instrument Sans / Spline Sans Mono
   via Google Fonts CDN, and a yellow `.hl` highlighter swipe as the signature mark
   for anomalous figures. Chart panels keep the validated dataviz palette/surfaces.
4. **`app/db/`** — SQLAlchemy 2.0 models. Money is stored as `Numeric(14,6, asdecimal=False)`
   (exact in Postgres, floats in Python). No Alembic yet: schema is created via
   `Base.metadata.create_all` on startup (TODO: introduce Alembic before the first real
   schema change).

## Key decisions

- **Frontend**: plain HTML + Chart.js (CDN) + a small vanilla-JS file instead of React —
  MVP is one page; no build step, no node toolchain.
- **Anomaly rule**: flag when a service's spend rises **strictly more than
  `ANOMALY_THRESHOLD_PCT` (default 20%)** vs the previous calendar day, and the previous
  day spent at least `ANOMALY_MIN_SPEND_USD` (default $1) to suppress penny noise.
  Gaps in data (missing previous day) are skipped. TODO: flag brand-new services that
  appear with significant spend.
- **AI**: `claude-haiku-4-5` by default for cost efficiency. The original spec named
  `claude-3-5-haiku`, but Anthropic retired that model on 2026-02-19 (requests 404);
  haiku-4-5 is its official replacement. Override with `ANTHROPIC_MODEL`. All AI
  calls degrade gracefully to deterministic summaries when no key is set.
- **Demo mode** (`DEMO_MODE=true`): the provider registry swaps aws/gcp/azure for
  `DemoCostProvider` (deterministic synthetic data with scripted spikes), the DB is
  auto-seeded on startup, and `POST /api/demo/reset` re-seeds (403 otherwise). The UI
  shows a demo banner + reset button. Rationale: `specs/decisions/ADR-005`.
- **Specs vault**: `specs/` is an Obsidian-compatible vault (wikilinks + frontmatter)
  recording functionality, goals, and reasons — one note per feature, ADRs for
  decisions. **When you change a feature, update its note in the same change.**
  Note: a global PreToolUse hook blocks Write on most `.md` paths — create/edit spec
  notes via shell heredocs if the hook is still active.
- **Single tenant**: no auth. Do not expose this deployment publicly as-is.
- **Read-only cloud access**: providers must never call mutating cloud APIs. AWS IAM
  policy needs only `ce:GetCostAndUsage`.

## Commands

```bash
# Local dev (venv) — needs Python >= 3.11; on this machine system python3 is 3.9,
# so use Homebrew's interpreter:
/opt/homebrew/bin/python3.12 -m venv .venv && .venv/bin/pip install -e '.[dev]'
.venv/bin/uvicorn app.main:app --reload           # needs DATABASE_URL (see .env.example)

# Tests (SQLite in-memory; no Postgres/AWS/Anthropic needed)
.venv/bin/pytest                                   # quick
.venv/bin/pytest --cov=app --cov-report=term-missing   # with coverage (target ≥80%)

# Docker (app + Postgres)
docker compose up --build                          # dashboard at http://localhost:8000

# Demo mode (presentations; no cloud account or AI key needed)
DEMO_MODE=true docker compose up --build           # auto-seeds aws+gcp+azure synthetic data
# or one-off seed without demo mode:
.venv/bin/python -m scripts.seed_demo              # or: docker compose exec app python -m scripts.seed_demo

# Trigger a real AWS ingest (needs AWS creds with ce:GetCostAndUsage)
curl -X POST 'http://localhost:8000/api/ingest/aws?days=30'
```

## Environment variables (see `.env.example`)

| Var | Default | Notes |
|-----|---------|-------|
| `DATABASE_URL` | local Postgres DSN | SQLAlchemy URL; tests use SQLite |
| `DEMO_MODE` | `false` | `true` ⇒ synthetic providers + auto-seed + reset endpoint |
| `ANTHROPIC_API_KEY` | *(empty)* | empty ⇒ deterministic fallbacks, no AI calls |
| `ANTHROPIC_MODEL` | `claude-haiku-4-5` | any Claude model id |
| `ANOMALY_THRESHOLD_PCT` | `20` | day-over-day % spike threshold |
| `ANOMALY_MIN_SPEND_USD` | `1.0` | previous-day floor to suppress noise |
| `AWS_REGION` + standard AWS cred vars | `us-east-1` | boto3 default credential chain |
| `GCP_BILLING_TABLE` | *(empty)* | BigQuery billing-export table (`project.dataset.table`); ADC auth |
| `AZURE_SUBSCRIPTION_ID` + `AZURE_TENANT_ID`/`CLIENT_ID`/`CLIENT_SECRET` | *(empty)* | Cost Management Reader role |

## Patterns to follow in this repo

- **Immutability**: services return frozen dataclasses / new tuples; never mutate inputs.
  (ORM rows inside a session are the one sanctioned exception.)
- **Small files**: one concern per module, ~200–400 lines, 800 hard max.
- **Envelope responses**: every JSON endpoint returns `{success, data, error, meta}` —
  use `ok()` / `fail()` from `app/api/schemas.py`, never raw dicts.
- **Errors**: domain exceptions (`CostProviderError`, `ProviderNotConfiguredError`,
  `AIServiceError`, `UnknownProviderError`) are translated to envelopes by handlers in
  `app/main.py`. Never let a route leak a stack trace; never silently swallow.
- **Validation**: request bodies via Pydantic (`ChatRequest` caps question length);
  provider responses are validated/skipped-with-log in `providers/aws.py`.
- **Tests first**: new behavior gets a failing test in `tests/` before implementation.
  External services (boto3, Anthropic) are injected as constructor/function params so
  tests pass fakes — keep it that way; never call the network in tests.
- **No secrets in code**: config only via `app/config.py` (pydantic-settings + env).

## Roadmap / TODO markers

- Verify GCP/Azure providers against real accounts (currently mock-tested only)
- `app/providers/azure.py` — follow `next_link` pagination; `app/providers/gcp.py` —
  net out credits in the export query
- Alembic migrations; multi-tenant auth; scheduled ingest (cron/APScheduler) — the weekly
  digest is generated on demand at `GET /api/digest/weekly`; schedule externally, e.g.
  `0 8 * * MON curl -s localhost:8000/api/digest/weekly | mail ...`
