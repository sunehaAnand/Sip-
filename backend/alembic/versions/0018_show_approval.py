"""create show_approval table

Revision ID: 0018
Revises: 0017
Create Date: 2026-06-24

"""
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import UUID

from alembic import op

revision = "0018"
down_revision = "0017"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "show_approval",
        sa.Column("id", UUID(as_uuid=True), primary_key=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column(
            "show_brief_id", UUID(as_uuid=True), sa.ForeignKey("sip.show_brief.id"), nullable=False
        ),
        sa.Column(
            "stage",
            sa.Enum("content", "editorial", "management", name="approval_stage", schema="sip"),
            nullable=False,
        ),
        sa.Column("checklist_snapshot", sa.JSON(), nullable=True),
        sa.Column("approved_by", sa.String(), nullable=True),
        sa.Column("approved_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column(
            "status",
            sa.Enum("pending", "approved", "rejected", name="approval_status", schema="sip"),
            nullable=False,
        ),
        sa.UniqueConstraint("show_brief_id", "stage", name="uq_show_approval_brief_stage"),
        schema="sip",
    )


def downgrade() -> None:
    op.drop_table("show_approval", schema="sip")
