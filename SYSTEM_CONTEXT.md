# ARIA — System Context & Deployment Guide

> **Autonomous Recruitment Intelligence Agent** — Full-stack multi-agent AI hiring platform built on top of Redrob.

---

## Table of Contents

1. [What ARIA Does](#1-what-aria-does)
2. [Tech Stack](#2-tech-stack)
3. [Project File Tree](#3-project-file-tree)
4. [How the System Runs](#4-how-the-system-runs)
5. [Agent Pipeline](#5-agent-pipeline)
6. [Database Schema](#6-database-schema)
7. [API Routes](#7-api-routes)
8. [Authentication Flow](#8-authentication-flow)
9. [Docker Services](#9-docker-services)
10. [Environment Variables](#10-environment-variables)
11. [All Bugs Fixed During Setup](#11-all-bugs-fixed-during-setup)
12. [How to Run Locally](#12-how-to-run-locally)
13. [Demo Credentials](#13-demo-credentials)

---

## 1. What ARIA Does

ARIA automates the entire recruitment pipeline with 4 autonomous AI agents that hand off work to each other:

```
Recruiter creates job role
        │
        ▼
┌─────────────────────────────────────────────────────┐
│  SCOUT AGENT                                        │
│  • Indexes 12,000+ candidate profiles               │
│  • Generates 384-dim vector embeddings              │
│  • Finds top 200 semantically similar candidates    │
│  • Pushes to Redis evaluation queue                 │
└─────────────────────┬───────────────────────────────┘
                      │
                      ▼
┌─────────────────────────────────────────────────────┐
│  EVALUATOR AGENT                                    │
│  • Pulls from Redis queue                           │
│  • Calls OpenRouter LLM (gpt-4o-mini)               │
│  • Scores on 5 dimensions (tech/exp/culture/etc)    │
│  • Shortlists candidates with score ≥ 75%           │
└─────────────────────┬───────────────────────────────┘
                      │ (recruiter approves)
                      ▼
┌─────────────────────────────────────────────────────┐
│  ENGAGER AGENT                                      │
│  • Drafts personalized outreach via LLM             │
│  • Runs A/B tests on message variants               │
│  • Sends via SendGrid, tracks opens + replies       │
└─────────────────────────────────────────────────────┘

Every 24 hours:
┌─────────────────────────────────────────────────────┐
│  PREDICTOR AGENT                                    │
│  • Analyzes 6 months of hiring patterns             │
│  • Forecasts future hiring needs with confidence %  │
│  • Alerts via Slack + dashboard                     │
└─────────────────────────────────────────────────────┘
```


---

## 2. Tech Stack

| Layer | Technology | Purpose |
|---|---|---|
| Backend language | Python 3.11 + FastAPI | Async-first, Pydantic v2 validation |
| ORM | SQLAlchemy 2.0 async | `select()` style, no sync calls |
| Database | PostgreSQL 16 + pgvector | Vector similarity search via ivfflat index |
| DB driver | asyncpg | Pure async Postgres driver |
| Migrations | Alembic | 001 (Phase 1 tables) + 002 (Phase 2 tables) |
| Queue | Redis 7 | Agent task queues, pub/sub, cooldown keys, weight cache |
| Scheduling | APScheduler | Scout every 6h, Predictor every 24h, Digest Monday 8am |
| LLM | OpenRouter API | gpt-4o-mini (Evaluator), claude-3-haiku (Engager) |
| Embeddings | sentence-transformers | all-MiniLM-L6-v2 → 384-dim vectors (CPU only) |
| Auth | python-jose (JWT) + passlib + bcrypt 4.0.1 | Access 15min, refresh 7 days |
| Email | SendGrid | Outreach, password reset, weekly digest |
| Notifications | Slack SDK | Candidate reply alerts, top match alerts |
| Frontend | Next.js 14 (App Router) + TypeScript | Dark-mode enterprise SaaS |
| Styling | Tailwind CSS (tailwind.config.js) | Custom ARIA design tokens |
| Data fetching | TanStack Query | 30s auto-refresh, optimistic updates |
| State | Zustand | currentJobRole, user, agentStatuses, toasts |
| Charts | Recharts | Funnel, area, bar, histogram charts |
| Gateway | Nginx | Reverse proxy, WebSocket upgrade, port 80 |
| Containers | Docker Compose | 6 services: postgres, redis, backend, frontend, nginx, db-backup |


---

## 3. Project File Tree

```
aria/
│
├── .gitignore                        ← Excludes node_modules, __pycache__, .env, backups
├── .env                              ← Local env vars (gitignored)
├── docker-compose.yml                ← Orchestrates all 6 Docker services
├── README.md                         ← Setup guide, architecture, demo creds
├── CONTRIBUTING.md                   ← Branch naming, PR process, code style
├── SYSTEM_CONTEXT.md                 ← THIS FILE — full system documentation
│
├── nginx/
│   ├── Dockerfile                    ← FROM nginx:alpine + copy conf
│   └── nginx.conf                    ← /api/ → backend:8000, /ws/ → WS, / → frontend:3000
│
├── docs/
│   ├── architecture.mmd              ← Mermaid graph: frontend→nginx→backend→data
│   └── AGENTS.md                     ← Per-agent docs: what/when/I-O/fallback
│
├── e2e/
│   ├── playwright.config.ts          ← baseURL localhost:3000, headless
│   └── tests/aria.spec.ts            ← login→create job→see candidates→approve→outreach
│
├── backend/
│   ├── Dockerfile                    ← python:3.11-slim + weasyprint system libs
│   ├── requirements.txt              ← All Python deps (pinned versions)
│   ├── alembic.ini                   ← Points to async DB URL for migrations
│   │
│   ├── scripts/
│   │   └── backup_db.sh              ← pg_dump → gzip → prune >7 days old
│   │
│   ├── templates/
│   │   └── hiring_report.html        ← Jinja2 + weasyprint PDF template
│   │
│   ├── alembic/
│   │   ├── env.py                    ← Async Alembic env (run_async_migrations)
│   │   ├── script.py.mako            ← Migration file template
│   │   └── versions/
│   │       ├── 001_initial.py        ← Phase 1 tables + ivfflat vector indexes
│   │       └── 002_phase2.py         ← refresh_tokens, password_resets, ab_tests,
│   │                                    evaluator_feedback, candidate_journey,
│   │                                    team_members, notifications
│   │
│   ├── tests/
│   │   ├── conftest.py               ← SQLite in-memory fixtures, mock LLM
│   │   ├── test_agents.py            ← Scout cooldown, Evaluator fallback, A/B
│   │   └── test_api.py               ← Auth flow, job creation triggers agents
│   │
│   └── app/
│       ├── main.py                   ← FastAPI lifespan: init_db→seed→model→scheduler
│       ├── config.py                 ← pydantic-settings: all env vars with defaults
│       ├── database.py               ← AsyncEngine, AsyncSession, Base, get_db()
│       ├── auth.py                   ← JWT create/verify, bcrypt hash/verify
│       ├── seed.py                   ← Seeds DB if empty: 50 candidates, 2 jobs, demo user
│       │
│       ├── core/
│       │   └── logging.py            ← structlog: JSONRenderer (prod) / ConsoleRenderer (dev)
│       │
│       ├── middleware/
│       │   ├── sanitize.py           ← Strips <script> tags + SQL keywords from POST bodies
│       │   └── rate_limit.py         ← slowapi: 5/min login, 3/min forgot-pw
│       │
│       ├── models/                   ← SQLAlchemy ORM (all inherit Base)
│       │   ├── __init__.py           ← Imports ALL 14 models (critical for SQLAlchemy)
│       │   ├── user.py               ← id, email, hashed_password, role, is_active
│       │   ├── candidate.py          ← embedding Vector(384), skills JSONB, scores
│       │   ├── job_role.py           ← embedding Vector(384), required_skills JSONB
│       │   ├── evaluation.py         ← 5 dimension scores, dimension_breakdown JSONB
│       │   ├── outreach.py           ← OutreachCampaign + OutreachMessage
│       │   ├── agent_log.py          ← Every agent action logged with JSONB details
│       │   ├── prediction.py         ← role_type, confidence %, signals JSONB
│       │   ├── refresh_token.py      ← Server-side refresh token (HttpOnly cookie)
│       │   ├── password_reset.py     ← Time-limited (1h) reset tokens, single-use
│       │   ├── ab_test.py            ← A/B test per job_role: variant sends/opens/replies
│       │   ├── evaluator_feedback.py ← Rejection signals → weight recalibration
│       │   ├── candidate_journey.py  ← Full event timeline per (candidate, job_role)
│       │   ├── team_member.py        ← Org access: active|pending|removed
│       │   └── notification.py       ← Per-user inbox: type, title, message, is_read
│       │
│       ├── schemas/                  ← Pydantic v2 request/response models
│       │   ├── auth.py               ← UserRegister, UserLogin, TokenResponse
│       │   ├── candidate.py          ← CandidateCreate, CandidateResponse
│       │   ├── job_role.py           ← JobRoleCreate, JobRoleResponse
│       │   ├── evaluation.py         ← EvaluationResponse, EvaluationSummary
│       │   ├── outreach.py           ← CampaignCreate, MessageResponse
│       │   └── dashboard.py          ← MetricsResponse, ActivityItem
│       │
│       ├── agents/
│       │   ├── base_agent.py         ← BaseAgent: with_retry (MAX_RETRIES=3, backoff)
│       │   ├── scout.py              ← ScoutAgent: embed → pgvector cosine → Redis queue
│       │   ├── evaluator.py          ← EvaluatorAgent: LLM scoring + weight recalibration
│       │   ├── engager.py            ← EngagerAgent: A/B outreach drafting + SendGrid
│       │   ├── predictor.py          ← PredictorAgent: 6-month pattern → LLM forecast
│       │   └── orchestrator.py       ← AgentOrchestrator: on_job_created, on_approved
│       │
│       ├── services/
│       │   ├── embedding_service.py  ← Lazy-loads all-MiniLM-L6-v2, encode() → list[float]
│       │   ├── llm_service.py        ← httpx → OpenRouter API, parse_json_response()
│       │   ├── redis_service.py      ← Lazy async Redis: push/pop/publish/ping
│       │   ├── analytics_service.py  ← Dashboard metrics, funnel, score distribution
│       │   ├── email_service.py      ← SendGrid: outreach, password reset, digest
│       │   ├── slack_service.py      ← Slack SDK: reply alerts, top match alerts
│       │   ├── digest_service.py     ← Weekly digest email (Monday 8am)
│       │   ├── journey_service.py    ← Record/fetch candidate journey events
│       │   ├── fine_tune_collector.py← Append JSONL training examples per outcome
│       │   ├── csv_service.py        ← pandas + openpyxl: export shortlist/outreach
│       │   └── pdf_service.py        ← weasyprint + Jinja2: generate hiring report PDF
│       │
│       └── routers/                  ← All FastAPI routes (prefix /api/v1)
│           ├── auth.py               ← /register, /login, /refresh, /logout,
│           │                            /forgot-password, /reset-password, /google
│           ├── candidates.py         ← GET/POST /candidates, journey, opportunities
│           ├── jobs.py               ← GET/POST /jobs, shortlist, skills-taxonomy
│           ├── evaluations.py        ← approve (triggers Engager), reject (FeedbackLoop)
│           ├── outreach.py           ← campaigns, messages, send, A/B tests
│           ├── agents.py             ← status, manual triggers, logs, WebSocket
│           ├── dashboard.py          ← metrics, activity, shortlist
│           ├── predictions.py        ← list, dismiss, confirm
│           ├── notifications.py      ← inbox, mark-read, delete
│           ├── team.py               ← members, invite, role update
│           ├── search.py             ← unified ILIKE across candidates/jobs/messages
│           └── analytics.py          ← export PDF, export Excel shortlist/outreach
│
└── frontend/
    ├── Dockerfile                    ← node:20-alpine, npm install, npm run dev
    ├── package.json                  ← next 14, react 18, tanstack-query, zustand, recharts
    ├── next.config.mjs               ← standalone output (converted from .ts — required!)
    ├── tailwind.config.js            ← ARIA design tokens (converted from .ts — required!)
    ├── postcss.config.mjs            ← tailwindcss + autoprefixer (converted from .ts!)
    ├── tsconfig.json                 ← @/ alias → src/
    ├── jest.config.js                ← jsdom, babel-jest, @/ alias
    │
    └── src/
        ├── app/                      ← Next.js App Router pages
        │   ├── layout.tsx            ← Root: QueryClient, Sidebar, auth guard
        │   ├── page.tsx              ← Redirect → /dashboard
        │   ├── globals.css           ← @tailwind base/components/utilities + CSS vars
        │   ├── login/page.tsx        ← Email + password form, demo creds autofill
        │   ├── dashboard/page.tsx    ← ARIAStatusBanner + MetricCards + ShortlistTable
        │   ├── discovery/page.tsx    ← FilterPanel + CandidateCard grid
        │   ├── candidates/[id]/page.tsx ← Match gauge + dimensions + journey timeline
        │   ├── outreach/page.tsx     ← Campaign list + funnel + A/B stats
        │   ├── predictions/page.tsx  ← Alert cards + area chart + signals
        │   ├── agents/page.tsx       ← 4 AgentCards + live WebSocket log
        │   ├── analytics/page.tsx    ← 6 impact metrics + charts + export
        │   ├── settings/page.tsx     ← Profile, ARIA Config, Integrations, Security
        │   ├── billing/page.tsx      ← Static mock: plan, usage, billing history
        │   ├── team/page.tsx         ← Members table + invite modal
        │   ├── onboarding/page.tsx   ← 4-step wizard: company → first job → launch
        │   └── candidate/page.tsx    ← Mobile-optimized candidate-facing feed
        │
        ├── components/
        │   ├── layout/
        │   │   ├── Sidebar.tsx       ← Fixed 240px nav with purple active highlight
        │   │   └── TopBar.tsx        ← Job selector, Cmd+K search, notifications, avatar
        │   ├── dashboard/
        │   │   ├── ARIAStatusBanner.tsx ← Animated pulse: 4 agent status chips
        │   │   ├── MetricCards.tsx   ← Indexed / Top Matches / Outreach / Time-to-shortlist
        │   │   ├── ShortlistTable.tsx   ← Top 5: rank, ScoreRing, skills, actions
        │   │   └── ActivityFeed.tsx  ← Agent log timeline with colored dots
        │   ├── agents/
        │   │   ├── AgentCard.tsx     ← Color-coded: PulseDot, metric, logs, trigger
        │   │   └── AgentLogTable.tsx ← JetBrains Mono, alternating rows
        │   ├── candidates/
        │   │   ├── CandidateCard.tsx ← Score badge, skill tags, hover Quick View
        │   │   ├── MatchScoreGauge.tsx ← SVG circular arc, animated on mount
        │   │   ├── SkillBadge.tsx    ← Colored pill by skill category
        │   │   └── JourneyTimeline.tsx ← Vertical timeline: dot + event + timestamp
        │   ├── jobs/
        │   │   └── CreateJobModal.tsx ← 3-step: details → skills → launch
        │   └── ui/
        │       ├── Skeleton.tsx      ← Loading skeletons for all card types
        │       ├── ErrorBoundary.tsx ← React class: getDerivedStateFromError
        │       ├── Toast.tsx         ← Fixed bottom-right, slide-in, auto-dismiss
        │       ├── ConfirmModal.tsx  ← danger/warning/info variants
        │       ├── EmptyState.tsx    ← EmptyShortlist, EmptyCampaign, etc.
        │       ├── GlobalSearch.tsx  ← Cmd+K, debounced 300ms, dropdown results
        │       └── NotificationCenter.tsx ← Bell + badge, dropdown, mark-all-read
        │
        ├── hooks/
        │   ├── useDashboard.ts       ← useMetrics(), useActivity(), useShortlist()
        │   ├── useAgentStatus.ts     ← Polls /agents/status + WebSocket (auth-gated)
        │   └── useToast.ts           ← {success, error, info, warning} helpers
        │
        ├── store/
        │   ├── useAppStore.ts        ← Zustand: currentJobRole, user, agentStatuses
        │   └── useToastStore.ts      ← Zustand: toasts[], addToast, removeToast
        │
        └── lib/
            ├── api.ts                ← axios → localhost:8000/api/v1, auth interceptor
            ├── auth.ts               ← getToken/setToken/removeToken/isAuthenticated
            └── utils.ts              ← cn(), formatTimeAgo, formatScore, getScoreColor
```


---

## 4. How the System Runs

### Docker Compose Services

```
┌─────────────────────────────────────────────────────────────────┐
│                        DOCKER NETWORK                           │
│                                                                 │
│  ┌──────────┐    ┌──────────┐    ┌──────────────────────────┐  │
│  │ postgres │    │  redis   │    │        nginx             │  │
│  │ :5432    │    │  :6379   │    │        :80               │  │
│  │ pgvector │    │ 7-alpine │    │  /api/ → backend:8000    │  │
│  │ pg16     │    │          │    │  /ws/  → backend:8000    │  │
│  └────┬─────┘    └────┬─────┘    │  /     → frontend:3000   │  │
│       │               │          └────────────┬─────────────┘  │
│       └───────┬────────┘                       │                │
│               │                                │                │
│         ┌─────▼──────┐              ┌──────────▼──────┐         │
│         │  backend   │              │    frontend     │         │
│         │  :8000     │              │    :3000        │         │
│         │  FastAPI   │              │    Next.js 14   │         │
│         │  uvicorn   │              │    npm run dev  │         │
│         └────────────┘              └─────────────────┘         │
│                                                                 │
│  ┌──────────┐                                                   │
│  │db-backup │  (runs pg_dump daily, stores .sql.gz in /backups) │
│  └──────────┘                                                   │
└─────────────────────────────────────────────────────────────────┘
```

### Startup Sequence

```
1. postgres starts  → healthcheck: pg_isready
2. redis starts     → healthcheck: redis-cli ping
3. backend starts   → depends_on: postgres (healthy) + redis (healthy)
   │
   ├── lifespan: init_db()        → CREATE EXTENSION vector + all tables
   ├── lifespan: run_if_empty()   → seed 50 candidates + demo user if DB empty
   ├── lifespan: get_model()      → load all-MiniLM-L6-v2 (CPU, ~90MB)
   └── lifespan: scheduler.start()→ Scout(6h), Predictor(24h), Digest(Mon 8am)
4. frontend starts  → depends_on: backend
5. nginx starts     → depends_on: backend + frontend
6. db-backup starts → daily pg_dump loop
```

### Ports Exposed

| Port | Service | URL |
|------|---------|-----|
| 80 | nginx (gateway) | http://localhost |
| 3000 | frontend (Next.js) | http://localhost:3000 |
| 8000 | backend (FastAPI) | http://localhost:8000 |
| 8000/docs | Swagger UI | http://localhost:8000/docs |
| 5432 | PostgreSQL | localhost:5432 |
| 6379 | Redis | localhost:6379 |

---

## 5. Agent Pipeline

### Scoring Formula (Evaluator)

```
weighted_score = (technical  × 0.35)
               + (experience × 0.25)
               + (culture    × 0.20)
               + (assessment × 0.15)
               + (availability × 0.05)

final_score = (llm_score × 0.85) + (vector_similarity × 100 × 0.15)

Shortlist threshold: final_score ≥ 75
```

### Fallback (no OpenRouter key)

```
fallback_score = (skill_overlap × 100 × 0.40)
               + (exp_score         × 0.25)
               + (assessment_score  × 0.20)
               + (vector_similarity × 0.15)
```

### Redis Keys Used

| Key | Purpose | TTL |
|-----|---------|-----|
| `aria:evaluate:{job_role_id}` | Candidate ID queue for Evaluator | None |
| `aria:scout:last_run:{job_id}` | Scout cooldown lock | 2 hours |
| `aria:weights:{job_role_id}` | Recalibrated scoring weights | 24 hours |
| `aria:events` | Pub/sub channel for WebSocket broadcasts | None |

---

## 6. Database Schema

```
users               id (UUID PK), email (unique), hashed_password, full_name,
                    company, role (recruiter|admin|candidate), is_active

candidates          id (UUID PK), full_name, email, current_role, current_company,
                    years_experience, skills (JSONB), bio, assessment_score,
                    activity_score, embedding Vector(384), status, source

job_roles           id (UUID PK), recruiter_id (FK→users), title, department,
                    required_skills (JSONB), min/max_experience,
                    embedding Vector(384), status (active|paused|closed)

evaluations         id (UUID PK), candidate_id (FK), job_role_id (FK),
                    overall_score, technical/experience/culture/assessment/
                    availability_score, similarity_score,
                    dimension_breakdown (JSONB), llm_summary, status
                    UNIQUE(candidate_id, job_role_id)

outreach_campaigns  id, job_role_id (FK), name, status, sent/opened/replied counts
outreach_messages   id, campaign_id (FK), candidate_id (FK), evaluation_id (FK),
                    subject, body, status (draft→approved→sent→opened→replied),
                    sent_at, opened_at, replied_at

predictions         id, recruiter_id (FK), role_title, predicted_month,
                    confidence %, signals (JSONB), reasoning, status

agent_logs          id, agent_name, action, status, message, duration_ms,
                    details (JSONB)

refresh_tokens      id, user_id (FK), token (512 char unique), expires_at
password_resets     id, user_id (FK), token (512 char unique), expires_at, used bool
ab_tests            id, job_role_id (FK), variant_a/b_prompt, sends/opens/replies, winner
evaluator_feedback  id, evaluation_id (FK), feedback_type, reason, dimension_scores (JSONB)
candidate_journey   id, candidate_id (FK), job_role_id (FK), event_type, event_data (JSONB)
team_members        id, company_id, user_id (FK), invited_email, role, status
notifications       id, user_id (FK), type, title, message, link, is_read

INDEXES:
  candidates(embedding)  ivfflat lists=100 vector_cosine_ops
  job_roles(embedding)   ivfflat lists=10  vector_cosine_ops
  evaluations(job_role_id, overall_score DESC)
  outreach_messages(campaign_id, status)
```


---

## 7. API Routes

| Method | Route | Purpose |
|--------|-------|---------|
| POST | /api/v1/auth/register | Create account |
| POST | /api/v1/auth/login | Login + set HttpOnly refresh cookie |
| POST | /api/v1/auth/refresh | Rotate refresh token |
| POST | /api/v1/auth/logout | Clear session |
| POST | /api/v1/auth/forgot-password | Email reset link (rate: 3/min) |
| POST | /api/v1/auth/reset-password | Set new password |
| GET  | /api/v1/auth/google | Start Google OAuth |
| GET  | /api/v1/auth/me | Current user info |
| GET  | /api/v1/candidates | List with filters (skill, exp, location) |
| GET  | /api/v1/candidates/{id}/journey | Journey timeline events |
| GET  | /api/v1/jobs | All roles for recruiter |
| POST | /api/v1/jobs | Create + trigger Scout+Evaluator agents |
| GET  | /api/v1/jobs/{id}/shortlist | Ranked evaluations |
| POST | /api/v1/jobs/extract-skills | LLM skill extraction from JD |
| PATCH | /api/v1/evaluations/{id}/approve | Approve → trigger Engager |
| PATCH | /api/v1/evaluations/{id}/reject | Reject → trigger FeedbackLoop |
| POST | /api/v1/outreach/messages/{id}/send | Send outreach via SendGrid |
| GET  | /api/v1/outreach/ab-tests | A/B test stats |
| GET  | /api/v1/agents/status | All 4 agents + recent logs |
| POST | /api/v1/agents/scout/run | Manual Scout trigger |
| POST | /api/v1/agents/evaluator/run | Manual Evaluator trigger |
| POST | /api/v1/agents/predictor/run | Manual Predictor trigger |
| WS   | /api/v1/agents/ws/agent-events | Live agent status stream |
| GET  | /api/v1/dashboard/metrics | 4 metric cards data |
| GET  | /api/v1/predictions | Active forecasts |
| GET  | /api/v1/notifications | User notification inbox |
| GET  | /api/v1/search | Unified search (candidates/jobs/messages) |
| GET  | /api/v1/analytics/export/pdf | PDF hiring report (weasyprint) |
| GET  | /api/v1/analytics/export/shortlist | Excel shortlist (pandas) |
| GET  | /health | DB + Redis + embedding model health check |

---

## 8. Authentication Flow

```
POST /auth/login
  → bcrypt.verify(password, hashed_password)
  → create JWT access_token (15 min, in response body)
  → create RefreshToken record (7 days, in DB)
  → Set-Cookie: refresh_token=... HttpOnly Secure SameSite=Lax

Frontend:
  localStorage['aria_token'] = access_token
  axios interceptor → Authorization: Bearer {token} on every request
  401 response → clear token → redirect /login (skip if already on /login)

Token Refresh:
  POST /auth/refresh
  → read HttpOnly cookie
  → verify in DB + check expires_at
  → DELETE old RefreshToken (rotation!)
  → return new access_token + set new cookie

Logout:
  POST /auth/logout
  → DELETE RefreshToken from DB
  → Clear-Cookie

Password Reset:
  POST /auth/forgot-password → PasswordReset record (1h), email reset link
  POST /auth/reset-password  → hash new password, mark token used=true,
                               DELETE all user RefreshTokens (force re-login)
```

---

## 9. Docker Services

```yaml
postgres:
  image: pgvector/pgvector:pg16
  pull_policy: never          ← prevents TLS timeout re-pulling on every up
  ports: 5432:5432
  healthcheck: pg_isready

redis:
  image: redis:7-alpine
  pull_policy: never
  ports: 6379:6379
  healthcheck: redis-cli ping

backend:
  build: ./backend             ← python:3.11-slim + weasyprint system libs
  ports: 8000:8000
  volumes: ./backend:/app      ← hot reload via uvicorn --reload
  depends_on: postgres(healthy), redis(healthy)
  command: uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload

frontend:
  build: ./frontend            ← node:20-alpine
  ports: 3000:3000
  volumes: ./frontend:/app     ← hot reload via Next.js dev server
  depends_on: backend

nginx:
  build: ./nginx               ← nginx:alpine + nginx.conf
  ports: 80:80
  routes: /api/ → backend, /ws/ → backend (WS upgrade), / → frontend

db-backup:
  image: postgres:16
  runs: pg_dump daily → /backups/aria_backup_{timestamp}.sql.gz
        prunes files older than 7 days
```

---

## 10. Environment Variables

```bash
# Required
DATABASE_URL=postgresql+asyncpg://aria_user:aria_secret@postgres:5432/aria_db
REDIS_URL=redis://redis:6379
JWT_SECRET=<random 64 char string>

# Optional — agents fall back to deterministic math without this
OPENROUTER_API_KEY=sk-or-...

# Optional — email falls back to simulation
SENDGRID_API_KEY=SG....
FROM_EMAIL=noreply@aria.local

# Optional — Slack notifications
SLACK_BOT_TOKEN=xoxb-...
SLACK_CHANNEL_ID=#aria-notifications

# Optional — Google OAuth
GOOGLE_CLIENT_ID=...
GOOGLE_CLIENT_SECRET=...

# App settings
ENVIRONMENT=development
LOG_LEVEL=INFO
DEBUG=false
FRONTEND_URL=http://localhost:3000
JWT_EXPIRE_MINUTES=10080
REFRESH_TOKEN_EXPIRE_DAYS=30
```


---

## 11. All Bugs Fixed During Setup

Every issue encountered and exactly what was done to fix it:

### Bug 1 — `Dockerfile` was a directory, not a file

**Symptom:** Docker couldn't build — `backend/Dockerfile`, `frontend/Dockerfile`, `nginx/Dockerfile` were directories containing a `main.tsx` file (Figma export artifact).

**Fix:** Deleted the directories, created proper `Dockerfile` files with correct content.

---

### Bug 2 — `.env` file missing

**Symptom:** Backend started with empty config, no DB URL or JWT secret.

**Fix:** Created `.env` from scratch with all required variables and safe defaults.

---

### Bug 3 — `requirements.txt` incomplete

**Symptom:** Import errors on startup — `sendgrid`, `slack-sdk`, `slowapi`, `structlog`, `jinja2`, `weasyprint`, `pandas`, `openpyxl` all missing.

**Fix:** Added all missing packages to `requirements.txt`.

---

### Bug 4 — `torch==2.4.1` full CUDA build (797MB)

**Symptom:** pip install step took 10+ minutes downloading the full CUDA PyTorch build. We only need CPU inference for embeddings.

**Fix:** Switched to `torch==2.4.1+cpu` with `--extra-index-url https://download.pytorch.org/whl/cpu`. Reduced download from 797MB to 195MB.

---

### Bug 5 — `libgdk-pixbuf2.0-0` not found in Debian Bookworm

**Symptom:** Docker build failed:
```
E: Package 'libgdk-pixbuf2.0-0' has no installation candidate
```

**Fix:** Renamed to `libgdk-pixbuf-xlib-2.0-0` — the package was renamed in Debian Bookworm (python:3.11-slim base).

---

### Bug 6 — Docker Compose re-pulled images on every `up` (TLS timeout loop)

**Symptom:** Every `docker compose up` tried to re-verify image manifests on Docker Hub, hitting TLS handshake timeouts and failing.

**Fix:** Added `pull_policy: never` to `postgres` and `redis` services in `docker-compose.yml`.

---

### Bug 7 — `structlog.stdlib.add_logger_name` crashed on startup

**Symptom:** Backend crashed immediately:
```
AttributeError: 'PrintLogger' object has no attribute 'name'
```

**Root cause:** `add_logger_name` only works with stdlib loggers. `PrintLoggerFactory()` returns a `PrintLogger` which has no `.name` attribute.

**Fix:** Removed `structlog.stdlib.add_logger_name` from `logging.py` processor chain.

---

### Bug 8 — `bcrypt 5.x` incompatible with `passlib 1.7.4`

**Symptom:** Seeding failed on every startup:
```
ValueError: password cannot be longer than 72 bytes, truncate manually
```
Even for short passwords like `demo1234`. The bcrypt 5.x API changed and passlib 1.7.4 (last release 2020) doesn't support it.

**Fix:** Pinned `bcrypt==4.0.1` in `requirements.txt`. Also downgraded in the running container with `pip install bcrypt==4.0.1` for immediate effect.

---

### Bug 9 — Phase 2 models not registered in SQLAlchemy

**Symptom:** Seed script failed:
```
sqlalchemy.exc.InvalidRequestError: When initializing mapper Mapper[User(users)],
expression 'RefreshToken' failed to locate a name ('RefreshToken')
```

**Root cause:** `models/__init__.py` only imported 7 Phase 1 models. All 7 Phase 2 models (`RefreshToken`, `PasswordReset`, `ABTest`, `EvaluatorFeedback`, `CandidateJourney`, `TeamMember`, `Notification`) were never imported, so SQLAlchemy couldn't resolve relationships.

**Fix:** Added all 14 models to `models/__init__.py`.

---

### Bug 10 — `User` model missing `refresh_tokens` relationship

**Symptom:** Even after adding all models:
```
Mapper 'Mapper[User(users)]' has no property 'refresh_tokens'
```

**Root cause:** `RefreshToken` model had `back_populates="refresh_tokens"` pointing to `User`, but `User` model had no corresponding relationship defined.

**Fix:** Added `refresh_tokens = relationship("RefreshToken", back_populates="user", cascade="all, delete-orphan")` to `User` model.

---

### Bug 11 — `next.config.ts` not supported in Next.js 14

**Symptom:** Frontend crashed on every start:
```
Error: Configuring Next.js via 'next.config.ts' is not supported.
Please replace the file with 'next.config.js' or 'next.config.mjs'.
```

**Root cause:** TypeScript config files for Next.js were added in Next.js 15. The project uses 14.2.5.

**Fix:** Renamed `next.config.ts` → `next.config.mjs` with ES module syntax.

---

### Bug 12 — `postcss.config.ts` + `tailwind.config.ts` broke all CSS

**Symptom:** Frontend loaded but had zero styling — raw HTML, no layout, no colors, no Tailwind classes applied.

**Root cause:** PostCSS does not support `.ts` config files. It silently failed to load the config, so Tailwind never ran. `@tailwind base/components/utilities` directives were passed through as plain text with no output.

**Fix:**
- `postcss.config.ts` → `postcss.config.mjs`
- `tailwind.config.ts` → `tailwind.config.js` (with `module.exports`)

---

### Bug 13 — Login page blinking / infinite reload loop

**Symptom:** Login page refreshed every ~2 seconds in a constant loop.

**Root cause (chain):**
1. `useAgentStatus` hook ran on ALL routes including `/login`
2. It called `GET /agents/status` every 10 seconds without a token
3. Backend returned `401 Unauthorized`
4. `api.ts` interceptor caught 401 → `window.location.href = '/login'`
5. That caused a full page reload → back to step 1 → infinite loop

**Fix (3 places):**
1. `useAgentStatus.ts` — Added `enabled: authenticated` to TanStack Query + `if (!authenticated) return` guard before WebSocket setup
2. `api.ts` — Added `if (window.location.pathname !== '/login')` check before redirecting on 401
3. `layout.tsx` — Added `if (!isAuthenticated()) return null` guard so the shell doesn't render for unauthenticated users

---

### Bug 14 — Login credentials rejected despite being correct

**Symptom:** `demo@techcorp.io / demo1234` returned `"Invalid email or password"`.

**Root cause:** The DB was empty. Seeding had failed on every startup due to Bugs 8 + 9 + 10 above. No users existed.

**Fix:** After fixing bugs 8-10, manually ran the seed inside the container:
```python
docker exec aria-backend-1 python -c "
import asyncio
import app.models
from app.database import AsyncSessionLocal
from app.seed import run_if_empty
async def seed():
    async with AsyncSessionLocal() as db:
        await run_if_empty(db)
        await db.commit()
asyncio.run(seed())
"
```
Result: `ARIA seeding complete — 50 candidates, 2 job roles loaded`

---

## 12. How to Run Locally

```bash
# 1. Clone
git clone https://github.com/dkwarude-cell/HRAutomation.git
cd HRAutomation

# 2. Create .env
cp .env.example .env   # or create manually — minimum required:
# DATABASE_URL=postgresql+asyncpg://aria_user:aria_secret@postgres:5432/aria_db
# REDIS_URL=redis://redis:6379
# JWT_SECRET=any-random-64-char-string

# 3. Pull base images first (avoids TLS timeout issues)
docker pull pgvector/pgvector:pg16
docker pull redis:7-alpine
docker pull node:20-alpine

# 4. Build and start all services
docker compose up --build

# 5. Wait for this message in backend logs:
#    "ARIA seeding complete — 50 candidates, 2 job roles loaded"

# 6. Access the app
open http://localhost:3000        # Recruiter portal
open http://localhost:8000/docs   # Swagger API docs
```

### Manual agent trigger (after login):
```bash
# Get your token first
TOKEN=$(curl -s -X POST http://localhost:8000/api/v1/auth/login \
  -H "Content-Type: application/json" \
  -d '{"email":"demo@techcorp.io","password":"demo1234"}' | jq -r .access_token)

# Trigger Scout manually
curl -X POST http://localhost:8000/api/v1/agents/scout/run \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"job_role_id": "<id from GET /api/v1/jobs>"}'
```

---

## 13. Demo Credentials

| Role | Email | Password |
|------|-------|----------|
| Recruiter | `demo@techcorp.io` | `demo1234` |
| Candidate portal | http://localhost:3000/candidate | (no login needed) |
| API docs | http://localhost:8000/docs | (no auth for docs UI) |

---

*Last updated: June 26, 2026 — ARIA v1.0.0*
