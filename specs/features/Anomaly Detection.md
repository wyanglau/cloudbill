---
tags: [feature]
status: shipped
updated: 2026-07-17
code: app/services/anomaly.py
---

# Anomaly Detection

## Reason

The single most common SMB pain is the surprise bill. Catching a spike the day
after it starts — not at month end — is the core "assistant" value.

## Functionality

- Rule: flag when a service's spend rises **strictly more than 20%**
  (`ANOMALY_THRESHOLD_PCT`) vs the previous calendar day.
- Noise floor: previous day must be ≥ $1 (`ANOMALY_MIN_SPEND_USD`) so penny
  services can't produce 400% "spikes".
- Gaps (missing previous day) are skipped rather than guessed.
- Detection is a **pure function** over cost rows — no DB, trivially testable;
  persistence/dedup lives in the ingestion pipeline ([[Cost Ingestion]]).
- Anomalies are stored once (unique provider+service+day) and surfaced in the
  [[Webapp]], in [[Billing Chat]] context, and counted in the [[Weekly Digest]].

## Known limitations / next steps

- New services appearing with significant spend aren't flagged (no baseline) —
  TODO in code.
- Single-day rule only; no seasonality/trend model yet. A rolling-window z-score
  is the likely v2.

## Related

[[Goals]] · [[ADR-004 Money Storage]]
