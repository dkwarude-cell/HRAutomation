"""Outreach: real sending only, recorded outcomes, A/B counts from real events, opt-outs."""
import uuid
from unittest.mock import AsyncMock, MagicMock, patch

import pytest_asyncio
from sqlalchemy import select

from app.agents.engager import EngagerAgent
from app.models.ab_test import ABTest
from app.models.outreach import OutreachCampaign, OutreachMessage


@pytest_asyncio.fixture
async def message(db_session, job_role, candidate, evaluation):
    ab = await EngagerAgent()._get_or_create_ab_test(job_role.id, db_session)
    campaign = OutreachCampaign(job_role_id=job_role.id, name="Campaign")
    db_session.add(campaign)
    await db_session.flush()
    m = OutreachMessage(campaign_id=campaign.id, candidate_id=candidate.id, evaluation_id=evaluation.id,
                        subject="Hello", body="Hi Alice,\n\nA role you may like.", ab_variant="A",
                        personalization_notes={"ab_variant": "A"}, status="draft")
    db_session.add(m)
    await db_session.flush()
    return m, ab, campaign


def test_no_simulated_opens():
    assert not hasattr(EngagerAgent, "_simulate_open")


async def test_send_without_email_provider_is_refused(auth_client, message):
    m, ab, _ = message
    with patch("app.services.email_service.email_service") as svc:
        svc.configured = False
        r = await auth_client.patch(f"/api/v1/outreach/messages/{m.id}/send")
    assert r.status_code == 409
    assert "Mark as sent" in r.json()["detail"]
    assert m.status == "draft" and m.sent_at is None
    assert ab.variant_a_sends == 0


async def test_send_with_provider_sends_and_counts(auth_client, message, candidate):
    m, ab, campaign = message
    with patch("app.services.email_service.email_service") as svc:
        svc.configured = True
        svc.send_outreach_message = AsyncMock(return_value={"success": True})
        r = await auth_client.patch(f"/api/v1/outreach/messages/{m.id}/send")
    assert r.status_code == 200
    assert r.json()["status"] == "sent"
    kwargs = svc.send_outreach_message.await_args.kwargs
    assert kwargs["candidate_email"] == candidate.email   # regression: was called with wrong arguments
    assert ab.variant_a_sends == 1 and campaign.sent_count == 1


async def test_failed_send_is_reported(auth_client, message):
    m, ab, _ = message
    with patch("app.services.email_service.email_service") as svc:
        svc.configured = True
        svc.send_outreach_message = AsyncMock(return_value={"success": False, "error": "bad sender"})
        r = await auth_client.patch(f"/api/v1/outreach/messages/{m.id}/send")
    assert r.status_code == 502
    assert m.sent_at is None and ab.variant_a_sends == 0


async def test_outcomes_feed_ab_test(auth_client, message):
    m, ab, campaign = message
    r = await auth_client.patch(f"/api/v1/outreach/messages/{m.id}/outcome", json={"outcome": "sent"})
    assert r.status_code == 200 and r.json()["status"] == "sent"
    r = await auth_client.patch(f"/api/v1/outreach/messages/{m.id}/outcome",
                                json={"outcome": "replied", "positive": True})
    assert r.json()["status"] == "replied"
    assert r.json()["personalization_notes"]["reply_positive"] is True
    # a second "replied" must not double count
    await auth_client.patch(f"/api/v1/outreach/messages/{m.id}/outcome", json={"outcome": "replied"})
    assert (ab.variant_a_sends, ab.variant_a_replies, campaign.replied_count) == (1, 1, 1)


async def test_opted_out_candidate_is_never_contacted(auth_client, message, db_session, evaluation):
    m, _, _ = message
    await auth_client.patch(f"/api/v1/outreach/messages/{m.id}/outcome", json={"outcome": "opted_out"})
    with patch("app.services.email_service.email_service") as svc:
        svc.configured = True
        svc.send_outreach_message = AsyncMock(return_value={"success": True})
        r = await auth_client.patch(f"/api/v1/outreach/messages/{m.id}/send")
    assert r.status_code == 409
    svc.send_outreach_message.assert_not_awaited()
    draft = await EngagerAgent().draft_message(str(evaluation.id), db_session)
    assert "opted out" in draft["error"]


async def test_edit_draft_then_locked_after_send(auth_client, message):
    m, _, _ = message
    r = await auth_client.patch(f"/api/v1/outreach/messages/{m.id}", json={"subject": "New subject"})
    assert r.status_code == 200 and r.json()["subject"] == "New subject"
    await auth_client.patch(f"/api/v1/outreach/messages/{m.id}/outcome", json={"outcome": "sent"})
    r = await auth_client.patch(f"/api/v1/outreach/messages/{m.id}", json={"body": "changed"})
    assert r.status_code == 409


async def test_winner_needs_real_replies(db_session, message):
    _, ab, _ = message
    ab.variant_a_sends = ab.variant_b_sends = 20
    ab.variant_a_replies, ab.variant_b_replies = 6, 2
    result = await EngagerAgent().determine_winner(str(ab.id), db_session)
    assert result["winner"] == "A"


async def test_tie_declares_no_winner(db_session, message):
    _, ab, _ = message
    ab.variant_a_sends = ab.variant_b_sends = 20
    result = await EngagerAgent().determine_winner(str(ab.id), db_session)
    assert result["status"] == "tied" and ab.winner is None


def test_outreach_email_is_escaped_and_personal():
    import asyncio
    from app.services.email_service import EmailService
    svc = EmailService()
    svc.send_email = AsyncMock(return_value={"success": True})
    asyncio.get_event_loop().run_until_complete(
        svc.send_outreach_message("a@example.com", "Hi", "Hello <script>x</script>\n\nBye", "Sam"))
    html = svc.send_email.await_args.args[2]
    assert "<script>" not in html and "&lt;script&gt;" in html
    assert "Redrob" not in html and "Personalized for You" not in html
