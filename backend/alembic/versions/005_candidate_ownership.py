"""Candidate ownership and per-account activity

- candidates.owner_id: the recruiter whose talent pool a candidate belongs to.
  Existing candidates are assigned to the recruiter whose job evaluated them;
  any left unassigned go to the oldest account (single-team installs).
- Email uniqueness becomes per owner (the same person may apply to two recruiters).
- agent_logs.recruiter_id: lets the activity feed show only the account's own events.

Revision ID: 005
Revises: 004
"""
from alembic import op

revision = '005'
down_revision = '004'
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("ALTER TABLE candidates ADD COLUMN IF NOT EXISTS owner_id UUID REFERENCES users(id) ON DELETE CASCADE")
    op.execute("CREATE INDEX IF NOT EXISTS ix_candidates_owner_id ON candidates (owner_id)")
    op.execute("""
        UPDATE candidates c SET owner_id = sub.recruiter_id
        FROM (SELECT DISTINCT ON (e.candidate_id) e.candidate_id, j.recruiter_id
              FROM evaluations e JOIN job_roles j ON j.id = e.job_role_id
              ORDER BY e.candidate_id, e.created_at) sub
        WHERE c.id = sub.candidate_id AND c.owner_id IS NULL
    """)
    op.execute("""
        UPDATE candidates SET owner_id = (SELECT id FROM users ORDER BY created_at LIMIT 1)
        WHERE owner_id IS NULL
    """)
    # Global email uniqueness came either from migration 001 (index) or create_all (constraint).
    op.execute("DROP INDEX IF EXISTS ix_candidates_email")
    op.execute("ALTER TABLE candidates DROP CONSTRAINT IF EXISTS candidates_email_key")
    op.execute("CREATE INDEX IF NOT EXISTS ix_candidates_email ON candidates (email)")
    op.execute("""
        DO $$ BEGIN
            IF NOT EXISTS (SELECT 1 FROM pg_constraint WHERE conname = 'uq_candidates_owner_email') THEN
                ALTER TABLE candidates ADD CONSTRAINT uq_candidates_owner_email UNIQUE (owner_id, email);
            END IF;
        END $$
    """)
    op.execute("ALTER TABLE agent_logs ADD COLUMN IF NOT EXISTS recruiter_id UUID")
    op.execute("CREATE INDEX IF NOT EXISTS ix_agent_logs_recruiter_id ON agent_logs (recruiter_id)")
    op.execute("""
        UPDATE agent_logs l SET recruiter_id = j.recruiter_id
        FROM job_roles j WHERE l.job_role_id = j.id AND l.recruiter_id IS NULL
    """)


def downgrade() -> None:
    op.execute("ALTER TABLE agent_logs DROP COLUMN IF EXISTS recruiter_id")
    op.execute("ALTER TABLE candidates DROP CONSTRAINT IF EXISTS uq_candidates_owner_email")
    op.execute("ALTER TABLE candidates DROP COLUMN IF EXISTS owner_id")
