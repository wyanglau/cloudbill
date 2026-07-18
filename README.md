# CloudBill

Multi-cloud billing AI assistant for SMBs (MVP). Ingests AWS Cost Explorer data
(GCP/Azure stubbed), flags >20% day-over-day spend spikes, answers billing questions in
plain English via Claude, and generates a weekly cost digest — with a one-page dashboard.

## Quick start

```bash
cp .env.example .env          # add ANTHROPIC_API_KEY for AI answers (optional)
docker compose up --build
docker compose exec app python -m scripts.seed_demo   # demo data, no AWS account needed
open http://localhost:8000
```

Ask a question:

```bash
curl -s -X POST localhost:8000/chat -H 'content-type: application/json' \
  -d '{"question": "Why did my bill spike this week?"}'
```

See `CLAUDE.md` for architecture, commands, and conventions.
