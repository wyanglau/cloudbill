---
tags: [feature]
status: shipped
updated: 2026-07-17
code: app/web/
---

# Webapp

## Reason

As a SaaS product, CloudBill needs a real product surface: a home page that
sells the idea in one gesture, navigation, per-task pages, and
presentation-ready polish — while keeping the zero-build-step constraint
([[ADR-002 No-Build Frontend]]). Visual identity is defined in
[[ADR-006 Design Language]].

## Functionality

`/` is the **home page**: standalone marketing shell whose hero is a mock daily
statement — rows fade in and the anomalous line gets swiped by the highlighter,
demonstrating the product before a word is read. CTAs lead into the app.

App pages share the ink-sidebar shell (Jinja2 base template) with data loaded
from the JSON API by small per-page scripts:

| Page | Path | Purpose |
|---|---|---|
| Dashboard | `/dashboard` | Tiles, stacked daily-cost chart, recent anomalies |
| Anomalies | `/anomalies` | Full list with window/provider filters |
| Ask CloudBill | `/chat-ui` | Chat with suggested questions (`/chat` stays JSON API) |
| Weekly digest | `/digest-ui` | Structured digest + narrative |
| Providers | `/providers` | Connection status cards + manual ingest |

- Shared shell: demo banner + reset button ([[Demo Mode]]), AI-off badge,
  active-nav highlighter tick, dark mode via CSS custom properties.
- Anomalous figures across all tables carry the `.hl` highlighter mark — the
  brand signature is the data encoding.
- Chart follows the data-viz rules: fixed categorical palette, top-7 + "Other",
  single axis, legend, tooltips, table fallback.

## Non-goals

- No SPA framework/router; each page is independent.
- No auth yet (single tenant) — first thing to add for real SaaS.

## Related

[[Goals]] · [[ADR-002 No-Build Frontend]] · [[ADR-006 Design Language]]
