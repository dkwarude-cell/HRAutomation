# Contributing to ARIA

Thanks for taking the time to contribute. The bar is "production-ready code,
small focused PRs, kind reviews."

## Branching

We use a trunk-based model with short-lived feature branches.

| Branch prefix | Example | Purpose |
|---------------|---------|---------|
| `feat/`   | `feat/ab-testing-engager` | New feature |
| `fix/`    | `fix/race-in-evaluator` | Bug fix |
| `chore/`  | `chore/bump-fastapi` | Tooling / deps |
| `docs/`   | `docs/agents-tuning-section` | Docs only |
| `refactor/` | `refactor/extract-llm-retry` | Refactor with no behavior change |

Branch off `main`, keep the diff under ~400 LOC where you can, and rebase
forward before opening the PR.

## Pull request process

1. Open the PR against `main` with a description that explains:
   - **What** changed
   - **Why** it changed
   - **Test plan** — concrete steps the reviewer can run
2. Make sure CI is green (backend pytest, frontend type-check + lint + jest).
3. Request a review from a code owner. Address comments by pushing additional
   commits (don't squash until merge).
4. Use **Squash & merge**. The squashed commit title should follow the
   Conventional Commits format below.
5. The merger deletes the branch.

## Commit message format (Conventional Commits)

```
<type>(<scope>): <short imperative summary>

<body — optional, wrap at 72 cols, explain WHY>

<footer — optional, e.g. "Closes #123">
```

Valid types: `feat`, `fix`, `chore`, `docs`, `refactor`, `perf`, `test`, `build`, `ci`.

Examples:

```
feat(engager): add A/B variant selection and winner determination
fix(scout): respect cooldown when triggered by orchestrator
docs(agents): document feedback loop weight recalibration
```

## Code style

### Python (backend)
- **Formatter**: [Black](https://github.com/psf/black) (default 88 col)
- **Linter**: ruff (built-in defaults)
- **Type-check**: prefer typed signatures; use `from __future__ import annotations` where it helps
- **Async**: every endpoint and DB op is `async`. Never block the event loop.
- **SQLAlchemy 2.0 only**: use `select(...)` + `db.execute(...)`. No legacy `query()`.

Run before committing:
```bash
cd backend
black .
ruff check .
pytest -q
```

### TypeScript (frontend)
- **Formatter**: Prettier (config in `frontend/.prettierrc`)
- **Linter**: ESLint with `next/core-web-vitals`
- **Style**: function components, hooks, named exports for components, explicit prop types via `interface`
- **Imports**: use `@/` alias instead of relative `../../`
- **TailwindCSS**: design tokens only (`bg-card`, `text-text-primary`, etc.), not raw hex

Run before committing:
```bash
cd frontend
npm run lint
npx tsc --noEmit
npm test
```

## Tests

- Every new endpoint needs a pytest. Add to `backend/tests/test_api.py`.
- Every new agent behaviour needs a pytest in `backend/tests/test_agents.py`.
- UI components with logic get a Jest test in `frontend/src/__tests__/`.
- User-visible flows get a Playwright spec in `e2e/tests/`.

## Reporting bugs / asking questions

Open a GitHub issue with steps to reproduce, expected vs actual behavior,
and logs from `/health` plus the backend container.

## Code of conduct

Be kind. Assume positive intent. Critique code, not people.
