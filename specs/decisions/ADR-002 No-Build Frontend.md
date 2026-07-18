---
tags: [decision]
status: accepted
date: 2026-07-17
---

# ADR-002: No-build frontend (Jinja2 + vanilla JS + Chart.js)

## Context

The goal offered React or plain HTML. The product surface is five data pages,
one contributor, and a hard requirement to stay demo-able anywhere.

## Decision

Server-rendered Jinja2 shells + small per-page vanilla-JS modules + Chart.js
from a CDN. No bundler, no node toolchain. Revisit only if the UI needs
client-side routing, shared mutable state, or a component library.

## Reasons

- Zero build step keeps Docker image simple and dev loop instant.
- Five pages with independent data needs don't justify SPA state management.
- Accessibility/dark-mode handled with CSS custom properties and the validated
  chart palette.

## Consequences

- Some duplication across page scripts (accepted; shared.js holds helpers).
- If SaaS multi-tenancy lands, an auth-aware frontend rebuild is possible —
  this decision optimizes for now, not forever. See [[Webapp]].
