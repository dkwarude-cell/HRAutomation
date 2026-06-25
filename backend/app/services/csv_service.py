import io
from datetime import datetime
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.candidate import Candidate
from app.models.evaluation import Evaluation
from app.models.job_role import JobRole
from app.models.outreach import OutreachMessage, OutreachCampaign
from app.core.logging import logger


class CSVService:
    """Service for exporting data as Excel files via pandas/openpyxl."""

    async def export_shortlist(
        self, job_role_id: str, db: AsyncSession
    ) -> tuple[str, bytes]:
        """Export the shortlist for a job role as an Excel file."""
        import pandas as pd

        result = await db.execute(
            select(Evaluation, Candidate, JobRole)
            .join(Candidate, Evaluation.candidate_id == Candidate.id)
            .join(JobRole, Evaluation.job_role_id == JobRole.id)
            .where(Evaluation.job_role_id == UUID(job_role_id))
            .order_by(Evaluation.overall_score.desc())
        )
        rows = result.all()

        if not rows:
            job_result = await db.execute(select(JobRole).where(JobRole.id == UUID(job_role_id)))
            job = job_result.scalar_one_or_none()
            job_title = job.title if job else job_role_id
        else:
            job_title = rows[0][2].title

        data = []
        for rank, (evaluation, candidate, job_role) in enumerate(rows, start=1):
            data.append({
                "Rank": rank,
                "Candidate Name": candidate.full_name,
                "Current Role": candidate.current_role or "",
                "Current Company": candidate.current_company or "",
                "Location": candidate.location or "",
                "Years Experience": candidate.years_experience,
                "Skills": ", ".join(candidate.skills or []),
                "Overall Score": round(evaluation.overall_score, 1),
                "Technical Score": round(evaluation.technical_score or 0, 1),
                "Experience Score": round(evaluation.experience_score or 0, 1),
                "Culture Score": round(evaluation.culture_score or 0, 1),
                "Assessment Score": round(evaluation.assessment_score or 0, 1),
                "Similarity Score": round((evaluation.similarity_score or 0) * 100, 1),
                "Status": evaluation.status,
                "Summary": evaluation.llm_summary or "",
                "Recommendation": evaluation.llm_recommendation or "",
                "Email": candidate.email or "",
                "LinkedIn": candidate.linkedin_url or "",
                "Evaluated At": evaluation.created_at.strftime("%Y-%m-%d %H:%M") if evaluation.created_at else "",
            })

        df = pd.DataFrame(data)
        output = io.BytesIO()
        with pd.ExcelWriter(output, engine="openpyxl") as writer:
            df.to_excel(writer, index=False, sheet_name="Shortlist")
            ws = writer.sheets["Shortlist"]
            # Auto-adjust column widths
            for column in ws.columns:
                max_length = max(len(str(cell.value or "")) for cell in column)
                ws.column_dimensions[column[0].column_letter].width = min(max_length + 4, 50)

        filename = f"shortlist_{job_title.replace(' ', '_')}_{datetime.now().strftime('%Y%m%d')}.xlsx"
        logger.info("shortlist_exported", job_role_id=job_role_id, rows=len(data))
        return filename, output.getvalue()

    async def export_outreach_report(
        self, campaign_id: str, db: AsyncSession
    ) -> tuple[str, bytes]:
        """Export outreach message stats for a campaign as an Excel file."""
        import pandas as pd

        result = await db.execute(
            select(OutreachMessage, Candidate, OutreachCampaign)
            .join(Candidate, OutreachMessage.candidate_id == Candidate.id)
            .join(OutreachCampaign, OutreachMessage.campaign_id == OutreachCampaign.id)
            .where(OutreachMessage.campaign_id == UUID(campaign_id))
            .order_by(OutreachMessage.created_at.desc())
        )
        rows = result.all()

        campaign_name = rows[0][2].name if rows else campaign_id

        data = []
        for message, candidate, campaign in rows:
            data.append({
                "Candidate Name": candidate.full_name,
                "Candidate Email": candidate.email or "",
                "Current Role": candidate.current_role or "",
                "Current Company": candidate.current_company or "",
                "Subject": message.subject or "",
                "Status": message.status,
                "AB Variant": getattr(message, "ab_variant", "") or "",
                "Scheduled At": message.scheduled_at.strftime("%Y-%m-%d %H:%M") if message.scheduled_at else "",
                "Sent At": message.sent_at.strftime("%Y-%m-%d %H:%M") if message.sent_at else "",
                "Opened At": message.opened_at.strftime("%Y-%m-%d %H:%M") if message.opened_at else "",
                "Replied At": message.replied_at.strftime("%Y-%m-%d %H:%M") if message.replied_at else "",
                "Created At": message.created_at.strftime("%Y-%m-%d %H:%M") if message.created_at else "",
            })

        # Summary stats
        total = len(data)
        sent = sum(1 for d in data if d["Status"] in ("sent", "opened", "replied"))
        opened = sum(1 for d in data if d["Status"] in ("opened", "replied"))
        replied = sum(1 for d in data if d["Status"] == "replied")

        summary_data = [{
            "Metric": m,
            "Count": c,
            "Rate": f"{c / max(total, 1) * 100:.1f}%",
        } for m, c in [("Total", total), ("Sent", sent), ("Opened", opened), ("Replied", replied)]]

        df_messages = pd.DataFrame(data)
        df_summary = pd.DataFrame(summary_data)

        output = io.BytesIO()
        with pd.ExcelWriter(output, engine="openpyxl") as writer:
            df_summary.to_excel(writer, index=False, sheet_name="Summary")
            df_messages.to_excel(writer, index=False, sheet_name="Messages")
            for sheet_name in writer.sheets:
                ws = writer.sheets[sheet_name]
                for column in ws.columns:
                    max_length = max(len(str(cell.value or "")) for cell in column)
                    ws.column_dimensions[column[0].column_letter].width = min(max_length + 4, 50)

        filename = f"outreach_{campaign_name.replace(' ', '_')}_{datetime.now().strftime('%Y%m%d')}.xlsx"
        logger.info("outreach_report_exported", campaign_id=campaign_id, rows=len(data))
        return filename, output.getvalue()


csv_service = CSVService()
