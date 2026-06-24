"""create show_brief table

Revision ID: 0015
Revises: 0014
Create Date: 2026-06-24

"""
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import UUID

from alembic import op

revision = "0015"
down_revision = "0014"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "show_brief",
        sa.Column("id", UUID(as_uuid=True), primary_key=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column(
            "content_item_id",
            UUID(as_uuid=True),
            sa.ForeignKey("sip.content_item.id"),
            nullable=False,
        ),
        sa.Column(
            "format_id", UUID(as_uuid=True), sa.ForeignKey("sip.show_format.id"), nullable=False
        ),
        sa.Column("title", sa.String(), nullable=False),
        sa.Column("topic", sa.String(), nullable=False),
        sa.Column("angle", sa.Text(), nullable=False),
        sa.Column("why_selected", sa.Text(), nullable=False),
        sa.Column("why_now", sa.Text(), nullable=False),
        sa.Column("why_important", sa.Text(), nullable=False),
        sa.Column("what_impact", sa.Text(), nullable=False),
        sa.Column("what_awareness", sa.Text(), nullable=False),
        sa.Column("audience_profile", sa.Text(), nullable=False),
        sa.Column("episode_number", sa.Integer(), nullable=False),
        sa.Column(
            "status",
            sa.Enum(
                "draft", "pending_approval", "approved", "rejected",
                name="show_brief_status", schema="sip",
            ),
            nullable=False,
        ),
        sa.Column("created_by", sa.String(), nullable=False),
        schema="sip",
    )


def downgrade() -> None:
    op.drop_table("show_brief", schema="sip")
    sa.Enum(name="show_brief_status", schema="sip").drop(op.get_bind(), checkfirst=False)
