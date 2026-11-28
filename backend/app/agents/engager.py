import time
from datetime import datetime, timezone, timedelta
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.agents.base_agent import BaseAgent
from app.models.candidate import Candidate
from app.models.evaluation import Evaluation
from app.models.job_role import JobRole
from app.models.outreach import OutreachMessage, OutreachCampaign
from app.models.ab_test import ABTest
from app.models.agent_log import AgentLog
from app.models.user import User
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

    async def _next_variant(self, ab: ABTest, job_role_id, db: AsyncSession) -> str:
        """The winner once there is one; otherwise the tone used least so far for this role,
        counted over drafted messages so consecutive drafts alternate A, B, A, B."""
        if ab.winner:
            return ab.winner
        rows = await db.execute(
            select(OutreachMessage.ab_variant, func.count(OutreachMessage.id))
            .join(OutreachCampaign, OutreachCampaign.id == OutreachMessage.campaign_id)
            .where(OutreachCampaign.job_role_id == job_role_id)
            .group_by(OutreachMessage.ab_variant)
        )
        counts = {v: n for v, n in rows.all()}
        return "A" if counts.get("A", 0) <= counts.get("B", 0) else "B"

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
        if await self.is_opted_out(candidate.id, db):
            return {"error": "Candidate opted out of contact"}

        ab = await self._get_or_create_ab_test(job_role.id, db)
        variant = await self._next_variant(ab, job_role.id, db)
        sender = await db.get(User, job_role.recruiter_id)
        system_prompt = ab.variant_a_prompt if variant == "A" else ab.variant_b_prompt

        send_time = datetime.now(timezone.utc) + timedelta(hours=9)

        subject, body = await self._generate_message(candidate, job_role, evaluation, system_prompt,
                                                     variant=variant, sender=sender)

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
            ab_variant=variant,
            status="draft",
            scheduled_at=send_time,
        )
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

    @staticmethod
    def _shared_skills(candidate: Candidate, job_role: JobRole) -> list:
        required = {str(x).lower(): str(x) for x in (job_role.required_skills or [])}
        return [required[str(x).lower()] for x in (candidate.skills or []) if str(x).lower() in required][:3]

    async def fallback(self, candidate, job_role, *args, variant: str = "A", sender=None, **kwargs) -> dict:
        """Template message used when no LLM is configured. Two genuinely different tones
        (A warm, B direct) so the A/B test still means something; signed by the recruiter."""
        first = (candidate.full_name or "").split()[0] if candidate.full_name else "there"
        shared = self._shared_skills(candidate, job_role)
        skills = ", ".join(shared) if shared else ", ".join((candidate.skills or [])[:2])
        name = (getattr(sender, "full_name", None) or "").strip() or "The hiring team"
        company = (getattr(sender, "company", None) or "").strip()
        at = f" at {company}" if company else ""
        where = f" ({job_role.location})" if getattr(job_role, "location", None) else ""
        sign = f"{name}{chr(10) + company if company else ''}"
        background = f" and your work with {skills}" if skills else ""
        if variant == "B":
            subject = f"{job_role.title} role{at}"
            body = (f"Hi {first},\n\n"
                    f"I'm hiring a {job_role.title}{at}{where}. Your experience"
                    f"{' as ' + candidate.current_role if candidate.current_role else ''}{background} matches what the role needs.\n\n"
                    f"Would you be open to a 20-minute call this week or next to see if it's a fit?\n\n"
                    f"Regards,\n{sign}")
        else:
            subject = f"{first}, a {job_role.title} role you might like"
            body = (f"Hi {first},\n\n"
                    f"I came across your profile{' at ' + candidate.current_company if candidate.current_company else ''}{background} caught my eye.\n\n"
                    f"We're looking for a {job_role.title}{at}{where}, and I think you could do great things here.\n\n"
                    f"Fancy a relaxed 20-minute chat? No preparation needed.\n\n"
                    f"Best,\n{sign}")
        return {"subject": subject, "body": body}

    async def _generate_message(self, candidate: Candidate, job_role: JobRole, evaluation: Evaluation, system_prompt: str,
                                variant: str = "A", sender=None):
        sender_name = (getattr(sender, "full_name", None) or "the hiring team")
        sender_company = f", {sender.company}" if getattr(sender, "company", None) else ""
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

