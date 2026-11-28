# ARIA — Autonomous Recruitment Intelligence

> Four AI agents that find, evaluate, engage, and predict so you can hire.

ARIA is a production-grade multi-agent recruitment platform. It indexes
candidates with vector search, scores them with LLMs, drafts personalized
outreach (with built-in A/B testing), and forecasts your future hiring needs.

---

## The four agents

| Agent | What it does | Trigger |
|-------|--------------|---------|
| **Scout** | Embeds candidates with sentence-transformers, runs pgvector similarity search, fills the evaluation queue. | New job role + every 6h |
| **Evaluator** | Scores candidates across 5 dimensions via LLM, learns from rejections via a feedback loop. | After Scout, batch of 100 |
| **Engager** | Drafts personalized outreach. Round-robin A/B test on tone; auto-picks winner after 20 sends each. | Per shortlisted candidate |
| **Predictor** | Analyzes hiring patterns and predicts which roles you'll need next quarter. | Daily |

See [docs/AGENTS.md](docs/AGENTS.md) for the deep dive.

---

## Architecture

```
+-----------+      +-------------+      +-------------------+
|  Browser  +----->+   Nginx     +----->+  Next.js (UI)     |
+-----------+      |  (TLS, RL)  |      +---------+---------+
                   +------+------+                |
                          |                       |
                          v                       v
                  +-------+----------------+ +----+---------------+
                  |   FastAPI Backend      | | WebSocket events   |
                  |   (auth, REST, jobs)   | +--------------------+
                  +---+----------+---------+
                      |          |
            +---------+   +------+--------+
            |             |               |
            v             v               v
       +--------+    +---------+    +------------+
       | Agents |    | Services|    |  External  |
       |        |    | (LLM,   |    |  APIs      |
       | Scout  |    |  Email, |    | OpenRouter |
       | Eval   |    |  Slack) |    | SendGrid   |
       | Engage |    +---------+    | Google     |
       | Predict|                   +------------+
       +---+----+
           |
           v
   +-------+--------+        +----------+
   | PostgreSQL 16  | <----> | Redis 7  |
   | + pgvector     |        | (queues) |
   +----------------+        +----------+
```

Full Mermaid diagram: [docs/architecture.mmd](docs/architecture.mmd).

---

## Quick start

```bash
git clone <repo>
cd aria
cp .env.development .env
docker compose up --build
```

Open:
- **App**: http://localhost:3000
- **API docs**: http://localhost:8000/docs
- **Health**: http://localhost:8000/health

### Demo credentials

The seed script creates a demo recruiter:

```
email:    demo@aria.dev
password: demo1234
```

---

## Tech stack

| Layer | Stack |
|-------|-------|
| Frontend | Next.js 14 (App Router) · TypeScript · TailwindCSS · React Query · Zustand |
| Backend | FastAPI · SQLAlchemy 2.0 (async) · Pydantic v2 · APScheduler · slowapi |
| Data | PostgreSQL 16 + pgvector · Redis 7 |
| ML | sentence-transformers (all-MiniLM-L6-v2) · OpenRouter (GPT-4o-mini, Claude Haiku) |
| Infra | Docker Compose · Nginx · GitHub Actions |
| Observability | structlog · /health subsystem checks |

---

## API documentation

Interactive: http://localhost:8000/docs (Swagger UI) or `/redoc`.

Key endpoints:

| Endpoint | Purpose |
|----------|---------|
| `POST /auth/login` | rate-limited login, returns JWT + httpOnly refresh cookie |
| `POST /auth/refresh` | rotate refresh, get new access token |
| `POST /jobs` | create role, kicks off Scout pipeline |
| `GET /jobs/preview` | estimate matches before posting |
| `POST /jobs/extract-skills` | LLM-extract skills from a JD |
| `GET /candidates/{id}/journey` | timeline of all events for a candidate |
| `POST /agents/{name}/run` | trigger an agent manually |
| `GET /agents/ws/agent-events` | live WebSocket feed of agent activity |
| `GET /outreach/ab-tests` | A/B test status for a job role |
| `GET /analytics/export/pdf` | hiring report PDF |
| `GET /search?q=&type=` | unified search |

