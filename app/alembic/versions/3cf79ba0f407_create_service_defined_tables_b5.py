"""create_service_defined_tables_b5

Revision ID: 3cf79ba0f407
Revises: c80fdfd6f055
Create Date: 2026-06-09 21:12:59.911489

"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '3cf79ba0f407'
down_revision: Union[str, None] = 'c80fdfd6f055'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # B5: two models live in service modules, were never registered at create_all
    # time, and no migration ever created their tables → missing in production,
    # breaking token rotation/reuse-detection and username-change logging. Create
    # them. (config_audit_log is intentionally NOT here — it already exists in prod
    # via migration f3a8b9c2d1e0; only the dev create_all path lacked it, which the
    # database.init_db / alembic env.py model-registration imports fix.)
    #
    # Idempotent: this app is create_all-driven on startup, so a code build that
    # registers these models may have already created the tables (via create_all)
    # before this migration runs — guard each create so the migration tolerates a
    # pre-existing table instead of dying on DuplicateTableError. On a fresh DB the
    # tables are absent and are created normally.
    existing = set(sa.inspect(op.get_bind()).get_table_names())

    if "refresh_token_records" not in existing:
        op.create_table(
            "refresh_token_records",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column("family_id", sa.String(length=36), nullable=False),
            sa.Column("token_hash", sa.String(length=64), nullable=False),
            sa.Column("user_id", sa.String(length=36), nullable=False),
            sa.Column("used", sa.Boolean(), nullable=True),
            sa.Column("revoked", sa.Boolean(), nullable=True),
            sa.Column("generation", sa.Integer(), nullable=True),
            sa.Column("created_at", sa.DateTime(), nullable=True),
            sa.Column("used_at", sa.DateTime(), nullable=True),
        )
        op.create_index("ix_refresh_token_records_family_id", "refresh_token_records", ["family_id"])
        op.create_index("ix_refresh_token_records_token_hash", "refresh_token_records", ["token_hash"], unique=True)
        op.create_index("ix_refresh_token_records_user_id", "refresh_token_records", ["user_id"])

    if "username_change_log" not in existing:
        op.create_table(
            "username_change_log",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column("user_id", sa.String(length=36), nullable=False),
            sa.Column("old_username", sa.String(length=64), nullable=False),
            sa.Column("new_username", sa.String(length=64), nullable=False),
            sa.Column("changed_at", sa.DateTime(), nullable=True),
        )
        op.create_index("ix_username_change_log_user_id", "username_change_log", ["user_id"])


def downgrade() -> None:
    op.drop_table("username_change_log")
    op.drop_table("refresh_token_records")
