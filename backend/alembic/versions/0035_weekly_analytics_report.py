"""create weekly_analytics_report table

Revision ID: 0035
Revises: 0034
Create Date: 2026-06-25

"""
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import UUID

from alembic import op

revision = "0035"
down_revision = "0034"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "weekly_analytics_report",
        sa.Column("id", UUID(as_uuid=True), primary_key=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("week_start_date", sa.Date(), nullable=False, unique=True),
        sa.Column("top_shows", sa.JSON(), nullable=False),
        sa.Column("top_topics", sa.JSON(), nullable=False),
        sa.Column("underperformers", sa.JSON(), nullable=False),
        sa.Column("generated_at", sa.DateTime(timezone=True), nullable=False),
        schema="sip",
    )


def downgrade() -> None:
    op.drop_table("weekly_analytics_report", schema="sip")
