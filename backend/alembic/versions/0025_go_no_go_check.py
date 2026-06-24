"""create go_no_go_check table

Revision ID: 0025
Revises: 0024
Create Date: 2026-06-24

"""
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import UUID

from alembic import op

revision = "0025"
down_revision = "0024"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "go_no_go_check",
        sa.Column("id", UUID(as_uuid=True), primary_key=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column(
            "show_brief_id",
            UUID(as_uuid=True),
            sa.ForeignKey("sip.show_brief.id"),
            nullable=False,
            unique=True,
        ),
        sa.Column("checklist", sa.JSON(), nullable=False),
        sa.Column(
            "status",
            sa.Enum("pending", "go", "no_go", name="go_no_go_status", schema="sip"),
            nullable=False,
        ),
        schema="sip",
    )


def downgrade() -> None:
    op.drop_table("go_no_go_check", schema="sip")
