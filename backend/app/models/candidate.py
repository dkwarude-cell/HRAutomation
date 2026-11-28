import uuid
from datetime import datetime
from sqlalchemy import Column, String, Integer, Float, DateTime, Text, func, ForeignKey, UniqueConstraint
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.orm import relationship
from pgvector.sqlalchemy import Vector
from app.database import Base


class Candidate(Base):
    __tablename__ = "candidates"
    # The same person can be a candidate for several recruiters; an email is unique per owner.
    __table_args__ = (UniqueConstraint("owner_id", "email", name="uq_candidates_owner_email"),)

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    # The recruiter whose talent pool this candidate belongs to. Every query is scoped by it.
    owner_id = Column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=True, index=True)
    full_name = Column(String(255), nullable=False)
    email = Column(String(255), nullable=True, index=True)
    phone = Column(String(50), nullable=True)
    location = Column(String(255), nullable=True)
    current_company = Column(String(255), nullable=True)
    current_role = Column(String(255), nullable=True)
    years_experience = Column(Float, default=0)
    skills = Column(JSONB, default=list)
    bio = Column(Text, nullable=True)
    resume_text = Column(Text, nullable=True)  # full text of an uploaded CV
    linkedin_url = Column(String(500), nullable=True)
    github_url = Column(String(500), nullable=True)
    portfolio_url = Column(String(500), nullable=True)
    assessment_score = Column(Float, default=0)
    activity_score = Column(Float, default=0)
    last_active = Column(DateTime(timezone=True), nullable=True)
    status = Column(String(50), default="active")
    source = Column(String(100), default="manual")
    embedding = Column(Vector(384), nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    evaluations = relationship("Evaluation", back_populates="candidate", cascade="all, delete-orphan")
    outreach_messages = relationship("OutreachMessage", back_populates="candidate", cascade="all, delete-orphan")
