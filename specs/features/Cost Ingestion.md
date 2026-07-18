---
tags: [feature]
status: shipped
updated: 2026-07-17
code: app/services/ingestion.py, app/providers/
---

# Cost Ingestion

## Reason

Every other feature (chart, chat, digest, anomalies) is only as good as the
cost history in Postgres. Ingestion must be safe (read-only), repeatable, and
idempotent so scheduled or manual re-runs never corrupt data.

## Functionality

- `POST /api/ingest/{provider}?days=N` fetches daily per-service costs from the
  provider and upserts into `cost_records` (unique on provider+service+day).
- Unchanged rows are skipped; changed amounts are updated (providers restate
  recent days).
- Every ingest immediately re-scans the window (plus one baseline day before it)
  for anomalies — see [[Anomaly Detection]].
- Providers are pluggable — see [[Multi-Cloud Providers]].

## Constraints

- Cloud access is **read-only**; AWS needs only `ce:GetCostAndUsage`.
- Zero-amount rows are dropped at parse time to keep the table lean.
- No scheduler in-app yet; run via cron/CI (documented in CLAUDE.md).

## Related

[[ADR-001 Tech Stack]] · [[ADR-004 Money Storage]] · [[Demo Mode]]
