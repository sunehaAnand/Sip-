"""create publish_job table

Revision ID: 0031
Revises: 0030
Create Date: 2026-06-25

"""
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import UUID

from alembic import op

revision = "0031"
down_revision = "0030"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "publish_job",
        sa.Column("id", UUID(as_uuid=True), primary_key=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column(
            "show_brief_id", UUID(as_uuid=True), sa.ForeignKey("sip.show_brief.id"), nullable=False
        ),
        sa.Column(
            "publish_target_id",
            UUID(as_uuid=True),
            sa.ForeignKey("sip.publish_target.id"),
            nullable=False,
        ),
        sa.Column("version_file_ref", sa.String(), nullable=False),
        sa.Column("justification", sa.Text(), nullable=False),
        sa.Column("scheduled_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("published_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column(
            "status",
            sa.Enum(
                "queued",
                "scheduled",
                "publishing",
                "published",
                "failed",
                "cancelled",
                name="publish_job_status",
                schema="sip",
            ),
            nullable=False,
        ),
        schema="sip",
    )


def downgrade() -> None:
    op.drop_table("publish_job", schema="sip")
