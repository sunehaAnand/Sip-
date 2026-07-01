"""create checklist, checklist_completion, and training_video tables

Revision ID: 0037
Revises: 0036
Create Date: 2026-06-25

"""
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import UUID

from alembic import op

revision = "0037"
down_revision = "0036"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "checklist",
        sa.Column("id", UUID(as_uuid=True), primary_key=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column(
            "sop_document_id",
            UUID(as_uuid=True),
            sa.ForeignKey("sip.sop_document.id"),
            nullable=False,
        ),
        sa.Column("title", sa.String(), nullable=False),
        sa.Column("items", sa.JSON(), nullable=False),
        sa.Column("created_by", sa.String(), nullable=False),
        schema="sip",
    )

    op.create_table(
        "checklist_completion",
        sa.Column("id", UUID(as_uuid=True), primary_key=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column(
            "checklist_id", UUID(as_uuid=True), sa.ForeignKey("sip.checklist.id"), nullable=False
        ),
        sa.Column("user_sub", sa.String(), nullable=False),
        sa.Column("completed_items", sa.JSON(), nullable=False),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
        sa.UniqueConstraint("checklist_id", "user_sub", name="uq_checklist_completion_user"),
        schema="sip",
    )

    op.create_table(
        "training_video",
        sa.Column("id", UUID(as_uuid=True), primary_key=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column(
            "sop_document_id",
            UUID(as_uuid=True),
            sa.ForeignKey("sip.sop_document.id"),
            nullable=True,
        ),
        sa.Column("title", sa.String(), nullable=False),
        sa.Column("video_url", sa.String(), nullable=True),
        sa.Column("file_key", sa.String(), nullable=True),
        sa.Column("file_name", sa.String(), nullable=True),
        sa.Column("content_type", sa.String(), nullable=True),
        sa.Column("uploaded_by", sa.String(), nullable=False),
        schema="sip",
    )


def downgrade() -> None:
    op.drop_table("training_video", schema="sip")
    op.drop_table("checklist_completion", schema="sip")
    op.drop_table("checklist", schema="sip")
