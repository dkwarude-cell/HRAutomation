# ARIA Agents

ARIA runs four autonomous agents that collectively own the recruiting pipeline.
Each agent inherits from `BaseAgent`, which provides retry/backoff, structured
logging, and a fallback hook.

---

## Scout Agent
**File**: `backend/app/agents/scout.py`

### What it does
- Embeds new candidates and the job role into pgvector
- Runs a cosine-similarity search to identify top matches (sim > 0.3)
- De-duplicates against already-evaluated candidates
- Pushes match IDs onto Redis queue `aria:evaluate:{job_role_id}`

### When it runs
- Triggered by `JobRole.create` via the orchestrator
- Scheduled every 6 hours via APScheduler
- Manual trigger: `POST /api/v1/agents/scout/run`
- **Cooldown**: skips if it ran on the same job_role within 2 hours
  (Redis key `aria:scout:last_run:{id}`)

### Inputs / Outputs
| Input | Output |
|-------|--------|
| `job_role_id` | `{embedded_candidates, matched_candidates, queue_key}` |

### Fallback
- If embedding service fails → falls back to a non-vector LIMIT 200 scan
- All failures recorded in `agent_logs` for triage

### Tuning knobs
- Similarity threshold (currently 0.3)
- Max candidates indexed per pass (currently 500)
- Cooldown TTL (currently 7200s)

---

## Evaluator Agent
**File**: `backend/app/agents/evaluator.py`

### What it does
- Pops up to 100 candidate IDs from Redis queue per run
- Calls LLM (default `openai/gpt-4o-mini`) to score 5 dimensions:
  technical, experience, culture, assessment, availability
- Combines with cosine similarity (`overall = llm_weighted * 0.85 + sim * 0.15`)
- Marks `evaluation.status = "shortlisted"` when `overall_score >= 75`

### Feedback loop (inner `FeedbackLoop` class)
- `process_rejection(evaluation_id, reason, db)` records an `EvaluatorFeedback`
  row tagged with the offending dimension
- After 10 rejections on a job role, `recalibrate_weights` reduces the weight
  on over-emphasized dimensions and caches new weights in
  `aria:evaluator:weights:{job_role_id}` for 7 days

### When it runs
- Triggered after Scout completes
- Manual: `POST /api/v1/agents/evaluator/run`

### Inputs / Outputs
| Input | Output |
|-------|--------|
| `job_role_id` | `{evaluated, shortlisted, errors}` |

### Fallback
Deterministic scoring (`fallback()` method):
- `technical = candidate.assessment_score * 0.8 + skill_overlap_pct * 0.2`
- `experience = 50 + min(1, yrs/max_required) * 50`
- `culture = 70` (default)
- `assessment = candidate.assessment_score`
- `availability = candidate.activity_score`

### Tuning knobs
- Per-dimension weights (default: `{technical: 0.35, experience: 0.25, culture: 0.20, assessment: 0.15, availability: 0.05}`)
- Shortlist threshold (currently 75)
- Batch size (currently 10 with 0.5s inter-batch sleep)

---

## Engager Agent
**File**: `backend/app/agents/engager.py`

### What it does
- Drafts a personalized outreach email per shortlisted candidate
- Runs an A/B test: variant **A** (warm, casual) vs variant **B** (direct,
  professional). Variant is round-robin assigned based on total sends
- Schedules send for 9 hours in the future (or immediately on approval)
- Stores ab variant on the message; on send increments AB counters
- Calls `determine_winner` once each variant has ≥ 20 sends (winner = higher
  reply rate)
- Real send via SendGrid when `SENDGRID_API_KEY` is set; otherwise simulated

### When it runs
- Triggered after Evaluator marks a candidate shortlisted
- Manual: `POST /api/v1/agents/engager/draft` (via outreach router)

### Inputs / Outputs
| Input | Output |
|-------|--------|
| `evaluation_id` | `{message_id, subject, status, ab_variant}` |

### Fallback
Hardcoded warm-and-friendly template (`_fallback_body`) using candidate name,
company, and top 3 skills.

### Tuning knobs
- A/B variant prompts (`VARIANT_A_PROMPT`, `VARIANT_B_PROMPT`)
- Send delay (currently 9 hours)
- Winner threshold (currently 20 sends per variant)

---

## Predictor Agent
**File**: `backend/app/agents/predictor.py`

### What it does
- Analyses recent JobRole history per recruiter
- Computes top skill frequency
- Calls LLM to generate 3 forward-looking hiring predictions (role + month +
  confidence + signals + reasoning)
- Persists deduped predictions to the `predictions` table

### When it runs
- Scheduled daily (24h interval)
- Manual: `POST /api/v1/agents/predictor/run`

### Inputs / Outputs
| Input | Output |
|-------|--------|
| `recruiter_id` | `{predictions_created, top_skills}` |

### Fallback
Three hand-crafted predictions (DevOps, Product Designer, Data Engineer) when
LLM is unavailable.

### Tuning knobs
- LLM temperature (currently 0.4)
- Lookback window (currently 10 recent jobs)
- Prediction count (currently 3)

---

## BaseAgent retry policy

All LLM calls are wrapped in `BaseAgent.with_retry`:

| Error | Behaviour |
|-------|-----------|
| `httpx.TimeoutException` | retry with `[1s, 3s, 10s]` backoff |
| HTTP 429 | sleep 60s, retry |
| HTTP 5xx | retry with backoff |
| Malformed JSON | retry with backoff |

After 3 failed attempts, the agent's `fallback()` method is invoked.
