---
tags: [feature]
status: shipped
updated: 2026-07-17
code: app/web/
---

# Webapp

## Reason

As a SaaS product, CloudBill needs a real product surface, not a lone dashboard
page: navigation, per-task pages, and presentation-ready polish — while keeping
the zero-build-step constraint ([[ADR-002 No-Build Frontend]]).

## Functionality

Server-rendered shells (Jinja2 base template + sidebar) with data loaded from
the JSON API by small per-page scripts:

| Page | Path | Purpose |
|---|---|---|
| Dashboard | `/` | Tiles, stacked daily-cost chart, recent anomalies |
| Anomalies | `/anomalies` | Full list with window/provider filters |
| Ask CloudBill | `/chat-ui` | Chat with suggested questions (`/chat` stays JSON API) |
| Weekly digest | `/digest-ui` | Structured digest + narrative |
| Providers | `/providers` | Connection status cards + manual ingest |

- Shared shell: demo banner + reset button ([[Demo Mode]]), AI-off badge,
  active-nav state, dark mode via CSS custom properties.
- Chart follows the data-viz rules: fixed categorical palette, top-7 + "Other",
  single axis, legend, tooltips, table fallback.

## Non-goals

- No SPA framework/router; each page is independent.
- No auth yet (single tenant) — first thing to add for real SaaS.

## Related

[[Goals]] · [[ADR-002 No-Build Frontend]]
