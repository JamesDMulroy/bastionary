"""add email_otp_codes and runtime_config tables

Creates two tables that previously existed only in the ORM models (built on dev
via create_all, but never migrated for prod Postgres):

* ``email_otp_codes`` — durable, hashed one-time codes for passwordless login.
  The service was rewritten from an in-memory dict to this table so codes work
  under multi-worker gunicorn (Audit H1/SEC5/SEC6).
* ``runtime_config`` — persisted runtime overrides (e.g. default provider
  selections) so provider-switch commands actually take effect (Audit B1).

Both creates are guarded by an inspector check so the migration is safe on a DB
where create_all already built the table (dev), and chains to the current head.

Revision ID: f1c9a3b7d204
Revises: e7a2c4d9f1b8
Create Date: 2026-06-05 00:00:00.000000
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy import inspect


revision: str = "f1c9a3b7d204"
down_revision: Union[str, None] = "e7a2c4d9f1b8"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def _has_table(name: str) -> bool:
    bind = op.get_bind()
    return name in inspect(bind).get_table_names()


def upgrade() -> None:
    if not _has_table("email_otp_codes"):
        op.create_table(
            "email_otp_codes",
            sa.Column("id", sa.String(length=36), nullable=False),
            sa.Column("user_id", sa.String(length=36), nullable=True),
            sa.Column("email", sa.String(length=255), nullable=False),
            sa.Column("code_hash", sa.String(length=128), nullable=False),
            sa.Column("expires_at", sa.DateTime(), nullable=False),
            sa.Column("used_at", sa.DateTime(), nullable=True),
            sa.Column("attempts", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("ip_address", sa.String(length=45), nullable=True),
            sa.Column("created_at", sa.DateTime(), nullable=False, server_default=sa.func.now()),
            sa.PrimaryKeyConstraint("id"),
        )
        op.create_index("ix_email_otp_codes_user_id", "email_otp_codes", ["user_id"])
        op.create_index("ix_email_otp_codes_email", "email_otp_codes", ["email"])
    if not _has_table("runtime_config"):
        op.create_table(
            "runtime_config",
            sa.Column("key", sa.String(length=128), nullable=False),
            sa.Column("value", sa.String(length=512), nullable=True),
            sa.Column("updated_at", sa.DateTime(), nullable=False, server_default=sa.func.now()),
            sa.PrimaryKeyConstraint("key"),
        )


def downgrade() -> None:
    if _has_table("runtime_config"):
        op.drop_table("runtime_config")
    if _has_table("email_otp_codes"):
        op.drop_table("email_otp_codes")
