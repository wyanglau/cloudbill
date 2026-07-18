<div align="center">

# CloudBill

**Know *why* the bill went up.**

A self-hosted, multi-cloud billing assistant that records your AWS / GCP / Azure
spend every day, drags a highlighter across the line that jumped, and explains
the change in plain English — before the invoice does.

![Python 3.11+](https://img.shields.io/badge/python-3.11%2B-3776AB?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-backend-009688?logo=fastapi&logoColor=white)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-16-4169E1?logo=postgresql&logoColor=white)
![Tests](https://img.shields.io/badge/tests-74%20passing%20·%2092%25%20cov-0ca30c)
![License: MIT](https://img.shields.io/badge/license-MIT-F5E663)

![CloudBill preview — landing page, dashboard, anomalies, chat, digest](docs/preview.gif)

</div>

## Why this exists

CloudBill started as a personal itch: every month the cloud bill arrived with a
number I didn't expect, and finding *which service* jumped *on which day* meant
clicking through three different cloud consoles. None of them would just tell me.

So I built the tool I wanted — one place that watches daily spend across clouds,
flags the suspicious line the next morning, and answers "why did my bill spike?"
like a person would. It turned out useful enough that keeping it to myself felt
wasteful. **It's open source now — take it, run it, break it, improve it.**

## What it does

- 📥 **Daily ingestion, strictly read-only** — AWS Cost Explorer, your GCP
  BigQuery billing export, and Azure Cost Management. One IAM permission for
  AWS (`ce:GetCostAndUsage`); reader roles elsewhere. Idempotent upserts, so
  re-runs never corrupt history.
- 🖍️ **Anomaly detection** — any service rising more than 20% day-over-day
  (threshold tunable) lands on the anomaly ledger with before/after amounts,
  not just an alert. The yellow highlighter you see everywhere *is* the data
  encoding.
- 💬 **Ask your bill questions** — `POST /chat` (or the chat page) answers from
  your actual cost data via Claude. No API key? It degrades to a deterministic
  data summary instead of failing.
- 📰 **Weekly digest** — total vs last week, top cost drivers, biggest changes,
  and recommendations in under a minute of reading.
- 🖥️ **A real webapp** — landing page, dashboard with a stacked daily-cost
  chart, filterable anomaly ledger, chat, digest, and provider status pages.
  Dark mode included. No build step: Jinja2 + vanilla JS + Chart.js.
- 🎭 **Demo mode** — `DEMO_MODE=true` and all three clouds serve deterministic
  synthetic data (with scripted spikes), auto-seeded on startup. Present or
  evaluate the whole product with **zero credentials**.

## Quick start — 60 seconds, no cloud account

```bash
git clone https://github.com/wyanglau/cloudbill.git && cd cloudbill
DEMO_MODE=true docker compose up --build
open http://localhost:8000
```

That's it. Explore the dashboard, click through the flagged anomalies, ask the
chat why the bill spiked. "Reset demo data" in the banner re-rolls the dataset.

## Connect your own clouds

```bash
cp .env.example .env   # then fill in what you use
docker compose up --build
curl -X POST 'localhost:8000/api/ingest/aws?days=30'
```

| Cloud | What you configure | Access needed |
|---|---|---|
| **AWS** | standard credential chain (`AWS_ACCESS_KEY_ID` / profile) | `ce:GetCostAndUsage` only |
| **GCP** | `GCP_BILLING_TABLE` → your [BigQuery billing export](https://cloud.google.com/billing/docs/how-to/export-data-bigquery) table + ADC | read-only BigQuery |
| **Azure** | `AZURE_SUBSCRIPTION_ID` + service principal env vars | Cost Management Reader |

Optional AI: set `ANTHROPIC_API_KEY` (default model `claude-haiku-4-5`,
override with `ANTHROPIC_MODEL`) for real natural-language answers and digest
narratives. Without it, everything still works with deterministic fallbacks.

Schedule ingestion however you like — it's one idempotent HTTP call:

```cron
0 7 * * * curl -s -X POST localhost:8000/api/ingest/aws?days=3
```

## How it's built

```
cloud billing APIs ──> providers/ ──> ingestion ──> PostgreSQL ──> anomaly scan
                        (pluggable)                     │
                                     chat & digest <────┘──> dashboard API
                                     (Claude, optional)
```

FastAPI + SQLAlchemy 2.0 + PostgreSQL; every JSON response uses a
`{success, data, error, meta}` envelope; domain errors map to honest status
codes (unconfigured provider → `501` with the exact env var to set).
`CostProvider` is a small interface — adding a cloud is a subclass + registry
entry, and the [spec vault](specs/Home.md) documents the recipe.

## For contributors

```bash
python3.12 -m venv .venv && .venv/bin/pip install -e '.[dev,gcp,azure]'
.venv/bin/pytest --cov=app          # 74 tests, SQLite in-memory, no network
```

- `CLAUDE.md` — architecture, commands, and conventions (works for humans too).
- `specs/` — an **Obsidian-compatible vault**: product goals, one note per
  feature, and ADRs recording why decisions were made. Open the folder as a
  vault, start at `specs/Home.md`.
- Tests never touch the network; cloud SDK clients are injected so providers
  are tested against faked API responses.

## Honest limitations

- **Single tenant, no auth** — run it on your own machine or behind your own
  proxy. Do not expose it to the internet as-is.
- **GCP/Azure providers are mock-tested, not yet battle-tested** — they follow
  the documented API shapes and have thorough unit tests, but I've only
  verified AWS against a real account so far. Watch your first real ingest and
  file an issue if anything looks off.
- Daily granularity (matches what billing APIs actually provide), no
  seasonality model yet, no in-app scheduler (use cron).

## License

[MIT](LICENSE). Built out of personal need, shared in the hope it saves you a
surprise invoice or two.
