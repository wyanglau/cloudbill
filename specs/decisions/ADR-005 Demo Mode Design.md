---
tags: [decision]
status: accepted
date: 2026-07-17
---

# ADR-005: Demo mode as a provider-level swap

## Context

We need a presentation mode ([[Demo Mode]]) with realistic, multi-cloud data
and guaranteed anomalies. Options considered:

1. SQL fixture dump loaded at startup
2. A separate "demo app" deployment with canned JSON
3. Swap the provider layer for synthetic providers (chosen)

## Decision

`DEMO_MODE=true` makes the registry return `DemoCostProvider` for aws/gcp/azure.
Data is generated deterministically (seeded RNG per provider+service+date) with
scripted spikes, then flows through the **real** ingestion, anomaly, chat, and
digest code paths. Startup auto-seeds; `POST /api/demo/reset` re-seeds.

## Reasons

- Exercises the production pipeline — a demo that bypasses ingestion would let
  real bugs hide behind fixtures.
- Deterministic generation keeps resets/restarts stable on stage.
- Spikes relative to "today" mean the demo always shows a *recent* anomaly, no
  matter when it's run.
- Provider-level swap keeps demo knowledge out of services/routes entirely
  (one `if` in the registry, one guard in the reset service).

## Consequences

- Demo data changes daily (dates roll); screenshots won't be byte-stable.
- The stub 501 behavior for gcp/azure is not visible in demo mode — the
  providers page labels cards `· demo` to compensate.
