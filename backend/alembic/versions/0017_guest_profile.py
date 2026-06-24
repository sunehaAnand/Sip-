"""create guest_profile table

Revision ID: 0017
Revises: 0016
Create Date: 2026-06-24

"""
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import ARRAY, UUID

from alembic import op

revision = "0017"
down_revision = "0016"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "guest_profile",
        sa.Column("id", UUID(as_uuid=True), primary_key=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("name", sa.String(), nullable=False),
        sa.Column("title", sa.String(), nullable=False),
        sa.Column("domain_expertise", ARRAY(sa.String()), nullable=False),
        sa.Column("social_presence", sa.String(), nullable=False),
        sa.Column("previous_appearances", sa.Integer(), nullable=False),
        sa.Column(
            "on_camera_comfort",
            sa.Enum("low", "medium", "high", name="on_camera_comfort", schema="sip"),
            nullable=False,
        ),
        sa.Column("language_preference", sa.String(), nullable=False),
        schema="sip",
    )


def downgrade() -> None:
    op.drop_table("guest_profile", schema="sip")
