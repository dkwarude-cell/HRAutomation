from pydantic import BaseModel
from typing import Optional, List
from uuid import UUID
from datetime import datetime


class JobRoleCreate(BaseModel):
    title: str
    department: Optional[str] = None
    location: Optional[str] = None
    description: Optional[str] = None
    required_skills: List[str] = []
    nice_to_have_skills: List[str] = []
    min_experience: float = 0
    max_experience: float = 10
    salary_min: Optional[int] = None
    salary_max: Optional[int] = None
    employment_type: str = "full-time"


class JobRoleUpdate(BaseModel):
    title: Optional[str] = None
    department: Optional[str] = None
    location: Optional[str] = None
    description: Optional[str] = None
    required_skills: Optional[List[str]] = None
    nice_to_have_skills: Optional[List[str]] = None
    min_experience: Optional[float] = None
    max_experience: Optional[float] = None
    salary_min: Optional[int] = None
    salary_max: Optional[int] = None
    employment_type: Optional[str] = None
    status: Optional[str] = None


class JobRoleResponse(BaseModel):
    id: UUID
    recruiter_id: UUID
    title: str
    department: Optional[str] = None
    location: Optional[str] = None
    description: Optional[str] = None
    required_skills: List[str]
    nice_to_have_skills: List[str]
    min_experience: float
    max_experience: float
    salary_min: Optional[int] = None
    salary_max: Optional[int] = None
    employment_type: str
    status: str
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}
