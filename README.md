# ARIA — Autonomous Recruitment Intelligence

> Four AI agents that find, evaluate, engage and predict, so recruiters spend their
> time on people instead of paperwork.

## Why ARIA exists

Hiring teams lose most of their week to work that doesn't need human judgement:
reading hundreds of CVs that were never a fit, scoring candidates inconsistently,
writing the same outreach email again and again, and finding out about next
quarter's hiring needs only when the requisition lands.

ARIA takes that work over and leaves the decisions with people:

- **Find the right candidates fast.** Every candidate is matched against each new role
  by meaning, not just keywords, and the closest fits are queued for review.
- **Score consistently and explain why.** Each candidate gets the same five-part
  assessment (technical, experience, culture, assessment, availability) with a summary
  and recommendation, so a shortlist can be compared and defended.
- **Learn from the recruiter.** When a recruiter rejects a candidate and gives a reason,
  ARIA adjusts how much each part of the score counts for that role.
- **Reach out personally, and measure what works.** ARIA drafts a tailored email for
  every approved candidate, A/B-tests two tones, and switches to the tone that gets
  more replies.
- **See hiring needs coming.** It analyses past roles and forecasts which positions and
  skills will be needed next.

**Humans stay in charge.** ARIA recommends and drafts. A recruiter approves or rejects
every candidate and every message before anything is sent. Protected characteristics
are not part of the scoring.

**Who it's for:** in-house talent teams, recruitment agencies and founders hiring
without a dedicated recruiter.

---

## How it works

| Agent | What it does | When it runs |
|-------|--------------|--------------|
| **Scout** | Turns candidates and the job into embeddings (sentence-transformers), finds the closest matches with pgvector, skips anyone already evaluated, and queues the rest. | When a job is created, then every 6 hours |
| **Evaluator** | Scores each queued candidate on five dimensions with an LLM, combines that with the match score, and shortlists at 75+. Without an LLM key it uses a skill-based formula, clearly labelled. Learns from rejection reasons. | After Scout |
| **Engager** | Drafts personalised outreach for approved candidates, alternates two tones (warm / direct), and picks the winner after 20 sends each. | When a candidate is approved |
| **Predictor** | Analyses recent roles and skills and forecasts the next hires. | Daily |

The recruiter's loop: **create a job → review the shortlist → approve or reject (with a
reason) → review and send the drafted outreach.**

Deep dive: [docs/AGENTS.md](docs/AGENTS.md) · Architecture: [docs/architecture.mmd](docs/architecture.mmd)

```
Browser ──► Next.js UI (3000) ──► FastAPI backend (8000) ──► Agents
                                        │                      │
                                        ▼                      ▼
                         PostgreSQL 16 + pgvector  ◄──►  Redis 7 (queues, cache)
                         (migrated by Alembic)           OpenRouter LLM (optional)
```

---

## Quick start

Requirements: Docker Desktop (or Docker Engine with Compose).

```bash
git clone https://github.com/dkwarude-cell/HRAutomation.git
cd HRAutomation
cp .env.example .env          # then set JWT_SECRET (and OPENROUTER_API_KEY for AI scoring)
docker compose up -d --build
```

Open **http://localhost:3000** and choose **Create an account**. ARIA starts empty:
there is no demo data and no demo login.

| What | Where |
|------|-------|
| Web app | http://localhost:3000 |
| API docs (Swagger) | http://localhost:8000/docs |
| Health check | http://localhost:8000/health |

Notes:
- **Database migrations run automatically at startup.** A database created by older
  versions is detected and upgraded in place.
- **Backups:** the `db-backup` service writes a compressed dump to `./backups` daily,
  and retries after 5 minutes if a run fails.
- **Without `OPENROUTER_API_KEY`:** ARIA still works with formula-based scoring and template
  emails, and no candidate data is sent to any AI provider.
- **Port 5432 already in use:** if another Postgres runs on your machine, map ARIA's
  database to another port in a local `docker-compose.override.yml`.
