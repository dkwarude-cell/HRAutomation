from pydantic import BaseModel
from typing import Any, Dict, List, Literal, Optional
from uuid import UUID
from datetime import datetime


class CampaignCreate(BaseModel):
    job_role_id: UUID
    name: str
    description: Optional[str] = None


class CampaignResponse(BaseModel):
    id: UUID
    job_role_id: UUID
    name: str
    description: Optional[str] = None
    status: str
    sent_count: int
    opened_count: int
    replied_count: int
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class MessageResponse(BaseModel):
    id: UUID
    campaign_id: UUID
    candidate_id: UUID
    evaluation_id: Optional[UUID] = None
    subject: Optional[str] = None
    body: str
    personalization_notes: Dict[str, Any]
    ab_variant: Optional[str] = None
    status: str
    scheduled_at: Optional[datetime] = None
    sent_at: Optional[datetime] = None
    opened_at: Optional[datetime] = None
    replied_at: Optional[datetime] = None
    created_at: datetime

    model_config = {"from_attributes": True}


class MessageUpdate(BaseModel):
    """Edit a draft before it is sent."""
    subject: Optional[str] = None
    body: Optional[str] = None


class MessageOutcome(BaseModel):
    """What really happened to a message, recorded by the recruiter."""
    outcome: Literal["sent", "replied", "bounced", "opted_out"]
    positive: bool = False   # with "replied": the candidate is interested
