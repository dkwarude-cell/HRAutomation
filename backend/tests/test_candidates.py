"""Adding candidates: CV upload (PDF/DOCX/TXT), CSV import, edit, delete, and the CV parser."""
import io
import zipfile
from datetime import date
from unittest.mock import patch

import pytest
from sqlalchemy import func, select

from app.models.candidate import Candidate
from app.models.evaluation import Evaluation
from app.services.cv_parser import CVParseError, estimate_years, guess_name, parse_cv

CV_TEXT = """Priya Raman
priya.raman@example.org | +91 98450 12345 | linkedin.com/in/priyaraman
Senior Data Engineer
Experience
Senior Data Engineer, LedgerCo  Jan 2021 - Present
- Built Airflow pipelines in Python on AWS; Kafka streaming; PostgreSQL
Data Engineer, ShopNow  Jun 2018 - Dec 2020
Education
B.Tech, Example University 2014 - 2018
"""


def _docx(text: str) -> bytes:
    body = "".join(f"<w:p><w:r><w:t>{line}</w:t></w:r></w:p>" for line in text.splitlines())
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        z.writestr("[Content_Types].xml", '<?xml version="1.0"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"/>')
        z.writestr("word/document.xml", '<?xml version="1.0"?><w:document xmlns:w="http://schemas.openxmlformats.org/'
                   f'wordprocessingml/2006/main"><w:body>{body}</w:body></w:document>')
    return buf.getvalue()


def _pdf(lines: list[str]) -> bytes:
    """A minimal valid one-page PDF with real text, built by hand."""
    ops = "BT /F1 11 Tf 50 750 Td 14 TL " + " ".join(f"({l.replace('(', '').replace(')', '')}) Tj T*" for l in lines) + " ET"
    objs = ["<< /Type /Catalog /Pages 2 0 R >>", "<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
            "<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Contents 4 0 R /Resources << /Font << /F1 5 0 R >> >> >>",
            f"<< /Length {len(ops)} >>\nstream\n{ops}\nendstream", "<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>"]
    out, offsets = b"%PDF-1.4\n", []
    for i, o in enumerate(objs, 1):
        offsets.append(len(out))
        out += f"{i} 0 obj\n{o}\nendobj\n".encode()
    xref = len(out)
    out += f"xref\n0 {len(objs) + 1}\n0000000000 65535 f \n".encode()
    out += "".join(f"{o:010d} 00000 n \n" for o in offsets).encode()
    out += f"trailer\n<< /Size {len(objs) + 1} /Root 1 0 R >>\nstartxref\n{xref}\n%%EOF".encode()
    return out


@pytest.fixture(autouse=True)
def no_embedding_model():
    with patch("app.routers.candidates.embedding_service") as emb:
        emb.encode.return_value = [0.1] * 384
        yield


# ------------------------------------------------------------------ parser

def test_parser_extracts_profile():
    cv = parse_cv("priya.txt", CV_TEXT.encode())
    assert cv.full_name == "Priya Raman"
    assert cv.email == "priya.raman@example.org"
    assert cv.current_role == "Senior Data Engineer"
    assert {"Python", "Airflow", "AWS", "Kafka", "PostgreSQL"} <= set(cv.skills)
    assert "linkedin.com/in/priyaraman" in cv.linkedin_url


def test_years_exclude_education_and_merge_overlaps():
    years = estimate_years(CV_TEXT, today=date(2026, 11, 1))
    assert years == pytest.approx(8.4, abs=0.1)   # Jun 2018 -> Nov 2026, B.Tech years ignored


def test_job_title_is_never_taken_as_name():
    assert guess_name("Data Engineer\nsomeone@example.com\n") is None


def test_parser_rejects_bad_files():
    with pytest.raises(CVParseError):
        parse_cv("photo.png", b"\x89PNG....")
    with pytest.raises(CVParseError):
        parse_cv("broken.docx", b"not a zip")
    with pytest.raises(CVParseError):
        parse_cv("empty.txt", b"   ")


def test_pdf_and_docx_are_read():
    assert parse_cv("cv.pdf", _pdf(CV_TEXT.splitlines())).email == "priya.raman@example.org"
    assert parse_cv("cv.docx", _docx(CV_TEXT)).full_name == "Priya Raman"


# ------------------------------------------------------------------ API

async def test_upload_creates_candidates_with_cv_text(auth_client, db_session, user):
    files = [("files", ("priya.pdf", _pdf(CV_TEXT.splitlines()), "application/pdf")),
             ("files", ("arjun.docx", _docx(CV_TEXT.replace("Priya Raman", "Arjun Mehta")
                                             .replace("priya.raman", "arjun.mehta")), "application/octet-stream")),
             ("files", ("notes.png", b"\x89PNG", "image/png"))]
    r = await auth_client.post("/api/v1/candidates/upload", files=files)
    assert r.status_code == 200
    statuses = [x["status"] for x in r.json()]
    assert statuses == ["created", "created", "error"]
    stored = (await db_session.execute(select(Candidate).where(Candidate.owner_id == user.id))).scalars().all()
    assert {c.full_name for c in stored} == {"Priya Raman", "Arjun Mehta"}
    assert all(c.resume_text and "Airflow" in c.resume_text and c.source == "cv_upload" for c in stored)


