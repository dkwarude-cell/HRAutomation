"""Predictor agent: forecasts upcoming hiring needs from a recruiter's own job history.

Predictions are only ever derived from real signals (repeat roles, gaps between
openings, skills in demand, department trends). Without an LLM they are computed
by formula; with an LLM, the model receives only those signals and must cite them.
With too little history, no prediction is made.
"""
import re
import statistics
import time
from collections import Counter, defaultdict
from datetime import date, datetime, timedelta, timezone
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.agents.base_agent import BaseAgent
from app.models.agent_log import AgentLog
from app.models.job_role import JobRole
from app.models.prediction import Prediction
from app.services.llm_service import llm_service

MIN_JOBS = 3            # below this, there is no pattern to forecast from
LOW_DATA_JOBS = 10      # below this, confidence is capped
LOW_DATA_CAP = 60
MAX_PREDICTIONS = 3
_SENIORITY = re.compile(r"\b(senior|sr\.?|junior|jr\.?|lead|principal|staff|head of|intern|associate|ii|iii|iv)\b", re.I)


def role_family(title: str) -> str:
    return re.sub(r"\s+", " ", _SENIORITY.sub("", title or "")).strip(" -,").title() or (title or "").strip()


def _month_label(d: date) -> str:
    return d.strftime("%B %Y")


def compute_signals(jobs: list, today: date | None = None) -> dict:
    """Hiring signals from job roles (oldest first): repeats, gaps, skills, departments."""
    today = today or datetime.now(timezone.utc).date()
    roles = [{"title": j.title, "family": role_family(j.title), "dept": j.department or "Unspecified",
              "skills": [str(s) for s in (j.required_skills or [])],
              "opened": (j.created_at or datetime.now(timezone.utc)).date()} for j in jobs]
    roles.sort(key=lambda r: r["opened"])
    year_ago = today - timedelta(days=365)

    by_family = defaultdict(list)
    for r in roles:
        by_family[r["family"]].append(r)
    repeats = []
    for fam, rs in by_family.items():
        dates = [r["opened"] for r in rs]
        recent = [d for d in dates if d >= year_ago]
        if len(recent) >= 2:
            gaps = [(b - a).days for a, b in zip(dates, dates[1:])]
            repeats.append({"family": fam, "dept": rs[-1]["dept"], "openings_12m": len(recent),
                            "last_opened": dates[-1], "median_gap_days": int(statistics.median(gaps)) if gaps else None,
                            "skills": Counter(s for r in rs for s in r["skills"]).most_common(3)})
    repeats.sort(key=lambda x: (-x["openings_12m"], x["family"]))

    recent_roles = roles[-10:]
    skill_counts = Counter(s for r in recent_roles for s in r["skills"])
    m3 = today - timedelta(days=91)
    m6 = today - timedelta(days=182)
    dept = defaultdict(lambda: [0, 0])
    for r in roles:
        if r["opened"] >= m3:
            dept[r["dept"]][0] += 1
        elif r["opened"] >= m6:
            dept[r["dept"]][1] += 1
    return {
        "total_roles": len(roles),
        "repeat_roles": repeats,
        "top_skills": skill_counts.most_common(5),
        "recent_role_count": len(recent_roles),
        "department_trend": {k: ("rising" if v[0] > v[1] else "falling" if v[0] < v[1] else "flat")
                             for k, v in dept.items()},
        "today": today,
    }


def _confidence(repeat: dict, signals: dict) -> int:
    score = 40 + 15 + min(25, 10 * (repeat["openings_12m"] - 2))
    if signals["department_trend"].get(repeat["dept"]) == "rising":
        score += 10
    elif signals["department_trend"].get(repeat["dept"]) in ("flat", "falling"):
        score -= 10
    if signals["total_roles"] < LOW_DATA_JOBS:
        score = min(score - 15, LOW_DATA_CAP)
    return int(max(10, min(95, round(score / 5) * 5)))


def formula_predictions(signals: dict) -> list[dict]:
    """Predictions computed only from the signals; every claim cites a number."""
    out = []
    for rep in signals["repeat_roles"][:MAX_PREDICTIONS]:
        gap = rep["median_gap_days"] or 60
        expected = rep["last_opened"] + timedelta(days=gap)
        if expected < signals["today"]:
            expected = signals["today"] + timedelta(days=30)
        sig = [f"Opened {rep['openings_12m']} times in the last 12 months",
               f"Typical gap between openings: {gap} days" if rep["median_gap_days"] else "Gap between openings: not enough data",
               f"Last opened {rep['last_opened'].strftime('%d %b %Y')}"]
        if rep["skills"]:
            sig.append("Usual skills: " + ", ".join(s for s, _ in rep["skills"]))
        trend = signals["department_trend"].get(rep["dept"])
        if trend:
            sig.append(f"{rep['dept']} hiring is {trend} (last 3 months vs the 3 before)")
        out.append({
            "role_title": rep["family"], "department": rep["dept"],
            "predicted_month": _month_label(expected),
            "confidence": _confidence(rep, signals), "signals": sig,
            "reasoning": (f"{rep['family']} has been opened {rep['openings_12m']} times in a year, which points to "
                          f"attrition or growth; based on the usual gap, the next opening is likely around "
                          f"{_month_label(expected)}. Formula-based forecast from your job history."),
        })
    return out


