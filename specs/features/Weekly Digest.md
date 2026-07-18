---
tags: [feature]
status: shipped
updated: 2026-07-17
code: app/services/digest.py, app/api/routes/digest.py
---

# Weekly Digest

## Reason

Pull beats push for busy owners only if the pull is tiny: one narrative per
week — what you spent, what changed, what to do about it.

## Functionality

- `GET /api/digest/weekly` compares the last 7 full days to the 7 before:
  totals, % change, top 5 drivers, 5 biggest per-service changes, anomaly count.
- Narrative: Claude writes Summary / What changed / Recommendations from the
  computed JSON (never raw DB access). Without an API key a deterministic
  templated narrative is produced instead.
- Webapp page at `/digest-ui` renders the structured data plus the narrative
  ([[Webapp]]).
- Scheduling is external (cron + email/Slack of the endpoint output) — an
  in-app scheduler was deliberately deferred.

## Related

[[Billing Chat]] · [[Anomaly Detection]] · [[ADR-003 AI Model Selection]]
