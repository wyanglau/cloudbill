---
tags: [feature]
status: partial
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
- **aws** — shipped: Cost Explorer, daily granularity, grouped by service, paginated.
- **gcp** — planned: BigQuery billing export (the Cloud Billing API has no
  per-service daily cost endpoint). Stub returns 501 with the plan.
- **azure** — planned: Cost Management Query API. Stub returns 501 with the plan.
- In demo mode the registry swaps all three for synthetic providers ([[Demo Mode]]).
- `GET /api/providers` reports per-provider status for the [[Webapp]] providers page.

## Adding a provider (recipe)

1. Subclass `CostProvider`, return `DailyServiceCost` tuples.
2. Register in `app/providers/registry.py` (and `LIVE_IMPLEMENTED` when real).
3. Add a demo catalog entry in `app/providers/demo.py`.
4. Update this note and the [[Webapp]] providers page copy.

## Related

[[Cost Ingestion]] · [[ADR-001 Tech Stack]]
