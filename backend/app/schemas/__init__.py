from app.schemas.auth import UserRegister, UserLogin, TokenResponse, UserResponse
from app.schemas.candidate import CandidateCreate, CandidateResponse, CandidateList
from app.schemas.job_role import JobRoleCreate, JobRoleResponse, JobRoleUpdate
from app.schemas.evaluation import EvaluationResponse, EvaluationSummary
from app.schemas.outreach import CampaignCreate, CampaignResponse, MessageResponse
from app.schemas.dashboard import MetricsResponse, ActivityItem, DashboardShortlist

__all__ = [
    "UserRegister", "UserLogin", "TokenResponse", "UserResponse",
    "CandidateCreate", "CandidateResponse", "CandidateList",
    "JobRoleCreate", "JobRoleResponse", "JobRoleUpdate",
    "EvaluationResponse", "EvaluationSummary",
    "CampaignCreate", "CampaignResponse", "MessageResponse",
    "MetricsResponse", "ActivityItem", "DashboardShortlist",
]
