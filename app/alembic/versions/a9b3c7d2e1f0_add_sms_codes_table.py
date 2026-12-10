"""add sms_codes table

Revision ID: a9b3c7d2e1f0
Revises: a1b2c3d4e5f6
Create Date: 2026-05-12 00:00:00.000000

Creates the sms_codes table used by SMSCode ORM model in services/sms_auth.py.
"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa


revision: str = "a9b3c7d2e1f0"
down_revision: Union[str, None] = "a1b2c3d4e5f6"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def _table_exists(table: str) -> bool:
    conn = op.get_bind()
    dialect = conn.dialect.name
    if dialect == "postgresql":
        result = conn.execute(
            sa.text("SELECT 1 FROM information_schema.tables WHERE table_name = :t"),
            {"t": table},
        )
        return result.fetchone() is not None
    result = conn.execute(
        sa.text("SELECT name FROM sqlite_master WHERE type=\x27table\x27 AND name=:t"),
        {"t": table},
    )
    return result.fetchone() is not None


def upgrade() -> None:
    if _table_exists("sms_codes"):
        return
    op.create_table(
        "sms_codes",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("phone", sa.String(32), nullable=False),
        sa.Column("code_hash", sa.String(128), nullable=False),
        sa.Column("created_at", sa.DateTime(), server_default=sa.func.now()),
        sa.Column("expires_at", sa.DateTime(), nullable=False),
        sa.Column("used", sa.Boolean(), nullable=False, server_default="0"),
    )
    op.create_index("ix_sms_codes_phone", "sms_codes", ["phone"])


def downgrade() -> None:
    op.drop_index("ix_sms_codes_phone", table_name="sms_codes")
    op.drop_table("sms_codes")
