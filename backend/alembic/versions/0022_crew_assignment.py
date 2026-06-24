"""create crew_assignment table

Revision ID: 0022
Revises: 0021
Create Date: 2026-06-24

"""
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import UUID

from alembic import op

revision = "0022"
down_revision = "0021"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "crew_assignment",
        sa.Column("id", UUID(as_uuid=True), primary_key=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column(
            "show_brief_id", UUID(as_uuid=True), sa.ForeignKey("sip.show_brief.id"), nullable=False
        ),
        sa.Column("crew_member_name", sa.String(), nullable=False),
        sa.Column("crew_member_contact", sa.String(), nullable=False),
        sa.Column(
            "role",
            sa.Enum(
                "director",
                "producer",
                "camera_operator",
                "audio_engineer",
                "lighting_technician",
                "editor",
                "production_assistant",
                name="crew_role",
                schema="sip",
            ),
            nullable=False,
        ),
        sa.Column("call_time", sa.DateTime(timezone=True), nullable=False),
        sa.Column("wrap_time", sa.DateTime(timezone=True), nullable=False),
        sa.Column("location", sa.String(), nullable=False),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column("confirmed", sa.Boolean(), nullable=False),
        sa.Column("created_by", sa.String(), nullable=False),
        schema="sip",
    )


def downgrade() -> None:
    op.drop_table("crew_assignment", schema="sip")
