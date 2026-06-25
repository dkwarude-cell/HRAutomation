import uuid

from sqlalchemy import Column, String, Float, Text, DateTime, ForeignKey, func
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.orm import relationship

from app.database import Base


class EvaluatorFeedback(Base):
    __tablename__ = "evaluator_feedback"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    evaluation_id = Column(
        UUID(as_uuid=True),
        ForeignKey("evaluations.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    job_role_id = Column(
        UUID(as_uuid=True),
        ForeignKey("job_roles.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    candidate_id = Column(
        UUID(as_uuid=True),
        ForeignKey("candidates.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    # 'rejection' | 'approval' | 'hired'
    feedback_type = Column(String(20), nullable=False)
    reason = Column(Text, nullable=True)
    predicted_score = Column(Float, nullable=False)
    dimension_scores = Column(JSONB, nullable=False, server_default="{}")
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    evaluation = relationship("Evaluation")
    job_role = relationship("JobRole")
    candidate = relationship("Candidate")
