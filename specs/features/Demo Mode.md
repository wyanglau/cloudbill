---
tags: [feature]
status: shipped
updated: 2026-07-17
code: app/providers/demo.py, app/services/demo.py, app/api/routes/demo.py
---

# Demo Mode

## Reason

Selling/presenting the product must not require a real cloud account, live
spend, or an Anthropic key. Demo mode makes every feature — multi-cloud chart,
anomalies, chat, digest — work out of the box in a presentation.

## Functionality

- Enable with `DEMO_MODE=true` (see `.env.example`; also a docker-compose var).
- The provider registry swaps **all three** providers for `DemoCostProvider`:
  deterministic synthetic daily costs (seeded by provider+service+date, so
  restarts and re-ingests produce identical data).
- Each provider catalog scripts one spike so anomaly detection always has
  something recent to show (AWS EC2 ×2.4 two days ago, GCP BigQuery ×1.9,
  Azure VMs ×1.6).
- On startup the DB is auto-seeded with 30 days across aws/gcp/azure.
- `POST /api/demo/reset` wipes and re-seeds (403 unless demo mode is on).
- UI: warning badge + banner with a reset button on every page; `GET /api/meta`
  exposes `demo_mode` so the frontend knows.
- Chat/digest fall back to deterministic summaries when no `ANTHROPIC_API_KEY`
  is set, so the demo needs zero external services.

## Design notes

See [[ADR-005 Demo Mode Design]] for why this is a provider-level swap rather
than fixture rows or a separate app.

## Related

[[Multi-Cloud Providers]] · [[Webapp]]
