from pydantic import BaseModel
from typing import Optional, Dict, Any, List
from uuid import UUID
from datetime import datetime


class EvaluationResponse(BaseModel):
    id: UUID
    candidate_id: UUID
    job_role_id: UUID
    overall_score: float
    technical_score: float
    experience_score: float
    culture_score: float
    assessment_score: float
    availability_score: float
    similarity_score: float
    dimension_breakdown: Dict[str, Any]
    llm_summary: Optional[str] = None
    llm_recommendation: Optional[str] = None
    status: str
    evaluated_by: str
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class EvaluationSummary(BaseModel):
    id: UUID
    candidate_id: UUID
    candidate_name: str
    candidate_role: Optional[str] = None
    candidate_company: Optional[str] = None
    candidate_skills: List[str] = []
    overall_score: float
    technical_score: float
    experience_score: float
    status: str
    similarity_score: float

    model_config = {"from_attributes": True}
