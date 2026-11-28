"""Reconcile databases created without migrations

Databases created by the old startup code (Base.metadata.create_all) have every
table but lack the columns and indexes that only migrations 001/002 defined. The
app stamps such databases at 002 and then runs this migration. Every statement is
idempotent, so it is a no-op on databases that were migrated normally.

Revision ID: 003
Revises: 002
"""
from alembic import op

revision = '003'
down_revision = '002'
branch_labels = None
depends_on = None

STATEMENTS = [
    # Columns added in 002 (missing on create_all databases until the models gained them)
    "ALTER TABLE outreach_messages ADD COLUMN IF NOT EXISTS ab_variant VARCHAR(1)",
    "ALTER TABLE users ADD COLUMN IF NOT EXISTS onboarding_completed BOOLEAN DEFAULT false",
    "ALTER TABLE users ADD COLUMN IF NOT EXISTS oauth_provider VARCHAR(50)",
    "ALTER TABLE users ADD COLUMN IF NOT EXISTS avatar_url VARCHAR(500)",
    # Query indexes from 001/002
    "CREATE INDEX IF NOT EXISTS ix_evaluations_overall_score ON evaluations (overall_score)",
    "CREATE INDEX IF NOT EXISTS ix_evaluations_candidate_job ON evaluations (candidate_id, job_role_id)",
    "CREATE INDEX IF NOT EXISTS ix_agent_logs_agent_name ON agent_logs (agent_name)",
    "CREATE INDEX IF NOT EXISTS ix_agent_logs_created_at ON agent_logs (created_at)",
    "CREATE INDEX IF NOT EXISTS ix_refresh_tokens_user_id ON refresh_tokens (user_id)",
    "CREATE INDEX IF NOT EXISTS ix_password_resets_user_id ON password_resets (user_id)",
    "CREATE INDEX IF NOT EXISTS ix_ab_tests_job_role_id ON ab_tests (job_role_id)",
    "CREATE INDEX IF NOT EXISTS ix_evaluator_feedback_evaluation_id ON evaluator_feedback (evaluation_id)",
    "CREATE INDEX IF NOT EXISTS ix_evaluator_feedback_job_role_id ON evaluator_feedback (job_role_id)",
    "CREATE INDEX IF NOT EXISTS ix_candidate_journey_candidate_id ON candidate_journey (candidate_id)",
    "CREATE INDEX IF NOT EXISTS ix_candidate_journey_job_role_id ON candidate_journey (job_role_id)",
    "CREATE INDEX IF NOT EXISTS ix_team_members_company_id ON team_members (company_id)",
    "CREATE INDEX IF NOT EXISTS ix_notifications_user_id ON notifications (user_id)",
    # Declared on the EvaluatorFeedback model (index=True) but missing from 002
    "CREATE INDEX IF NOT EXISTS ix_evaluator_feedback_candidate_id ON evaluator_feedback (candidate_id)",
    # Vector similarity indexes (pgvector)
    "CREATE INDEX IF NOT EXISTS ix_candidates_embedding_ivfflat ON candidates "
    "USING ivfflat (embedding vector_cosine_ops) WITH (lists = 100)",
    "CREATE INDEX IF NOT EXISTS ix_job_roles_embedding_ivfflat ON job_roles "
    "USING ivfflat (embedding vector_cosine_ops) WITH (lists = 10)",
]


def upgrade() -> None:
    for sql in STATEMENTS:
        op.execute(sql)


def downgrade() -> None:
    # Nothing to undo safely: these objects belong to 001/002 on migrated databases.
    pass
