---
tags: [goals]
updated: 2026-07-17
---

# Goals

## Product goal

Give small and mid-sized businesses a single place to **understand** their cloud
spend across AWS, GCP, and Azure — not just see it. The differentiator is the
explanation layer: anomaly flags, plain-English answers, and a weekly narrative,
rather than raw cost tables.

## Why (reasons)

- SMBs rarely have FinOps staff; cloud bills are opaque and surprises are common.
- Native consoles are per-cloud; multi-cloud shops lack one view.
- LLMs make "why did my bill spike?" answerable in plain language cheaply
  ([[ADR-003 AI Model Selection]]).

## Current goals (MVP → SaaS demo)

1. Read-only, trustworthy ingestion of daily per-service costs ([[Cost Ingestion]]).
2. Catch >20% day-over-day spikes automatically ([[Anomaly Detection]]).
3. Answer billing questions from real data, never invented numbers ([[Billing Chat]]).
4. Weekly digest an owner can read in one minute ([[Weekly Digest]]).
5. A webapp frontend that feels like a SaaS product ([[Webapp]]).
6. A demo mode so the product can be presented with zero cloud credentials
   ([[Demo Mode]]).

## Non-goals (for now)

- Multi-tenant auth/billing — single tenant until product validation.
- Cost *optimization automation* (rightsizing actions); we only recommend.
- Real-time streaming costs; daily granularity matches provider billing APIs.
- GCP/Azure live integrations — stubbed with plans ([[Multi-Cloud Providers]]).