---

## Environment variables

| Variable | Default | Purpose |
|----------|---------|---------|
| `DATABASE_URL` | `postgresql+asyncpg://aria_user:aria_secret@postgres:5432/aria_db` | Postgres + pgvector DSN |
| `REDIS_URL` | `redis://redis:6379` | Redis queues / cache |
| `OPENROUTER_API_KEY` | _required_ | LLM access |
| `JWT_SECRET` | _required in production_ | JWT signing key, 32+ random characters (`python -c "import secrets; print(secrets.token_hex(32))"`). Without it, development uses a random per-start secret and production refuses to start |
| `SEED_DEMO_DATA` | `false` | Load fake demo candidates and the demo account (testing only) |
| `JWT_EXPIRE_MINUTES` | `10080` | Access token TTL |
| `REFRESH_TOKEN_EXPIRE_DAYS` | `30` | Refresh token TTL |
| `SENDGRID_API_KEY` | _optional_ | Enables real email send |
| `FROM_EMAIL` | `noreply@aria.dev` | Outbound from address |
| `FRONTEND_URL` | `http://localhost:3000` | Used in invite/reset links + CORS |
| `GOOGLE_CLIENT_ID` / `GOOGLE_CLIENT_SECRET` | _optional_ | Enables Google OAuth |
| `SLACK_BOT_TOKEN` / `SLACK_CHANNEL_ID` | _optional_ | Daily digest to Slack |
| `ENVIRONMENT` | `development` | `development` / `staging` / `production` |
| `LOG_LEVEL` | `INFO` | structlog level |
| `DEBUG` | `false` | Verbose tracebacks |

---

## Tests

Backend:
```bash
cd backend && pytest
```

Frontend (Jest):
```bash
cd frontend && npm test
```

End-to-end (Playwright):
```bash
cd e2e && npx playwright install && npx playwright test
```

---

## Project structure

```
aria/
├── backend/
│   ├── app/
│   │   ├── agents/        # Scout, Evaluator, Engager, Predictor, Orchestrator
│   │   ├── core/          # logging
│   │   ├── middleware/    # sanitize, rate-limit
│   │   ├── models/        # SQLAlchemy 2.0 models
│   │   ├── routers/       # FastAPI routers
│   │   ├── schemas/       # Pydantic v2 schemas
│   │   ├── services/      # embedding, LLM, email, slack, ...
│   │   ├── auth.py        # JWT helpers
│   │   ├── config.py      # settings
│   │   ├── database.py    # async engine
│   │   ├── main.py        # FastAPI app + lifespan
│   │   └── seed.py        # demo data
│   ├── alembic/           # migrations
│   ├── templates/         # email + PDF templates
│   ├── tests/             # pytest suite
│   └── scripts/           # backup, ops scripts
├── frontend/
│   ├── src/
│   │   ├── app/           # Next.js pages
│   │   ├── components/    # UI + feature components
│   │   ├── hooks/         # React hooks
│   │   ├── lib/           # api client, auth helpers
│   │   └── store/         # Zustand stores
│   └── jest.config.js
├── nginx/                 # reverse proxy
├── e2e/                   # Playwright suite
├── docs/                  # AGENTS.md, architecture.mmd
├── docker-compose.yml
└── .github/workflows/     # CI + daily backup
```

---

## Roadmap

- ✅ Phase 1: core agents, dashboard, outreach, predictions
- ✅ Phase 2: refresh tokens, Google OAuth, A/B testing, feedback loop, rate
  limiting, weekly digest, candidate portal, team management
- 🔜 Phase 3: ATS integrations (Greenhouse, Lever), ML-driven response-time
  modeling, multi-tenant billing, on-premise deployment guide

---

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md) for branching, code style, and PR rules.
