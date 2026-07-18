---
tags: [moc]
updated: 2026-07-17
---

# CloudBill Spec Vault

Map of content for CloudBill — a multi-cloud billing AI assistant for SMBs.
Open this `specs/` folder (or the repo root) as an Obsidian vault; notes are
linked with wikilinks.

## Why this vault exists

Code says *what* the system does; this vault records *why*: goals, the intended
behavior of each feature, and the reasoning behind decisions. Update the
matching note in the same change that alters a feature.

## Start here

- [[Goals]] — product goals and non-goals

## Features

- [[Cost Ingestion]]
- [[Multi-Cloud Providers]]
- [[Anomaly Detection]]
- [[Billing Chat]]
- [[Weekly Digest]]
- [[Webapp]]
- [[Demo Mode]]

## Decisions

- [[ADR-001 Tech Stack]]
- [[ADR-002 No-Build Frontend]]
- [[ADR-003 AI Model Selection]]
- [[ADR-004 Money Storage]]
- [[ADR-005 Demo Mode Design]]
- [[ADR-006 Design Language]]

## Conventions

- One note per feature; frontmatter carries `status` (`shipped` / `planned`) and `tags`.
- Decisions are append-only ADRs; supersede rather than rewrite.
- Link liberally — `[[Feature]] ← [[ADR]]` connections are the point.
