"""add archived flag to trend_score

Revision ID: 0010
Revises: 0009
Create Date: 2026-06-23

"""
import sqlalchemy as sa

from alembic import op

revision = "0010"
down_revision = "0009"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "trend_score",
        sa.Column("archived", sa.Boolean(), nullable=False, server_default=sa.false()),
        schema="sip",
    )


def downgrade() -> None:
    op.drop_column("trend_score", "archived", schema="sip")
