# ARIA — Working context

_Living document. Updated as work happens so anyone (or any session) can pick up where things are.
Last updated: 29 November 2026. Companion files: [REMAINING.md](REMAINING.md) (what's left),
[README.md](README.md) (what ARIA is and how to run it)._

---

## Current status (one glance)

| Area | Status |
|---|---|
| Code | `main` = latest release (real-data overhaul, account isolation, UI redesign, free-tier deployment) |
| Tests | Backend 96/96 passing (real Postgres). Frontend type check clean |
| Local app | Runs with Docker at http://localhost:3000 (API :8000, DB :5433) |
| Frontend hosting | **Live on Vercel**: https://aria-recruitment.vercel.app (project `aria-recruitment`, account `deepakwarude`) |
| Backend hosting | **Live on Render**: https://aria-backend-fwdo.onrender.com (free, Ohio) + Render Key Value `aria-redis` + Neon Postgres (us-east-2, schema 006). End-to-end verified on 29 Nov 2026 |

---

## Deployment plan and progress

Chosen because it is free: Railway's free plan ($1/month of usage) is too small for ARIA; the owner chose Render.

| Piece | Host | Free-tier limits that matter | Status |
|---|---|---|---|
| Frontend (Next.js) | Vercel | — | Done |
| Backend (FastAPI + agents) | Render web service, `free`, Ohio (next to the database) | 512 MB RAM, 0.1 CPU, sleeps after 15 min idle (first request wakes it, ~1 min) | Done (`aria-backend`) |
| Redis (queues, cooldowns) | Render Key Value, `free`, Ohio | 25 MB, not persistent (fine: only queues/caches) | Done (`aria-redis`) |
| Database | Neon Postgres, free, AWS us-east-2 (pooled endpoint) | 1 GB, pgvector included, no expiry (Render's free Postgres expires after 30 days) | Done: migrated and verified |

**Changes made so the backend fits the free plan** (branch `deploy/render`):
- Embeddings moved from sentence-transformers/PyTorch to **fastembed** (same model `all-MiniLM-L6-v2`; vectors identical, cosine 1.0, so existing data stays valid). Memory ~277 MB total (was ~470 MB for the model alone); image 1.44 GB (was 2.6 GB). Model baked into the image at `/opt/models`.
- Container listens on `$PORT` (Render) or 8000.
- `DATABASE_URL` accepts provider strings as-is (`postgresql://…?sslmode=require&channel_binding=require` → `postgresql+asyncpg://…?ssl=require`).
- `EXTRA_CORS_ORIGINS` allows the Vercel URL.
- Pooled Postgres endpoints (`-pooler`, PgBouncer) are detected and asyncpg statement caching is disabled for them.

**Owner steps still open:**
1. ~~Neon: create project and copy the connection string~~ Done. **Reset the Neon password after deployment** (it was shared in chat), then update `DATABASE_URL` in Render.
2. **Revoke the Render API key** shared in chat (Render → Account settings → API keys).
3. Optional: add `OPENROUTER_API_KEY` (AI scoring/drafting) and `SENDGRID_API_KEY` + `FROM_EMAIL` (real email) in Render → aria-backend → Environment.

Done by Claude: services created, `NEXT_PUBLIC_API_URL` set on Vercel (production), frontend redeployed, live sign-up → role → CSV import → match → shortlist verified, test data deleted (database is empty).

**Gotcha:** setting a Vercel env var by piping from PowerShell adds an invisible BOM, which broke every API call (requests went to `vercel.app/%EF%BB%BFhttps://…`). Set env vars with bash `printf '%s' value | vercel env add …`. The frontend now also strips a BOM/whitespace from `NEXT_PUBLIC_API_URL` (`frontend/src/lib/api.ts`). `NEXT_PUBLIC_*` values are baked in at build time: redeploy after changing them.

Known free-tier behaviour: the backend sleeps when idle, so scheduled jobs (Scout every 6 h, Predictor daily, weekly digest) only run while it is awake. "Match now" and the forecast button work on demand.

---

## Decisions and conventions (keep following these)

- **Real data only.** No demo/placeholder numbers anywhere; empty states explain what is needed. Demo seeding only with `SEED_DEMO_DATA=true`.
- **People decide.** ARIA recommends and drafts; humans approve/reject and send. No auto-rejection, no silent sending.
- **Account isolation.** Every query goes through `backend/app/access.py`; other accounts' objects return 404.
- **Branding:** "ARIA by DW SYSTEMS". Never "Redrob".
- **Commits:** authored by the owner's git identity; **no Claude / Co-Authored-By lines**.
- **UI:** follows the Figma design in `C:\D\HRAUTOMATION\Design ARIA Dashboard Screen`; colours only via theme tokens (`globals.css`, `tailwind.config.js`), light and dark themes both supported; shared components in `frontend/src/components/ui/kit.tsx`.
- **Secrets:** never in the repo or chat. Local secrets live in the git-ignored `.env`.
- **Branching:** one branch per change → merge into `develop` → release `develop` into `main`.

---

## Where things live

| What | Location |
|---|---|
| Repository | https://github.com/dkwarude-cell/HRAutomation (local: `C:\D\HRAUTOMATION\HRAutomation`) |
| Local secrets | `.env` (git-ignored): `JWT_SECRET`, `EXTRA_CORS_ORIGINS`, optional API keys |
| Local-only compose override | `docker-compose.override.yml` (git-ignored): maps Postgres to port 5433 because the PC already runs Postgres on 5432 |
| Reports | `C:\D\HRAUTOMATION\reports\` — `ARIA_Health_Check_2026-11-29.pdf`, `ARIA_Test_Plan.pdf` |
| ARIA skill (Agensi product) | Source `C:\D\HRAUTOMATION\aria-skill\aria-recruiting-pipeline\` (v1.1.1, one self-contained script), package `C:\D\HRAUTOMATION\dist\aria-recruiting-pipeline-1.1.1.zip`, listing text `dist\AGENSI_LISTING.md` + `dist\DEMO_FRONTEND.md`, logo `dist\aria-logo-512.png`, demo video `dist\aria-demo.mp4` (kept out of the public repo) |
| Figma design export | `C:\D\HRAUTOMATION\Design ARIA Dashboard Screen\` |
| Vercel project | `aria-recruitment` (frontend folder is linked via `frontend/.vercel`, git-ignored) |
| Render blueprint | `render.yaml` (repo root) |

---

## Architecture in one paragraph

Next.js 14 frontend → FastAPI backend → PostgreSQL 16 + pgvector and Redis. Four agents: **Scout** (embeds candidates and roles, vector search, queues matches), **Evaluator** (5-dimension scoring with AI or a skill-based formula, learns weights from rejection reasons), **Engager** (drafts A/B-toned outreach signed by the recruiter; sends only via SendGrid or records manual sends), **Predictor** (forecasts from the account's own repeat roles). Alembic migrations run at startup (schema `006`). Optional integrations: OpenRouter (AI), SendGrid (email), Slack (digest).

---

## Log of major milestones

| Date | Milestone |
|---|---|
| 28 Nov 2026 | Health check found 8 issues; all fixed on separate branches; test suite rebuilt on real Postgres |
| 29 Nov 2026 | Real-data overhaul, account isolation, add-candidates, outreach tracking, honest forecasts, UI redesign with light/dark themes; released to `main` |
| 29 Nov 2026 | Frontend deployed to Vercel; backend slimmed (fastembed) and Render + Neon blueprint prepared |
| 29 Nov 2026 | Backend live on Render + Neon; Vercel site fixed (BOM in API URL) and verified end to end |
