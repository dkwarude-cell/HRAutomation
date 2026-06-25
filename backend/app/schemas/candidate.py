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