- **Demo data for testing:** set `SEED_DEMO_DATA=true` before the first start.

---

## Configuration

| Variable | Default | Purpose |
|----------|---------|---------|
| `JWT_SECRET` | _required in production_ | Login token signing key, 32+ random characters. Development uses a random per-start secret if unset; production refuses to start. |
| `OPENROUTER_API_KEY` | _empty_ | Enables LLM scoring, outreach drafting and forecasts |
| `ENVIRONMENT` | `development` | `development` / `staging` / `production` |
| `SEED_DEMO_DATA` | `false` | Load fake demo candidates and a demo account (testing only) |
| `DATABASE_URL` | `postgresql+asyncpg://aria_user:aria_secret@postgres:5432/aria_db` | Postgres + pgvector |
| `REDIS_URL` | `redis://redis:6379` | Queues and cache |
| `JWT_EXPIRE_MINUTES` | `10080` | Access token lifetime |
| `REFRESH_TOKEN_EXPIRE_DAYS` | `30` | Refresh token lifetime |
| `SENDGRID_API_KEY` | _empty_ | Real email sending (otherwise simulated) |
| `FROM_EMAIL` | `noreply@aria.dev` | Sender address |
| `FRONTEND_URL` | `http://localhost:3000` | Links in emails, CORS |
| `GOOGLE_CLIENT_ID` / `GOOGLE_CLIENT_SECRET` | _empty_ | Google sign-in |
| `SLACK_BOT_TOKEN` / `SLACK_CHANNEL_ID` | _empty_ | Weekly digest to Slack |
| `LOG_LEVEL` | `INFO` | Log level |

---

## Running the tests

The backend tests run against a real PostgreSQL database named `aria_test`, built by the
same migrations as production. Each test runs in a transaction that is rolled back, so
your real data is never touched. The suite refuses to run against a database whose name
doesn't contain `test`.

```bash
docker compose up -d postgres redis
docker compose run --rm backend sh -c "pip install -q -r requirements-dev.txt && pytest"
```

Frontend (Jest): `cd frontend && npm test` · End-to-end (Playwright): `cd e2e && npx playwright test`

---

## Tech stack

| Layer | Stack |
|-------|-------|
| Frontend | Next.js 14 (App Router), TypeScript, Tailwind CSS, React Query, Zustand |
| Backend | FastAPI, SQLAlchemy 2 (async), Pydantic v2, Alembic, APScheduler, slowapi |
| Data | PostgreSQL 16 + pgvector, Redis 7 |
| AI | sentence-transformers (all-MiniLM-L6-v2) for matching, OpenRouter LLMs for scoring and drafting |
| Infra | Docker Compose, Nginx |

---

## Project structure

```
backend/
  app/
    agents/      Scout, Evaluator, Engager, Predictor, Orchestrator
    routers/     REST API
    models/      SQLAlchemy models
    services/    embeddings, LLM, email, Slack, PDF
    config.py    settings      database.py   engine + migrations at startup
  alembic/       database migrations
  tests/         pytest suite (real Postgres)
  scripts/       backup script
frontend/        Next.js app
nginx/           reverse proxy
e2e/             Playwright tests
docs/            agent deep dive, architecture diagram
```

---

## Branches

| Branch | Purpose |
|--------|---------|
| `main` | Released version |
| `develop` | Integration branch: finished work is merged here before release |
| `fix/*`, `feature/*` | One branch per change, merged into `develop` |

See [CONTRIBUTING.md](CONTRIBUTING.md) for code style and pull-request rules.

---

## Roadmap

- Done: four agents, dashboard, outreach with A/B testing, feedback loop, refresh tokens,
  rate limiting, team management, candidate portal
- Done (reliability pass): real sign-up, no demo data by default, approve/reject fixes,
  concurrent-safe evaluator, skill-based fallback scoring, required JWT secret, automatic
  migrations, reliable backups, Postgres test suite
- Next: reject-reason picker in the UI, ATS integrations (Greenhouse, Lever),
  multi-tenant billing, on-premise deployment guide
