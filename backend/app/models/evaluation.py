import uuid
from datetime import datetime
from sqlalchemy import Column, String, Float, DateTime, ForeignKey, Text, func
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.orm import relationship
from app.database import Base


class Evaluation(Base):
    __tablename__ = "evaluations"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    candidate_id = Column(UUID(as_uuid=True), ForeignKey("candidates.id", ondelete="CASCADE"), nullable=False)
    job_role_id = Column(UUID(as_uuid=True), ForeignKey("job_roles.id", ondelete="CASCADE"), nullable=False)
    overall_score = Column(Float, default=0)
    technical_score = Column(Float, default=0)
    experience_score = Column(Float, default=0)
    culture_score = Column(Float, default=0)
    assessment_score = Column(Float, default=0)
    availability_score = Column(Float, default=0)
    similarity_score = Column(Float, default=0)
    dimension_breakdown = Column(JSONB, default=dict)
    llm_summary = Column(Text, nullable=True)
    llm_recommendation = Column(Text, nullable=True)
    status = Column(String(50), default="pending")
    evaluated_by = Column(String(50), default="aria")
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    candidate = relationship("Candidate", back_populates="evaluations")
    job_role = relationship("JobRole", back_populates="evaluations")
    outreach_messages = relationship("OutreachMessage", back_populates="evaluation", cascade="all, delete-orphan")
