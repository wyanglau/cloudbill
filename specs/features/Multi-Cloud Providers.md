---
tags: [feature]
status: shipped (gcp/azure unverified against real accounts)
updated: 2026-07-17
code: app/providers/
---

# Multi-Cloud Providers

## Reason

SMB customers increasingly run on more than one cloud; a single-provider tool
loses to the native console. The provider layer is an abstraction from day one
so adding a cloud is additive, not a refactor.

## Functionality

- `CostProvider` interface: `fetch_daily_costs(start, end) -> DailyServiceCost[]`.
- Registry maps names → implementations; unknown names are a 404.
- **aws** — Cost Explorer (`ce:GetCostAndUsage`), daily granularity, grouped by
  service, paginated. Verified against a real account.
- **gcp** — BigQuery billing export (the Cloud Billing API has no per-service
  daily cost endpoint). Needs `GCP_BILLING_TABLE` (`project.dataset.table`);
  auth via Application Default Credentials; read-only BigQuery access suffices.
  TODO: net out credits.
- **azure** — Cost Management Query API: ActualCost, Daily granularity, grouped
  by ServiceName, subscription scope. Needs `AZURE_SUBSCRIPTION_ID` +
  DefaultAzureCredential (Cost Management Reader role). TODO: `next_link`
  pagination.
- Unconfigured gcp/azure raise `ProviderNotConfiguredError` → HTTP 501 with the
  exact env var to set; the providers page shows "Needs configuration".
- GCP/Azure SDKs are optional extras (`pip install '.[gcp,azure]'`); the Docker
  image installs both. Missing packages degrade to the same 501 guidance.
- In demo mode the registry swaps all three for synthetic providers ([[Demo Mode]]).
- `GET /api/providers` reports per-provider status for the [[Webapp]] providers page.

## Verification status

aws: live-verified. gcp/azure: implemented against the documented API shapes
with fake-client unit tests (query construction, parsing, error wrapping,
zero/malformed row handling) — **not yet run against real GCP/Azure accounts**;
first real ingest should be watched (see TODOs above).

## Adding a provider (recipe)

1. Subclass `CostProvider`, return `DailyServiceCost` tuples.
2. Register in `app/providers/registry.py` (+ `_is_configured` check).
3. Add a demo catalog entry in `app/providers/demo.py`.
4. Update this note and the [[Webapp]] providers page copy.

## Related

[[Cost Ingestion]] · [[ADR-001 Tech Stack]]