class PredictorAgent(BaseAgent):
    name = "Predictor"

    async def _call_llm(self, system_prompt: str, user_prompt: str) -> dict:
        raw = await llm_service.chat_completion(
            model="openai/gpt-4o-mini",
            messages=[{"role": "system", "content": system_prompt}, {"role": "user", "content": user_prompt}],
            response_format="json_object",
            temperature=0.3,
        )
        result = llm_service.parse_json_response(raw)
        if not result:
            raise ValueError("Empty LLM response")
        return result

    async def fallback(self, *args, **kwargs) -> dict:
        return {"predictions": []}

    async def run(self, recruiter_id: str, db: AsyncSession) -> dict:
        start_time = time.time()
        result = await db.execute(
            select(JobRole).where(JobRole.recruiter_id == UUID(recruiter_id)).order_by(JobRole.created_at)
        )
        jobs = result.scalars().all()

        if len(jobs) < MIN_JOBS:
            message = (f"Not enough hiring history to forecast: {len(jobs)} job(s); "
                       f"at least {MIN_JOBS} are needed.")
            db.add(AgentLog(agent_name=self.name, recruiter_id=UUID(recruiter_id), action="forecast_hiring", status="skipped", message=message,
                            details={"jobs": len(jobs), "needed": MIN_JOBS},
                            duration_ms=int((time.time() - start_time) * 1000)))
            await db.flush()
            return {"predictions_created": 0, "status": "insufficient_history", "message": message,
                    "jobs": len(jobs), "needed": MIN_JOBS, "top_skills": []}

        signals = compute_signals(jobs)
        predictions, source = await self._generate_predictions(signals)

        created = 0
        for p in predictions:
            exists = await db.execute(select(Prediction.id).where(
                Prediction.recruiter_id == UUID(recruiter_id), Prediction.role_title == p["role_title"],
                Prediction.predicted_month == p["predicted_month"], Prediction.status == "active"))
            if exists.scalar_one_or_none() is None:
                db.add(Prediction(recruiter_id=UUID(recruiter_id), role_title=p["role_title"],
                                  department=p.get("department"), predicted_month=p["predicted_month"],
                                  confidence=p["confidence"], signals=p.get("signals", []),
                                  reasoning=p.get("reasoning")))
                created += 1

        top_skills = [s for s, _ in signals["top_skills"]]
        note = "" if predictions else " No repeating roles yet, so no forecast was made."
        db.add(AgentLog(agent_name=self.name, recruiter_id=UUID(recruiter_id), action="forecast_hiring", status="success",
                        message=f"Created {created} prediction(s) from {signals['total_roles']} past roles ({source}).{note}",
                        details={"created": created, "source": source, "top_skills": top_skills},
                        duration_ms=int((time.time() - start_time) * 1000)))
        await db.flush()
        return {"predictions_created": created, "status": "ok", "source": source, "top_skills": top_skills,
                "message": None if predictions else "No repeating roles in your history yet."}

    async def _generate_predictions(self, signals: dict) -> tuple[list[dict], str]:
        baseline = formula_predictions(signals)
        if not llm_service.configured or not signals["repeat_roles"]:
            return baseline, "formula"
        facts = {
            "total_roles": signals["total_roles"],
            "repeat_roles": [{"role": r["family"], "department": r["dept"], "openings_last_12_months": r["openings_12m"],
                              "median_gap_days": r["median_gap_days"], "last_opened": r["last_opened"].isoformat(),
                              "usual_skills": [s for s, _ in r["skills"]]} for r in signals["repeat_roles"]],
            "top_skills_recent": [{"skill": s, "roles": c} for s, c in signals["top_skills"]],
            "department_trend": signals["department_trend"],
            "today": signals["today"].isoformat(),
        }
        system_prompt = (
            "You are a workforce planning analyst. Predict upcoming hiring needs ONLY from the facts given. "
            "Never invent roles, skills, numbers or events that are not in the facts. Every signal you list must "
            "quote a number from the facts. Return JSON {\"predictions\": [{role_title, department, predicted_month "
            "(e.g. 'March 2027', in the future), confidence (0-100; at most 60 when total_roles < 10), "
            "signals (list of strings), reasoning (2 sentences)}]} with at most 3 items, or an empty list."
        )
        try:
            result = await self.with_retry(self._call_llm, system_prompt, f"Facts: {facts}",
                                           fallback=lambda: self._as_result(baseline))
            preds = (result or {}).get("predictions") or []
            allowed = {r["family"].lower() for r in signals["repeat_roles"]}
            clean = []
            for p in preds[:MAX_PREDICTIONS]:
                if not p.get("role_title") or not p.get("predicted_month"):
                    continue
                if role_family(p["role_title"]).lower() not in allowed:
                    continue   # the model named a role that isn't in the history
                conf = float(p.get("confidence", 50))
                if signals["total_roles"] < LOW_DATA_JOBS:
                    conf = min(conf, LOW_DATA_CAP)
                clean.append({**p, "confidence": max(0, min(100, conf))})
            return (clean, "ai") if clean else (baseline, "formula")
        except Exception as e:
            await self.log_error(f"prediction via LLM failed: {e!r}")
            return baseline, "formula"

    @staticmethod
    async def _as_result(preds):
        return {"predictions": preds}
