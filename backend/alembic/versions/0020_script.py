"""create script table

Revision ID: 0020
Revises: 0019
Create Date: 2026-06-24

"""
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import UUID

from alembic import op

revision = "0020"
down_revision = "0019"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "script",
        sa.Column("id", UUID(as_uuid=True), primary_key=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column(
            "show_brief_id", UUID(as_uuid=True), sa.ForeignKey("sip.show_brief.id"), nullable=False
        ),
        sa.Column(
            "stage",
            sa.Enum(
                "outline",
                "draft1",
                "draft2",
                "review",
                "approval",
                "final",
                "locked",
                name="script_stage",
                schema="sip",
            ),
            nullable=False,
        ),
        sa.Column("content", sa.Text(), nullable=False),
        sa.Column("diff", sa.Text(), nullable=True),
        sa.Column("version", sa.Integer(), nullable=False),
        sa.Column(
            "supersedes_id", UUID(as_uuid=True), sa.ForeignKey("sip.script.id"), nullable=True
        ),
        sa.Column("is_latest", sa.Boolean(), nullable=False),
        sa.Column("author", sa.String(), nullable=False),
        schema="sip",
    )


def downgrade() -> None:
    op.drop_table("script", schema="sip")
