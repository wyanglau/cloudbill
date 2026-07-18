---
description: Seed the database with synthetic demo cost data
---

Run `python -m scripts.seed_demo` (inside the venv, or via
`docker compose exec app python -m scripts.seed_demo` if running under Docker).
It inserts ~30 days of synthetic AWS cost data including an EC2 spike, runs the anomaly
scan, and prints what was created. Then confirm the dashboard at http://localhost:8000
shows the chart and flagged anomalies.
