"""create posting_decision table

Revision ID: 0033
Revises: 0032
Create Date: 2026-06-25

"""
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import UUID

from alembic import op

revision = "0033"
down_revision = "0032"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "posting_decision",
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
        sa.Column(
            "justification",
            sa.Enum(
                "breaking_news",
                "trending_topic",
                "evergreen_content",
                "scheduled_feature",
                "audience_engagement",
                "competitive_response",
                name="posting_justification",
                schema="sip",
            ),
            nullable=False,
        ),
        sa.Column("reason", sa.Text(), nullable=False),
        sa.Column("planned_post_time", sa.DateTime(timezone=True), nullable=False),
        sa.Column("is_override", sa.Boolean(), nullable=False),
        sa.Column(
            "status",
            sa.Enum(
                "approved",
                "pending_override",
                "override_approved",
                "override_rejected",
                name="posting_decision_status",
                schema="sip",
            ),
            nullable=False,
        ),
        sa.Column("decided_by", sa.String(), nullable=False),
        sa.Column("override_reviewed_by", sa.String(), nullable=True),
        sa.Column("override_reviewed_at", sa.DateTime(timezone=True), nullable=True),
        schema="sip",
    )


def downgrade() -> None:
    op.drop_table("posting_decision", schema="sip")
