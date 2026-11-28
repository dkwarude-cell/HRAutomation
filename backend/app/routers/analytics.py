from typing import Optional
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import Response, StreamingResponse
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models.user import User
from app.auth import get_current_user
from app.access import get_owned_campaign, get_owned_job
from app.services.pdf_service import pdf_service
from app.services.csv_service import csv_service
from app.core.logging import logger

router = APIRouter(prefix="/analytics", tags=["analytics"])


@router.get("/export/pdf")
async def export_pdf_report(
    job_role_id: UUID = Query(..., description="Job role ID to generate report for"),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Generate and return a PDF hiring report for a job role."""
    await get_owned_job(db, job_role_id, current_user.id)
    try:
        pdf_bytes = await pdf_service.generate_hiring_report(
            recruiter_id=str(current_user.id),
            job_role_id=str(job_role_id),
            db=db,
        )
        return Response(
            content=pdf_bytes,
            media_type="application/pdf",
            headers={
                "Content-Disposition": f"attachment; filename=hiring_report_{str(job_role_id)[:8]}.pdf",
                "Content-Length": str(len(pdf_bytes)),
            },
        )
    except Exception as e:
        logger.error("pdf_export_failed", job_role_id=str(job_role_id), error=str(e))
        raise HTTPException(status_code=500, detail=f"PDF generation failed: {str(e)}")


@router.get("/export/shortlist")
async def export_shortlist(
    job_role_id: UUID = Query(..., description="Job role ID to export shortlist for"),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Export the candidate shortlist for a job role as an Excel file."""
    await get_owned_job(db, job_role_id, current_user.id)
    try:
        filename, xlsx_bytes = await csv_service.export_shortlist(str(job_role_id), db)
        return Response(
            content=xlsx_bytes,
            media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            headers={
                "Content-Disposition": f"attachment; filename={filename}",
                "Content-Length": str(len(xlsx_bytes)),
            },
        )
    except Exception as e:
        logger.error("shortlist_export_failed", job_role_id=str(job_role_id), error=str(e))
        raise HTTPException(status_code=500, detail=f"Export failed: {str(e)}")


@router.get("/export/outreach")
async def export_outreach_report(
    campaign_id: UUID = Query(..., description="Campaign ID to export outreach report for"),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Export outreach message statistics for a campaign as an Excel file."""
    await get_owned_campaign(db, campaign_id, current_user.id)
    try:
        filename, xlsx_bytes = await csv_service.export_outreach_report(str(campaign_id), db)
        return Response(
            content=xlsx_bytes,
            media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            headers={
                "Content-Disposition": f"attachment; filename={filename}",
                "Content-Length": str(len(xlsx_bytes)),
            },
        )
    except Exception as e:
        logger.error("outreach_export_failed", campaign_id=str(campaign_id), error=str(e))
        raise HTTPException(status_code=500, detail=f"Export failed: {str(e)}")
