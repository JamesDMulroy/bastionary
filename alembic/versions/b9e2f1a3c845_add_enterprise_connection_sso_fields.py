"""add enterprise_connections sso/scim fields

Revision ID: b9e2f1a3c845
Revises: 4d2b8f7e9c10
Create Date: 2026-05-13 00:00:00.000000
"""

from alembic import op
import sqlalchemy as sa


revision = "b9e2f1a3c845"
down_revision = "4d2b8f7e9c10"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("enterprise_connections", sa.Column("provider_key", sa.String(length=64), nullable=True))
    op.add_column("enterprise_connections", sa.Column("domains_json", sa.JSON(), nullable=True, server_default=sa.text("'[]'")))
    op.add_column("enterprise_connections", sa.Column("sso_enabled", sa.Boolean(), nullable=False, server_default=sa.text("true")))
    op.add_column("enterprise_connections", sa.Column("scim_enabled", sa.Boolean(), nullable=False, server_default=sa.text("false")))
    op.add_column("enterprise_connections", sa.Column("scim_token_hash", sa.String(length=64), nullable=True))
    op.add_column("enterprise_connections", sa.Column("scim_last_rotated_at", sa.DateTime(), nullable=True))
    op.add_column("enterprise_connections", sa.Column("updated_at", sa.DateTime(), nullable=True, server_default=sa.text("now()")))
    op.alter_column("enterprise_connections", "config_json", type_=sa.JSON(), postgresql_using="config_json::json")
    op.create_index("ix_enterprise_connections_provider_key", "enterprise_connections", ["provider_key"], unique=False)
    op.create_index("ix_enterprise_connections_scim_token_hash", "enterprise_connections", ["scim_token_hash"], unique=False)


def downgrade() -> None:
    op.drop_index("ix_enterprise_connections_scim_token_hash", table_name="enterprise_connections")
    op.drop_index("ix_enterprise_connections_provider_key", table_name="enterprise_connections")
    op.alter_column("enterprise_connections", "config_json", type_=sa.Text(), postgresql_using="config_json::text")
    op.drop_column("enterprise_connections", "updated_at")
    op.drop_column("enterprise_connections", "scim_last_rotated_at")
    op.drop_column("enterprise_connections", "scim_token_hash")
    op.drop_column("enterprise_connections", "scim_enabled")
    op.drop_column("enterprise_connections", "sso_enabled")
    op.drop_column("enterprise_connections", "domains_json")
    op.drop_column("enterprise_connections", "provider_key")
