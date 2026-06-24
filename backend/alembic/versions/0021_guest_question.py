"""create guest_question table

Revision ID: 0021
Revises: 0020
Create Date: 2026-06-24

"""
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import UUID

from alembic import op

revision = "0021"
down_revision = "0020"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "guest_question",
        sa.Column("id", UUID(as_uuid=True), primary_key=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column(
            "guest_profile_id",
            UUID(as_uuid=True),
            sa.ForeignKey("sip.guest_profile.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "category",
            sa.Enum(
                "icebreaker",
                "background",
                "core_topic",
                "challenging",
                "closing",
                name="question_category",
                schema="sip",
            ),
            nullable=False,
        ),
        sa.Column("text", sa.Text(), nullable=False),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column("order_index", sa.Integer(), nullable=False),
        sa.Column("created_by", sa.String(), nullable=False),
        schema="sip",
    )


def downgrade() -> None:
    op.drop_table("guest_question", schema="sip")
