import uuid

from sqlalchemy import Column, String, Integer, Text, DateTime, ForeignKey, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship

from app.database import Base

# NOTE: The OutreachMessage model also needs a column `ab_variant VARCHAR(1)`.
# This column is added via Alembic migration 002_phase2.py (ALTER TABLE outreach_messages ADD COLUMN ab_variant VARCHAR(1)).


class ABTest(Base):
    __tablename__ = "ab_tests"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    job_role_id = Column(
        UUID(as_uuid=True),
        ForeignKey("job_roles.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    variant_a_prompt = Column(Text, nullable=False)
    variant_b_prompt = Column(Text, nullable=False)
    variant_a_sends = Column(Integer, default=0, nullable=False)
    variant_b_sends = Column(Integer, default=0, nullable=False)
    variant_a_opens = Column(Integer, default=0, nullable=False)
    variant_b_opens = Column(Integer, default=0, nullable=False)
    variant_a_replies = Column(Integer, default=0, nullable=False)
    variant_b_replies = Column(Integer, default=0, nullable=False)
    winner = Column(String(1), nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    job_role = relationship("JobRole")
