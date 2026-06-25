"""add escalated_at to broadcast_approval

Revision ID: 0029
Revises: 0028
Create Date: 2026-06-25

"""
import sqlalchemy as sa

from alembic import op

revision = "0029"
down_revision = "0028"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "broadcast_approval",
        sa.Column("escalated_at", sa.DateTime(timezone=True), nullable=True),
        schema="sip",
    )


def downgrade() -> None:
    op.drop_column("broadcast_approval", "escalated_at", schema="sip")
