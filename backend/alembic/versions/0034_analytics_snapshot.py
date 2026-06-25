"""create analytics_snapshot table

Revision ID: 0034
Revises: 0033
Create Date: 2026-06-25

"""
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import UUID

from alembic import op

revision = "0034"
down_revision = "0033"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "analytics_snapshot",
        sa.Column("id", UUID(as_uuid=True), primary_key=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column(
            "publish_job_id", UUID(as_uuid=True), sa.ForeignKey("sip.publish_job.id"), nullable=False
        ),
        sa.Column("reach", sa.Integer(), nullable=False),
        sa.Column("watch_time_pct", sa.Float(), nullable=False),
        sa.Column("retention_rate", sa.Float(), nullable=False),
        sa.Column("shares", sa.Integer(), nullable=False),
        sa.Column("comments", sa.Integer(), nullable=False),
        sa.Column("ctr", sa.Float(), nullable=False),
        sa.Column("new_followers", sa.Integer(), nullable=False),
        sa.Column("captured_at", sa.DateTime(timezone=True), nullable=False),
        schema="sip",
    )


def downgrade() -> None:
    op.drop_table("analytics_snapshot", schema="sip")
