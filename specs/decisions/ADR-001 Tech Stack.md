---
tags: [decision]
status: accepted
date: 2026-07-17
---

# ADR-001: Tech stack — FastAPI + Postgres + SQLAlchemy

## Context

MVP for a small team; needs async-capable HTTP, first-class OpenAPI, cheap
hosting, and a relational store for time-series-ish cost rows.

## Decision

Python 3.12, FastAPI, SQLAlchemy 2.0, PostgreSQL 16, Docker Compose for dev.
Layered as providers → services → thin API routes, with domain exceptions
translated to a uniform `{success, data, error, meta}` envelope.

## Reasons

- FastAPI: validation at the boundary (Pydantic) + automatic docs for free.
- Postgres: exact `NUMERIC` money storage ([[ADR-004 Money Storage]]) and easy
  aggregate queries for digest/summary.
- Plain SQLAlchemy over an ORM framework: queries stay visible and testable
  against SQLite in memory.

## Consequences

- Alembic is deferred; schema changes need it before production data exists.
- Tests run without Postgres (SQLite), trading a little fidelity for speed.
