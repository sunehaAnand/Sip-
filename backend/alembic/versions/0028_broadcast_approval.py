"""create broadcast_approval table

Revision ID: 0028
Revises: 0027
Create Date: 2026-06-25

"""
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import UUID

from alembic import op

revision = "0028"
down_revision = "0027"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "broadcast_approval",
        sa.Column("id", UUID(as_uuid=True), primary_key=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column(
            "show_brief_id", UUID(as_uuid=True), sa.ForeignKey("sip.show_brief.id"), nullable=False
        ),
        sa.Column(
            "gate",
            sa.Enum("legal", "editorial", "management", name="broadcast_gate", schema="sip"),
            nullable=False,
        ),
        sa.Column("checklist_snapshot", sa.JSON(), nullable=True),
        sa.Column("cleared_by", sa.String(), nullable=True),
        sa.Column("cleared_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column(
            "status",
            sa.Enum(
                "pending", "cleared", "rejected", name="broadcast_approval_status", schema="sip"
            ),
            nullable=False,
        ),
        sa.UniqueConstraint("show_brief_id", "gate", name="uq_broadcast_approval_brief_gate"),
        schema="sip",
    )


def downgrade() -> None:
    op.drop_table("broadcast_approval", schema="sip")
