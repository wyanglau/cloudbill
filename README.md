# CloudBill

Multi-cloud billing AI assistant for SMBs. Ingests AWS Cost Explorer data
(GCP/Azure stubbed for live use, fully working in demo mode), flags >20%
day-over-day spend spikes, answers billing questions in plain English via
Claude, and generates a weekly cost digest — behind a multi-page webapp.

## Demo mode (zero credentials)

```bash
DEMO_MODE=true docker compose up --build
open http://localhost:8000
```

All three providers serve deterministic synthetic data (auto-seeded, with
scripted spikes so anomalies always show), and chat/digest fall back to
data summaries if no `ANTHROPIC_API_KEY` is set. Use the in-app
"Reset demo data" button (or `POST /api/demo/reset`) between presentations.

## Real use

```bash
cp .env.example .env          # AWS creds (ce:GetCostAndUsage) + optional ANTHROPIC_API_KEY
docker compose up --build
curl -X POST 'localhost:8000/api/ingest/aws?days=30'
```

## Webapp pages

`/` home · `/dashboard` · `/anomalies` · `/chat-ui` (ask questions) · `/digest-ui` · `/providers`

Ask via API:

```bash
curl -s -X POST localhost:8000/chat -H 'content-type: application/json' \
  -d '{"question": "Why did my bill spike this week?"}'
```

## Docs

- `CLAUDE.md` — architecture, commands, conventions.
- `specs/` — Obsidian-compatible spec vault: goals, one note per feature, and
  decision records (open the folder as a vault; start at `specs/Home.md`).
