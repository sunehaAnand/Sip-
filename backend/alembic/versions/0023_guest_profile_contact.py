"""add email and whatsapp_phone to guest_profile

Revision ID: 0023
Revises: 0022
Create Date: 2026-06-24

"""
import sqlalchemy as sa

from alembic import op

revision = "0023"
down_revision = "0022"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("guest_profile", sa.Column("email", sa.String(), nullable=True), schema="sip")
    op.add_column(
        "guest_profile", sa.Column("whatsapp_phone", sa.String(), nullable=True), schema="sip"
    )


def downgrade() -> None:
    op.drop_column("guest_profile", "whatsapp_phone", schema="sip")
    op.drop_column("guest_profile", "email", schema="sip")
