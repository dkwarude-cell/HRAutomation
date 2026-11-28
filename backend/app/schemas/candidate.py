from pydantic import BaseModel, EmailStr
from typing import Optional, List, Any
from uuid import UUID
from datetime import datetime


class CandidateCreate(BaseModel):
    full_name: str
    email: Optional[str] = None
    phone: Optional[str] = None
    location: Optional[str] = None
    current_company: Optional[str] = None
    current_role: Optional[str] = None
    years_experience: float = 0
    skills: List[str] = []
    bio: Optional[str] = None
    linkedin_url: Optional[str] = None
    github_url: Optional[str] = None
    portfolio_url: Optional[str] = None
    assessment_score: float = 0
    activity_score: float = 0
    source: str = "manual"


class CandidateResponse(BaseModel):
    id: UUID
    full_name: str
    email: Optional[str] = None
    phone: Optional[str] = None
    location: Optional[str] = None
    current_company: Optional[str] = None
    current_role: Optional[str] = None
    years_experience: float
    skills: List[str]
    bio: Optional[str] = None
    resume_text: Optional[str] = None
    linkedin_url: Optional[str] = None
    github_url: Optional[str] = None
    assessment_score: float
    activity_score: float
    last_active: Optional[datetime] = None
    status: str
    source: str
    created_at: datetime

    model_config = {"from_attributes": True}


class CandidateList(BaseModel):
    total: int
    page: int
    page_size: int
    items: List[CandidateResponse]


class CandidateUpdate(BaseModel):
    """Correct any field of a candidate (e.g. after a CV was parsed)."""
    full_name: Optional[str] = None
    email: Optional[str] = None
    phone: Optional[str] = None
    location: Optional[str] = None
    current_company: Optional[str] = None
    current_role: Optional[str] = None
    years_experience: Optional[float] = None
    skills: Optional[List[str]] = None
    bio: Optional[str] = None
    linkedin_url: Optional[str] = None
    github_url: Optional[str] = None
    assessment_score: Optional[float] = None


class ImportRowIssue(BaseModel):
    row: int
    reason: str


class CandidateImportResult(BaseModel):
    created: int
    skipped: List[ImportRowIssue]


class CVUploadResult(BaseModel):
    file: str
    status: str                       # created | duplicate | error
    candidate_id: Optional[str] = None
    full_name: Optional[str] = None
    message: Optional[str] = None
