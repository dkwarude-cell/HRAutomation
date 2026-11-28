from pydantic import BaseModel
from typing import Optional, List, Any
from uuid import UUID
from datetime import datetime


class MetricsResponse(BaseModel):
    total_candidates: int
    high_score_matches: int
    outreach_sent: int
    outreach_opened: int
    outreach_replied: int
    avg_time_to_shortlist_hours: Optional[float] = None  # None until something is shortlisted
    total_evaluations: int
    shortlisted_count: int


class ActivityItem(BaseModel):
    id: str
    agent: str
    action: str
    message: Optional[str] = None
    status: str
    time_ago: str
    created_at: datetime


class DashboardShortlist(BaseModel):
    evaluation_id: UUID
    candidate_id: UUID
    candidate_name: str
    candidate_role: Optional[str] = None
    candidate_company: Optional[str] = None
    candidate_skills: List[str] = []
    overall_score: float
    technical_score: float
    experience_score: float
    similarity_score: float
    status: str
    rank: int
