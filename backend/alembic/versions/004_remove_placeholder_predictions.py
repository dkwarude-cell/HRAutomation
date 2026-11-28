"""Remove placeholder predictions

Older versions stored three hard-coded "predictions" whenever the LLM was
unavailable, even for accounts with no hiring history. They are not forecasts,
so delete exactly those rows (matched on title, month and confidence).

Revision ID: 004
Revises: 003
"""
from alembic import op

revision = '004'
down_revision = '003'
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("""
        DELETE FROM predictions
        WHERE (role_title, predicted_month, confidence) IN (
            ('Senior DevOps Engineer', 'August 2026', 87),
            ('Senior Product Designer', 'September 2026', 73),
            ('Data Engineer', 'December 2026', 61)
        )
    """)


def downgrade() -> None:
    pass  # placeholder data is not restored