async def test_upload_reports_duplicates(auth_client):
    f = [("files", ("a.txt", CV_TEXT.encode(), "text/plain"))]
    assert (await auth_client.post("/api/v1/candidates/upload", files=f)).json()[0]["status"] == "created"
    again = (await auth_client.post("/api/v1/candidates/upload", files=f)).json()[0]
    assert again["status"] == "duplicate"


async def test_csv_import(auth_client, db_session, user):
    csv_text = ("Name,Email,Role,Company,Years,Skills,Test Score\n"
                "Asha Verma,ASHA@example.org,Data Engineer,RetailCo,5,Python;Airflow;SQL,\n"
                "Ravi Kumar,ravi@example.org,Analyst,FinBank,three,SQL,\n"
                ",nobody@example.org,,,,,\n"
                "Asha Again,asha@example.org,,,,,\n"
                "Meera Iyer,,iOS Engineer,AppWorks,6,\"Swift, SwiftUI\",88\n")
    r = await auth_client.post("/api/v1/candidates/import",
                               files={"file": ("people.csv", csv_text.encode(), "text/csv")})
    body = r.json()
    assert r.status_code == 200 and body["created"] == 2
    assert [s["row"] for s in body["skipped"]] == [3, 4, 5]
    meera = await db_session.scalar(select(Candidate).where(Candidate.full_name == "Meera Iyer"))
    assert meera.skills == ["Swift", "SwiftUI"] and meera.assessment_score == 88 and meera.owner_id == user.id


async def test_csv_without_name_column_is_rejected(auth_client):
    r = await auth_client.post("/api/v1/candidates/import", files={"file": ("x.csv", b"email\na@b.com\n", "text/csv")})
    assert r.status_code == 422


async def test_edit_candidate(auth_client, candidate, db_session, user):
    db_session.add(Candidate(owner_id=user.id, full_name="Other", email="taken@example.com"))
    await db_session.flush()
    r = await auth_client.patch(f"/api/v1/candidates/{candidate.id}", json={"years_experience": 7, "skills": ["Go"]})
    assert r.status_code == 200 and r.json()["years_experience"] == 7 and r.json()["skills"] == ["Go"]
    r = await auth_client.patch(f"/api/v1/candidates/{candidate.id}", json={"email": "Taken@example.com"})
    assert r.status_code == 409


async def test_delete_candidate_erases_evaluations(auth_client, candidate, evaluation, db_session):
    r = await auth_client.delete(f"/api/v1/candidates/{candidate.id}")
    assert r.status_code == 204
    assert await db_session.scalar(select(func.count(Evaluation.id)).where(Evaluation.candidate_id == candidate.id)) == 0
    assert (await auth_client.get(f"/api/v1/candidates/{candidate.id}")).status_code == 404


# ------------------------------------------------------------------ match now

async def test_match_now_runs_pipeline_without_cooldown(auth_client, job_role):
    from unittest.mock import AsyncMock
    with patch("app.routers.jobs._run_pipeline", AsyncMock()) as pipeline:
        r = await auth_client.post(f"/api/v1/jobs/{job_role.id}/match")
    assert r.status_code == 202
    pipeline.assert_called_once_with(str(job_role.id), True)


async def test_scout_force_skips_cooldown(db_session, job_role):
    from unittest.mock import AsyncMock
    from app.agents.scout import ScoutAgent
    with patch("app.agents.scout.embedding_service") as embed, patch("app.agents.scout.redis_service") as redis:
        embed.encode.return_value = [0.1] * 384
        embed.encode_batch.side_effect = lambda texts: [[0.1] * 384 for _ in texts]
        redis.get = AsyncMock(return_value="2026-01-01T00:00:00+00:00")   # cooldown active
        redis.set = AsyncMock()
        redis.list_queue = AsyncMock(return_value=[])
        redis.push_to_queue = AsyncMock()
        skipped = await ScoutAgent().run(str(job_role.id), db_session)
        forced = await ScoutAgent().run(str(job_role.id), db_session, force=True)
    assert skipped["status"] == "skipped"
    assert "matched_candidates" in forced


async def test_skill_counts_are_per_pool(auth_client, db_session, user, candidate):
    from app.models.user import User as U
    other = U(email="skills-other@example.com", hashed_password="x", full_name="O")
    db_session.add(other)
    await db_session.flush()
    db_session.add(Candidate(owner_id=user.id, full_name="B", skills=["Python", "Go"]))
    db_session.add(Candidate(owner_id=other.id, full_name="C", skills=["Python", "Rust"]))
    await db_session.flush()
    counts = {x["skill"]: x["count"] for x in (await auth_client.get("/api/v1/candidates/skills")).json()}
    assert counts["Python"] == 2 and counts["Go"] == 1 and "Rust" not in counts


async def test_filter_by_skill_matches_whole_skill_case_insensitively(auth_client, db_session, user):
    db_session.add_all([Candidate(owner_id=user.id, full_name="Has Go", skills=["Go", "Redis"]),
                        Candidate(owner_id=user.id, full_name="Has Golang Only", skills=["Django"]),
                        Candidate(owner_id=user.id, full_name="Both", skills=["go", "Kafka"])])
    await db_session.flush()
    r = await auth_client.get("/api/v1/candidates", params={"skills": "Go"})
    assert r.status_code == 200
    assert {c["full_name"] for c in r.json()["items"]} == {"Has Go", "Both"}
    r = await auth_client.get("/api/v1/candidates", params={"skills": "go,kafka"})
    assert {c["full_name"] for c in r.json()["items"]} == {"Both"}
