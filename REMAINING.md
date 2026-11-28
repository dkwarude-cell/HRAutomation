# ARIA — What remains

_Last updated: 29 November 2026 · ARIA by DW SYSTEMS_

This file tracks the work left after the reliability pass and the UI redesign. Items are ordered by
priority within each section. Everything listed under "Done" is merged to `develop` and `main`
and covered by the backend test suite (93 tests, all passing).

---

## Done in this round (for context)

| Area | What changed |
|---|---|
| Real data only | Demo data off by default; fake forecast card, fake "87% accuracy / 43.5h saved" analytics, fake billing page, fake "opened" emails, placeholder predictions and the invented "manual process" funnel are all removed |
| Accounts | Sign-up form; every candidate, evaluation, message and log is private to its account (10 isolation tests); unauthenticated live feed fixed |
| Candidates | Upload CVs (PDF/DOCX/TXT), import CSV, add, edit, delete; full CV text read by the Evaluator; "Match now" |
| Scoring | Concurrent evaluator fixed; skill-based formula when no AI key; learns from rejection reasons (reason picker in the UI) |
| Outreach | Real sending only (SendGrid call was broken); record sent / replied / interested / bounced / opted out; A/B tones alternate and are picked from real replies; drafts signed by the recruiter |
| Forecasts | Built only from the account's own history, with cited evidence and capped confidence |
| Platform | Required JWT secret, automatic migrations (schema 006), reliable backups, CORS for port 80 |
| UI | Full redesign to the Figma design with light and dark themes; dashboard, discovery, profile, outreach, predictions, analytics, agents, settings, team and login rebuilt |
| Branding | "Redrob" removed everywhere; "ARIA by DW SYSTEMS" |

---

## 1. Deployment (next step)

Vercel can host only the **frontend**. The backend needs a container host plus Postgres (pgvector) and Redis.

| Piece | Plan |
|---|---|
| Frontend (Next.js) | Vercel |
| Backend (FastAPI, agents, embedding model) | Railway, from `backend/Dockerfile` |
| Database + Redis | Railway Postgres (with pgvector) and Redis add-ons |

**Owner action needed:** create accounts and log in on this PC, then reply "logged in":

```
npm i -g vercel @railway/cli
vercel login
railway login
```

**Technical work during deployment:**
- [ ] Production frontend: `next build` + `next start` (the compose file runs the dev server)
- [ ] Production backend: no `--reload`; set `ENVIRONMENT=production`, a new `JWT_SECRET`, `FRONTEND_URL`, `EXTRA_CORS_ORIGINS=<vercel url>`
- [ ] Set `NEXT_PUBLIC_API_URL` on Vercel to the Railway backend URL
- [ ] Confirm the 2.6 GB backend image fits the Railway plan, or pre-download the embedding model at build time
- [ ] Optional keys: `OPENROUTER_API_KEY` (AI scoring), `SENDGRID_API_KEY` + `FROM_EMAIL` (sending)
- [ ] Point the backup job at the managed database, or rely on Railway backups

## 2. Security

- [ ] **Candidate portal is unauthenticated**: `/api/v1/candidate/opportunities?candidate_id=` lists a candidate's evaluations and `/candidate/express-interest` changes a status for anyone who knows an ID. Replace with signed, expiring links.
- [ ] Access tokens are stored in `localStorage` (readable by any injected script). Move to httpOnly cookies.
- [ ] Rate limiting covers login only; add limits to upload, import and match endpoints.
- [ ] Review upload limits for production (50 files × 5 MB per request today).

## 3. Product gaps

- [ ] **Teams**: invitations are recorded and emailed, but don't grant access. Shared team workspaces (shared pool, roles and permissions) are not built; the Team page says so.
- [ ] **Email tracking**: opens and replies are recorded by hand. Add the SendGrid event webhook (opens, bounces) and, optionally, inbox reply detection.
- [ ] **Message approval queue**: approving a message pushes to `aria:outreach:send`, which nothing consumes. Remove it or build scheduled sending.
- [ ] **AI path not yet tested with a real key**: run test-plan section 5 (`reports/ARIA_Test_Plan.pdf`): quality, consistency, fairness, cost per 100 candidates.
- [ ] Structured work history from CVs (the profile shows the CV text and detected dates, not a parsed timeline).
- [ ] Job editing in the UI (the API supports `PATCH /jobs/{id}`; only the title selector exists in the UI).

## 4. UI polish

- [ ] Restyle the **New Role** window (`components/jobs/CreateJobModal.tsx`) with the new UI kit. It works in both themes but still uses the older style.
- [ ] Restyle the public candidate page (`/candidate`) once it is secured.
- [ ] Delete unused older components: `components/dashboard/*`, `components/agents/*`, `components/candidates/CandidateCard.tsx`, `MatchScoreGauge.tsx`, `SkillBadge.tsx`, `JourneyTimeline.tsx` (check imports first).
- [ ] Mobile layout: pages are responsive down to tablet; the sidebar needs a collapsible drawer for phones.
- [ ] Accessibility pass (focus order in modals, colour contrast checks in both themes).

## 5. Tests and CI

- [ ] **GitHub Actions**: run the backend suite (Postgres + pgvector + Redis services) and the frontend type check on every pull request; then require it in `main`'s branch protection. (Planned branch: `ci/github-actions`.)
- [ ] Frontend Jest tests (`src/__tests__`) are outdated and their dependencies are missing; rewrite against the new components.
- [ ] End-to-end Playwright tests (`e2e/`) still log in with the removed demo account; rewrite to sign up a fresh user.
- [ ] Remove the obsolete `version:` key from `docker-compose.yml` (Compose warns on every command).

## 6. ARIA skill (Agensi)

The skill lives outside this repository: `C:\D\HRAUTOMATION\aria-skill\` (source) and `C:\D\HRAUTOMATION\dist\aria.zip` (package, licence now "DW SYSTEMS").

- [ ] Try it inside Claude Code: copy `aria\` to `%USERPROFILE%\.claude\skills\aria\` and screen a few real CVs
- [ ] Check Agensi's upload format and seller terms; ask for HR-category sales numbers
- [ ] Record a 30-60 s demo; publish using the listing text in `aria-skill\aria\README.md`
- [ ] Public description page (planned branch `feature/aria-skill-docs`), without the paid source

## 7. Repository housekeeping

- [ ] Protect `main` on GitHub: block force pushes and deletion, require a pull request (0 approvals); add required checks once CI exists
- [ ] Delete merged or empty branches: `fix/real-data-and-review-actions`, `feature/reject-reason-picker` (delivered inside `feature/ui-redesign`), and the other merged `fix/*` / `feature/*` branches
- [ ] Update `SYSTEM_CONTEXT.md` and `docs/AGENTS.md` for the changes above (ownership, outreach outcomes, predictor method, new endpoints)

---

## Useful references

| What | Where |
|---|---|
| Health check (updated) | `C:\D\HRAUTOMATION\reports\ARIA_Health_Check_2026-11-29.pdf` |
| Manual test plan | `C:\D\HRAUTOMATION\reports\ARIA_Test_Plan.pdf` (some cases now pass that were known issues: K1, K2, K3, K4, K5, K6) |
| Run locally | `docker compose up -d` → http://localhost:3000 |
| Backend tests | `docker compose run --rm backend sh -c "pip install -q -r requirements-dev.txt && pytest"` |
