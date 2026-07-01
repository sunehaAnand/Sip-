"""create sop_document table

Revision ID: 0036
Revises: 0035
Create Date: 2026-06-25

"""
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import UUID

from alembic import op

revision = "0036"
down_revision = "0035"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "sop_document",
        sa.Column("id", UUID(as_uuid=True), primary_key=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column(
            "layer",
            sa.Enum(
                "category", "department", "role", "task", name="sop_layer", schema="sip"
            ),
            nullable=False,
        ),
        sa.Column(
            "parent_id", UUID(as_uuid=True), sa.ForeignKey("sip.sop_document.id"), nullable=True
        ),
        sa.Column("module_ref", sa.String(), nullable=False),
        sa.Column("title", sa.String(), nullable=False),
        sa.Column("version", sa.Integer(), nullable=False),
        sa.Column("file_key", sa.String(), nullable=True),
        sa.Column("file_name", sa.String(), nullable=True),
        sa.Column("content_type", sa.String(), nullable=True),
        sa.Column(
            "supersedes_id",
            UUID(as_uuid=True),
            sa.ForeignKey("sip.sop_document.id"),
            nullable=True,
        ),
        sa.Column("is_latest", sa.Boolean(), nullable=False),
        sa.Column("published_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_by", sa.String(), nullable=False),
        schema="sip",
    )


def downgrade() -> None:
    op.drop_table("sop_document", schema="sip")
