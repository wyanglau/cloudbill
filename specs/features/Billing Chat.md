---
tags: [feature]
status: shipped
updated: 2026-07-17
code: app/services/chat.py, app/services/context.py, app/api/routes/chat.py
---

# Billing Chat

## Reason

Owners don't want dashboards, they want answers ("why did my bill spike?").
Natural-language Q&A over the ingested data is the headline feature.

## Functionality

- `POST /chat` with `{question}` (1–2000 chars, validated at the boundary).
- A context builder summarizes the DB: totals by provider, top services,
  last-7 vs previous-7 days, recent anomalies. The model answers **only** from
  this context and is instructed never to invent numbers.
- Model: env-configurable Claude, default `claude-haiku-4-5`
  ([[ADR-003 AI Model Selection]]).
- **No API key → graceful fallback**: the endpoint returns the deterministic
  data summary with a note, so the product (and [[Demo Mode]]) works without AI.
- Webapp page at `/chat-ui` with suggested questions ([[Webapp]]).

## Guardrails

- Read-only: chat has no tools, no write path.
- AI failures map to a 502 envelope; questions failing validation to 422.

## Related

[[Weekly Digest]] · [[Anomaly Detection]]