Sign the email as: {sender_name}{sender_company}
Keep it concise (3-4 short paragraphs) and specific to this person. Do not invent salary, perks or facts.
"""
        try:
            result = await self.with_retry(
                self._call_llm, system_prompt, user_prompt,
                fallback=lambda: self.fallback(candidate, job_role, variant=variant, sender=sender),
            )
            template = await self.fallback(candidate, job_role, variant=variant, sender=sender)
            if not result or not isinstance(result, dict):
                result = template
            return result.get("subject") or template["subject"], result.get("body") or template["body"]
        except Exception:
            fb = await self.fallback(candidate, job_role, variant=variant, sender=sender)
            return fb["subject"], fb["body"]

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

    # ------------------------------------------------------------------ sending & tracking

    async def _ab_test_for(self, message: OutreachMessage, db: AsyncSession):
        campaign = await db.get(OutreachCampaign, message.campaign_id)
        if not campaign:
            return None, None
        result = await db.execute(
            select(ABTest).where(ABTest.job_role_id == campaign.job_role_id)
            .order_by(ABTest.created_at.desc()).limit(1)
        )
        return campaign, result.scalar_one_or_none()

    @staticmethod
    def _variant(message: OutreachMessage):
        return message.ab_variant or (message.personalization_notes or {}).get("ab_variant")

    async def is_opted_out(self, candidate_id, db: AsyncSession) -> bool:
        """A candidate who opted out of any message must never be contacted again."""
        result = await db.execute(
            select(OutreachMessage.id).where(
                OutreachMessage.candidate_id == candidate_id,
                OutreachMessage.status == "opted_out",
            ).limit(1)
        )
        return result.scalar_one_or_none() is not None

    async def _record_sent(self, message: OutreachMessage, db: AsyncSession, via: str) -> None:
        """Mark a message sent once and count it in the campaign and the A/B test."""
        if message.sent_at is not None:
            return
        message.status = "sent"
        message.sent_at = datetime.now(timezone.utc)
        notes = dict(message.personalization_notes or {})
        notes["delivery"] = via
        message.personalization_notes = notes
        campaign, ab = await self._ab_test_for(message, db)
        if campaign:
            campaign.sent_count = (campaign.sent_count or 0) + 1
        variant = self._variant(message)
        if ab and variant == "A":
            ab.variant_a_sends = (ab.variant_a_sends or 0) + 1
        elif ab and variant == "B":
            ab.variant_b_sends = (ab.variant_b_sends or 0) + 1
        if ab and not ab.winner:
            await self.determine_winner(str(ab.id), db)
        db.add(AgentLog(agent_name=self.name, action="send_message", status="success",
                        candidate_id=message.candidate_id,
                        message=f"Message marked sent ({via})"))
        await db.flush()

    async def send_message(self, message_id: str, db: AsyncSession, recruiter_name: str = "") -> dict:
        """Send a message by email. Requires SENDGRID_API_KEY; never pretends to send.

        Returns {"status": "sent"} on success, or {"error": ...} with a reason the
        API turns into a clear message (not_configured, no_email, opted_out, send_failed)."""
        message = await db.get(OutreachMessage, UUID(message_id))
        if not message:
            return {"error": "not_found"}
        if message.sent_at is not None:
            return {"status": message.status, "already_sent": True}
        if await self.is_opted_out(message.candidate_id, db):
            return {"error": "opted_out"}
        candidate = await db.get(Candidate, message.candidate_id)
        if not candidate or not candidate.email:
            return {"error": "no_email"}

        from app.services.email_service import email_service
        if not email_service.configured:
            return {"error": "not_configured"}
        result = await email_service.send_outreach_message(
            candidate_email=candidate.email,
            subject=message.subject or "An opportunity you may like",
            body=message.body,
            recruiter_name=recruiter_name or "the hiring team",
        )
        if not result.get("success"):
            return {"error": "send_failed", "detail": result.get("error") or result.get("reason")}
        await self._record_sent(message, db, via="sendgrid")
        return {"message_id": message_id, "status": "sent", "sent_at": message.sent_at.isoformat()}

    async def simulate_send(self, message_id: str, db: AsyncSession) -> dict:
        """Deprecated name kept for compatibility: sends for real or reports why it can't."""
        return await self.send_message(message_id, db)

    async def mark_outcome(self, message_id: str, outcome: str, db: AsyncSession, positive: bool = False) -> dict:
        """Record what really happened to a message: sent (by hand), replied, bounced, opted_out."""
        message = await db.get(OutreachMessage, UUID(message_id))
        if not message:
            return {"error": "not_found"}
        now = datetime.now(timezone.utc)
        if outcome == "sent":
            await self._record_sent(message, db, via="manual")
        elif outcome == "replied":
            if message.sent_at is None:
                await self._record_sent(message, db, via="manual")
            first_reply = message.replied_at is None
            message.status = "replied"
            message.replied_at = message.replied_at or now
            notes = dict(message.personalization_notes or {})
            notes["reply_positive"] = bool(positive)
            message.personalization_notes = notes
            if first_reply:
                campaign, ab = await self._ab_test_for(message, db)
                if campaign:
                    campaign.replied_count = (campaign.replied_count or 0) + 1
                variant = self._variant(message)
                if ab and variant == "A":
                    ab.variant_a_replies = (ab.variant_a_replies or 0) + 1
                elif ab and variant == "B":
                    ab.variant_b_replies = (ab.variant_b_replies or 0) + 1
                if ab and not ab.winner:
                    await self.determine_winner(str(ab.id), db)
        elif outcome in ("bounced", "opted_out"):
            message.status = outcome
        else:
            return {"error": "invalid_outcome"}
        db.add(AgentLog(agent_name=self.name, action=f"message_{outcome}", status="success",
                        candidate_id=message.candidate_id, message=f"Message marked {outcome}"))
        await db.flush()
        return {"message_id": message_id, "status": message.status}

    async def determine_winner(self, ab_test_id: str, db: AsyncSession) -> dict:
        result = await db.execute(select(ABTest).where(ABTest.id == UUID(ab_test_id)))
        ab = result.scalar_one_or_none()
        if not ab:
            return {"error": "AB test not found"}

        if (ab.variant_a_sends or 0) < 20 or (ab.variant_b_sends or 0) < 20:
            return {"status": "insufficient_data"}

        a_rate = (ab.variant_a_replies or 0) / max(ab.variant_a_sends or 1, 1)
        b_rate = (ab.variant_b_replies or 0) / max(ab.variant_b_sends or 1, 1)
        if a_rate == b_rate:
            return {"status": "tied", "variant_a_reply_rate": a_rate, "variant_b_reply_rate": b_rate}

        winner = "A" if a_rate > b_rate else "B"
        ab.winner = winner
        await db.flush()
        return {"winner": winner, "variant_a_reply_rate": a_rate, "variant_b_reply_rate": b_rate}
