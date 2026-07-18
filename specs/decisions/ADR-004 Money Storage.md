---
tags: [decision]
status: accepted
date: 2026-07-17
---

# ADR-004: Money stored as NUMERIC(14,6), floats in Python

## Context

Cost amounts arrive as decimal strings from providers; sums feed display,
thresholds, and LLM context — not invoicing or payments.

## Decision

Store amounts as `NUMERIC(14,6)` in Postgres with `asdecimal=False` in
SQLAlchemy, so Python code works with floats; round at API boundaries.

## Reasons

- Exact storage in the DB (no float drift at rest), simple arithmetic in code.
- All downstream uses are analytical/display; cent-perfect accounting is a
  non-goal (see [[Goals]]).

## Consequences

- If CloudBill ever bills customers or reconciles invoices, switch computation
  to `Decimal` end-to-end; this ADR must be superseded first.
