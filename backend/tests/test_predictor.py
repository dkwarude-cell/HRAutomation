"""Predictor: forecasts only from real history, never placeholders."""
from datetime import datetime, timedelta, timezone

from sqlalchemy import func, select

from app.agents.predictor import PredictorAgent, compute_signals, formula_predictions
from app.models.job_role import JobRole
from app.models.prediction import Prediction

PLACEHOLDERS = {"Senior DevOps Engineer", "Senior Product Designer"}


def _job(user, title, days_ago, skills=("Python",), dept="Engineering"):
    return JobRole(recruiter_id=user.id, title=title, department=dept, required_skills=list(skills),
                   created_at=datetime.now(timezone.utc) - timedelta(days=days_ago))


async def test_no_history_no_predictions(db_session, user):
    result = await PredictorAgent().run(str(user.id), db_session)
    assert result["status"] == "insufficient_history"
    assert result["predictions_created"] == 0
    assert await db_session.scalar(select(func.count(Prediction.id)).where(Prediction.recruiter_id == user.id)) == 0


async def test_forecast_from_repeat_roles(db_session, user):
    for title, days in [("Backend Engineer", 300), ("Senior Backend Engineer", 200), ("Backend Engineer", 100),
                        ("Product Designer", 150)]:
        db_session.add(_job(user, title, days, skills=("Python", "AWS")))
    await db_session.flush()
    result = await PredictorAgent().run(str(user.id), db_session)
    preds = (await db_session.execute(select(Prediction).where(Prediction.recruiter_id == user.id))).scalars().all()
    assert result["source"] == "formula"
    assert [p.role_title for p in preds] == ["Backend Engineer"]          # only the repeating family
    p = preds[0]
    assert p.confidence <= 60                                             # thin history is capped
    assert any("3 times" in s for s in p.signals)
    assert not PLACEHOLDERS & {x.role_title for x in preds}


async def test_no_repeats_means_no_guess(db_session, user):
    for title, days in [("Backend Engineer", 90), ("Designer", 60), ("Data Analyst", 30)]:
        db_session.add(_job(user, title, days))
    await db_session.flush()
    result = await PredictorAgent().run(str(user.id), db_session)
    assert result["predictions_created"] == 0 and result["status"] == "ok"


def test_predicted_month_is_in_the_future():
    class J:  # minimal stand-in for JobRole
        def __init__(self, title, days):
            self.title, self.department, self.required_skills = title, "Data", ["SQL"]
            self.created_at = datetime.now(timezone.utc) - timedelta(days=days)
    signals = compute_signals([J("Data Engineer", 400), J("Data Engineer", 330), J("Data Engineer", 300)])
    preds = formula_predictions(signals)
    month = datetime.strptime(preds[0]["predicted_month"], "%B %Y").date()
    assert month >= datetime.now(timezone.utc).date().replace(day=1)


async def test_cannot_run_for_another_account(auth_client):
    r = await auth_client.post("/api/v1/agents/predictor/run",
                               json={"recruiter_id": "00000000-0000-0000-0000-000000000001"})
    assert r.status_code == 403
