"""create equipment_item and equipment_booking tables

Revision ID: 0024
Revises: 0023
Create Date: 2026-06-24

"""
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import UUID

from alembic import op

revision = "0024"
down_revision = "0023"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "equipment_item",
        sa.Column("id", UUID(as_uuid=True), primary_key=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("name", sa.String(), nullable=False),
        sa.Column(
            "equipment_type",
            sa.Enum(
                "camera",
                "microphone",
                "lighting",
                "tripod",
                "switcher",
                "monitor",
                "cable_kit",
                name="equipment_type",
                schema="sip",
            ),
            nullable=False,
        ),
        sa.Column("serial_number", sa.String(), nullable=True),
        sa.Column(
            "status",
            sa.Enum(
                "available", "in_repair", "retired", name="equipment_status", schema="sip"
            ),
            nullable=False,
        ),
        sa.Column("notes", sa.Text(), nullable=True),
        schema="sip",
    )

    op.create_table(
        "equipment_booking",
        sa.Column("id", UUID(as_uuid=True), primary_key=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column(
            "equipment_item_id",
            UUID(as_uuid=True),
            sa.ForeignKey("sip.equipment_item.id"),
            nullable=False,
        ),
        sa.Column(
            "show_brief_id", UUID(as_uuid=True), sa.ForeignKey("sip.show_brief.id"), nullable=False
        ),
        sa.Column("call_time", sa.DateTime(timezone=True), nullable=False),
        sa.Column("wrap_time", sa.DateTime(timezone=True), nullable=False),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column("booked_by", sa.String(), nullable=False),
        schema="sip",
    )


def downgrade() -> None:
    op.drop_table("equipment_booking", schema="sip")
    op.drop_table("equipment_item", schema="sip")
