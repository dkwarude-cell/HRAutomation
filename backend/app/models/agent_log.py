import uuid
from datetime import datetime
from sqlalchemy import Column, String, DateTime, Text, func, Integer
from sqlalchemy.dialects.postgresql import UUID, JSONB
from app.database import Base


class AgentLog(Base):
    __tablename__ = "agent_logs"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    agent_name = Column(String(100), nullable=False)
    action = Column(String(255), nullable=False)
    status = Column(String(50), default="success")
    recruiter_id = Column(UUID(as_uuid=True), nullable=True, index=True)  # account the entry belongs to
    job_role_id = Column(UUID(as_uuid=True), nullable=True)
    candidate_id = Column(UUID(as_uuid=True), nullable=True)
    details = Column(JSONB, default=dict)
    message = Column(Text, nullable=True)
    duration_ms = Column(Integer, nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
