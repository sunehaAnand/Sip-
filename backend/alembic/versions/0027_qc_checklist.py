"""create qc_checklist table

Revision ID: 0027
Revises: 0026
Create Date: 2026-06-25

"""
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import UUID

from alembic import op

revision = "0027"
down_revision = "0026"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "qc_checklist",
        sa.Column("id", UUID(as_uuid=True), primary_key=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column(
            "edit_version_id",
            UUID(as_uuid=True),
            sa.ForeignKey("sip.edit_version.id"),
            nullable=False,
            unique=True,
        ),
        sa.Column("checklist", sa.JSON(), nullable=False),
        sa.Column("qc_score", sa.Integer(), nullable=False),
        sa.Column(
            "status",
            sa.Enum("pending", "passed", "failed", name="qc_status", schema="sip"),
            nullable=False,
        ),
        schema="sip",
    )


def downgrade() -> None:
    op.drop_table("qc_checklist", schema="sip")
