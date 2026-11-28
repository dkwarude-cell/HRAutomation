import asyncio
import os
import time
from datetime import datetime, timezone, timedelta
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.agents.base_agent import BaseAgent
from app.models.candidate import Candidate
from app.models.evaluation import Evaluation
from app.models.job_role import JobRole
from app.models.outreach import OutreachMessage, OutreachCampaign
from app.models.ab_test import ABTest
from app.models.agent_log import AgentLog
from app.services.llm_service import llm_service
from app.services.redis_service import redis_service


VARIANT_A_PROMPT = (
    "You are a warm, casual recruiter writing a friendly outreach email. "
    "Use conversational tone, short paragraphs, and light enthusiasm. "
    "Return JSON: subject (string), body (string)."
)
VARIANT_B_PROMPT = (
    "You are a direct, professional recruiter writing a concise outreach email. "
    "Be specific, businesslike, and focus on mutual value. "
    "Return JSON: subject (string), body (string)."
)


class EngagerAgent(BaseAgent):
    name = "Engager"

    async def _get_or_create_ab_test(self, job_role_id: UUID, db: AsyncSession) -> ABTest:
        result = await db.execute(
            select(ABTest).where(ABTest.job_role_id == job_role_id, ABTest.winner.is_(None))
        )
        ab = result.scalar_one_or_none()
        if ab:
            return ab
        ab = ABTest(
            job_role_id=job_role_id,
            variant_a_prompt=VARIANT_A_PROMPT,
            variant_b_prompt=VARIANT_B_PROMPT,
        )
        db.add(ab)
        await db.flush()
        return ab

    def _select_variant(self, ab: ABTest) -> str:
        """Round-robin assignment based on total sends."""
        if ab.winner:
            return ab.winner
        total = (ab.variant_a_sends or 0) + (ab.variant_b_sends or 0)
        return "A" if total % 2 == 0 else "B"

    async def draft_message(self, evaluation_id: str, db: AsyncSession) -> dict:
        start_time = time.time()

        eval_result = await db.execute(
            select(Evaluation).where(Evaluation.id == UUID(evaluation_id))
        )
        evaluation = eval_result.scalar_one_or_none()
        if not evaluation:
            return {"error": "Evaluation not found"}

        candidate_result = await db.execute(
            select(Candidate).where(Candidate.id == evaluation.candidate_id)
        )
        candidate = candidate_result.scalar_one_or_none()

        job_result = await db.execute(
            select(JobRole).where(JobRole.id == evaluation.job_role_id)
        )
        job_role = job_result.scalar_one_or_none()

        if not candidate or not job_role:
            return {"error": "Candidate or JobRole not found"}

        ab = await self._get_or_create_ab_test(job_role.id, db)
        variant = self._select_variant(ab)
        system_prompt = ab.variant_a_prompt if variant == "A" else ab.variant_b_prompt

        send_time = datetime.now(timezone.utc) + timedelta(hours=9)

        subject, body = await self._generate_message(candidate, job_role, evaluation, system_prompt)

        campaign_result = await db.execute(
            select(OutreachCampaign).where(OutreachCampaign.job_role_id == job_role.id).limit(1)
        )
        campaign = campaign_result.scalar_one_or_none()

        if not campaign:
            campaign = OutreachCampaign(
                job_role_id=job_role.id,
                name=f"ARIA Campaign — {job_role.title}",
                description=f"Auto-generated outreach campaign for {job_role.title}",
                status="active",
            )
            db.add(campaign)
            await db.flush()

        message = OutreachMessage(
            campaign_id=campaign.id,
            candidate_id=candidate.id,
            evaluation_id=evaluation.id,
            subject=subject,
            body=body,
            personalization_notes={
                "candidate_name": candidate.full_name,
                "current_company": candidate.current_company,
                "match_score": evaluation.overall_score,
                "top_skills": (candidate.skills or [])[:3],
                "ab_variant": variant,
            },
            status="draft",
            scheduled_at=send_time,
        )
        # ab_variant column added in migration 002_phase2
        try:
            setattr(message, "ab_variant", variant)
        except Exception:
            pass
        db.add(message)
        await db.flush()

        duration_ms = int((time.time() - start_time) * 1000)
        log = AgentLog(
            agent_name=self.name,
            action="draft_outreach",
            status="success",
            candidate_id=candidate.id,
            job_role_id=job_role.id,
            message=f"Drafted outreach (variant {variant}) for {candidate.full_name} re: {job_role.title}",
            duration_ms=duration_ms,
        )
        db.add(log)
        await db.flush()

        return {"message_id": str(message.id), "subject": subject, "status": "draft", "ab_variant": variant}

    async def _call_llm(self, system_prompt: str, user_prompt: str) -> dict:
        raw = await llm_service.chat_completion(
            model="anthropic/claude-3-haiku",
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            response_format="json_object",
            temperature=0.7,
        )
        return llm_service.parse_json_response(raw) or {}

    async def fallback(self, candidate, job_role, *args, **kwargs) -> dict:
        return {
            "subject": f"Exciting {job_role.title} opportunity — we think you'd be a great fit",
            "body": self._fallback_body(candidate, job_role),
        }

    async def _generate_message(self, candidate: Candidate, job_role: JobRole, evaluation: Evaluation, system_prompt: str):
        user_prompt = f"""
Write a personalized outreach email for:

Candidate: {candidate.full_name}
Current Role: {candidate.current_role or 'Engineer'}
Current Company: {candidate.current_company or 'their company'}
Skills: {', '.join((candidate.skills or [])[:5])}
Years Experience: {candidate.years_experience}

Job Opening: {job_role.title}
Department: {job_role.department or 'Engineering'}
Required Skills: {', '.join((job_role.required_skills or [])[:5])}

Match Score: {evaluation.overall_score:.0f}/100
Strength: {evaluation.llm_recommendation or 'Strong technical background'}

Keep it concise (3-4 paragraphs), and highlight why they specifically are a great fit.
"""
        try:
            result = await self.with_retry(
                self._call_llm, system_prompt, user_prompt,
                fallback=lambda: self.fallback(candidate, job_role),
            )
            if not result or not isinstance(result, dict):
                result = await self.fallback(candidate, job_role)
            subject = result.get("subject") or f"Exciting {job_role.title} opportunity at our company"
            body = result.get("body") or self._fallback_body(candidate, job_role)
            return subject, body
        except Exception:
            fb = await self.fallback(candidate, job_role)
            return fb["subject"], fb["body"]

    def _fallback_body(self, candidate: Candidate, job_role: JobRole) -> str:
        skills_str = ", ".join((candidate.skills or [])[:3])
        first_name = candidate.full_name.split()[0] if candidate.full_name else "there"
        return f"""Hi {first_name},

I came across your profile and was genuinely impressed by your background in {skills_str or 'software engineering'} at {candidate.current_company or 'your current company'}.

We're building something exciting and are looking for a {job_role.title} to join our team. Given your experience with {skills_str or 'relevant technologies'}, I think you could make a real impact here.

I'd love to have a quick 20-minute chat to share more about what we're working on and hear about what you're looking for next.

Would you be open to connecting this week?

Best regards,
ARIA Recruitment Team
"""

    async def approve_and_queue(self, message_id: str, db: AsyncSession) -> dict:
        result = await db.execute(
            select(OutreachMessage).where(OutreachMessage.id == UUID(message_id))
        )
        message = result.scalar_one_or_none()
        if not message:
            return {"error": "Message not found"}

        message.status = "approved"
        await db.flush()

        await redis_service.push_to_queue("aria:outreach:send", message_id)

        log = AgentLog(
            agent_name=self.name,
            action="approve_message",
            status="success",
            candidate_id=message.candidate_id,
            message=f"Message {message_id} approved and queued for sending",
        )
        db.add(log)
        await db.flush()

        return {"message_id": message_id, "status": "approved"}

    async def simulate_send(self, message_id: str, db: AsyncSession) -> dict:
        result = await db.execute(
            select(OutreachMessage).where(OutreachMessage.id == UUID(message_id))
        )
        message = result.scalar_one_or_none()
        if not message:
            return {"error": "Message not found"}

        now = datetime.now(timezone.utc)
        message.status = "sent"
        message.sent_at = now

        # Increment AB test send counter
        campaign_result = await db.execute(
            select(OutreachCampaign).where(OutreachCampaign.id == message.campaign_id)
        )
        campaign = campaign_result.scalar_one_or_none()
        if campaign:
            ab_result = await db.execute(
                select(ABTest).where(ABTest.job_role_id == campaign.job_role_id).order_by(ABTest.created_at.desc()).limit(1)
            )
            ab = ab_result.scalar_one_or_none()
            variant = getattr(message, "ab_variant", None) or (message.personalization_notes or {}).get("ab_variant")
            if ab and variant == "A":
                ab.variant_a_sends = (ab.variant_a_sends or 0) + 1
            elif ab and variant == "B":
                ab.variant_b_sends = (ab.variant_b_sends or 0) + 1

            if ab and not ab.winner:
                await self.determine_winner(str(ab.id), db)

        await db.flush()

        # Real send via SendGrid if API key set
        if os.getenv("SENDGRID_API_KEY"):
            try:
                from app.services.email_service import email_service
                candidate_result = await db.execute(
                    select(Candidate).where(Candidate.id == message.candidate_id)
                )
                candidate = candidate_result.scalar_one_or_none()
                if candidate and candidate.email:
                    await email_service.send_outreach_message(
                        to=candidate.email,
                        subject=message.subject or "Opportunity",
                        body=message.body,
                    )
            except Exception as e:
                from app.core.logging import logger
                logger.warning("outreach_email_send_failed", message_id=message_id, error=str(e))

        log = AgentLog(
            agent_name=self.name,
            action="send_message",
            status="success",
            candidate_id=message.candidate_id,
            message=f"Message sent to candidate",
        )
        db.add(log)
        await db.flush()

        asyncio.create_task(self._simulate_open(message_id))

        return {"message_id": message_id, "status": "sent", "sent_at": now.isoformat()}

    async def determine_winner(self, ab_test_id: str, db: AsyncSession) -> dict:
        result = await db.execute(select(ABTest).where(ABTest.id == UUID(ab_test_id)))
        ab = result.scalar_one_or_none()
        if not ab:
            return {"error": "AB test not found"}

        if (ab.variant_a_sends or 0) < 20 or (ab.variant_b_sends or 0) < 20:
            return {"status": "insufficient_data"}

        a_rate = (ab.variant_a_replies or 0) / max(ab.variant_a_sends or 1, 1)
        b_rate = (ab.variant_b_replies or 0) / max(ab.variant_b_sends or 1, 1)

        winner = "A" if a_rate >= b_rate else "B"
        ab.winner = winner
        await db.flush()
        return {"winner": winner, "variant_a_reply_rate": a_rate, "variant_b_reply_rate": b_rate}

    async def _simulate_open(self, message_id: str):
        await asyncio.sleep(30)
        from app.database import AsyncSessionLocal
        async with AsyncSessionLocal() as db:
            result = await db.execute(
                select(OutreachMessage).where(OutreachMessage.id == UUID(message_id))
            )
            message = result.scalar_one_or_none()
            if message and message.status == "sent":
                message.status = "opened"
                message.opened_at = datetime.now(timezone.utc)
                await db.commit()
