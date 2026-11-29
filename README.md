# ESTARA

ESTARA is an AI sales assistant for property developers and brokers. Its agent, **Priya**, answers
buyer enquiries by voice (Vapi) or chat. She works through the buyer's needs, recommends properties
from your own approved listings, handles objections honestly and books a site visit request. Your
team then confirms the visit in the dashboard and gets a clear summary of each call.

This repository is a complete demo, safe to share publicly. Everything in it is fictional: 1,182
properties in 33 cities across 8 countries, the developers and projects, and all the people. It
runs on free plans only: GitHub, Render, Supabase and Vapi's free credit.

| Part | Where | What it is |
| --- | --- | --- |
| `backend/` | Render web service (Python 3.12, FastAPI) | API, rules, CRM, the Vapi tool gateway, the simulated call |
| `frontend/` | Render static site (Next.js static export) | Public website, the "Talk to Priya" page, staff dashboard |
| `dataset/` | in the repo | Generator, validator and the 1,182-property dataset (JSON and CSV) |
| `vapi/` | for review | Exported tool definitions (`tools.json`) and Priya's instructions (`assistant_prompt.md`); regenerate with `python scripts/export_vapi.py` |
| `supabase/cron.sql` | Supabase SQL editor | Keep-awake ping and demo reset every 6 hours |
| `render.yaml` | Render Blueprint | Creates both Render services in one go |
| `e2e/smoke.mjs` | your machine or CI | Browser test of the whole demo, at desktop and phone width |

## Honesty rules built into the code

- Priya has no facts of her own. Every price, date, size and availability she says comes from a
  tool that reads the database. Tool answers are ready-to-speak text (lakh, crore, AED, £), so the
  language model never makes up a number.
- A budget marked maximum, fixed or preferred is never exceeded. A flexible budget may stretch, by
  10% by default, and Priya says so when it does. When she widens the area, bedroom count or type
  to find a match, she says that too.
- Lead scores and stage changes follow fixed, explainable rules. The AI can move a lead forward,
  but never into the staff-only stages (completed visit, negotiation, converted, lost).
- The AI can only request a site visit. A signed-in staff member confirms it.
- In demo mode, a request to speak to a human books a callback instead of dialling anyone.

## Start here

- Run it on your computer: [docs/local-development.md](docs/local-development.md)
- Put it online for free: [docs/deployment.md](docs/deployment.md), which links to the Supabase,
  Render and Vapi guides
- Show the demo to someone: [docs/demo.md](docs/demo.md)
- How it fits together: [docs/architecture.md](docs/architecture.md)

All guides are in [docs/](docs/):

- [installation](docs/installation.md)
- [local development](docs/local-development.md)
- [deployment](docs/deployment.md)
- [Supabase](docs/supabase.md)
- [Render](docs/render.md)
- [Vapi setup](docs/vapi-setup.md)
- [tool sync](docs/tool-sync.md)
- [dataset](docs/dataset.md)
- [import](docs/import.md)
- [demo](docs/demo.md)
- [architecture](docs/architecture.md)
- [troubleshooting](docs/troubleshooting.md)
- [sales intelligence upgrade](docs/sales-intelligence-upgrade.md)\n- [production upgrade](docs/production-upgrade.md)
- [test results](docs/test-results.md)

## Demo sign-ins

| Role | Email | Password |
| --- | --- | --- |
| Sales manager | manager@estara-demo.com | `DEMO_PASSWORD`, default `EstaraDemo2026!` (shown on the sign-in page in demo mode) |
| Sales agent | agent@estara-demo.com | the same |
| Administrator | owner@estara-demo.com | `SEED_ADMIN_PASSWORD`, which is private and never published |

## Status

What has been tested here:

- Backend: 49 tests.
- Dataset: the validator passes.
- Website and dashboard: type check, lint and build pass.
- Whole demo: the end-to-end browser test passes 16 of 16, against a local database.

Not live-tested:

- **Live voice through Vapi and the deployed Render and Supabase services.** These need your
  accounts and keys. [docs/deployment.md](docs/deployment.md) has the exact steps, and the
  dashboard's Voice tools page shows each tool's real status.
- **Running in your accounts.** Nothing here claims to be deployed until you have done it.
