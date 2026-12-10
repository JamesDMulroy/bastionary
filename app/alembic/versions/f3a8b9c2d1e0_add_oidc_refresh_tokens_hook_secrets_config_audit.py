"""add oidc_refresh_tokens, hook_secrets, config_audit_log, new columns

Revision ID: f3a8b9c2d1e0
Revises: c1d4e8a92b01
Create Date: 2026-04-14 00:00:00.000000

"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa


revision: str = 'f3a8b9c2d1e0'
down_revision: Union[str, None] = 'c1d4e8a92b01'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def _column_exists(table: str, column: str) -> bool:
    conn = op.get_bind()
    result = conn.execute(
        sa.text(
            "SELECT 1 FROM information_schema.columns "
            "WHERE table_name=:t AND column_name=:c"
        ),
        {"t": table, "c": column},
    )
    return result.fetchone() is not None


def _table_exists(table: str) -> bool:
    conn = op.get_bind()
    result = conn.execute(
        sa.text(
            "SELECT 1 FROM information_schema.tables WHERE table_name=:t"
        ),
        {"t": table},
    )
    return result.fetchone() is not None


def upgrade() -> None:
    # ── oidc_refresh_tokens (may already exist) ───────────────────────────────
    if not _table_exists('oidc_refresh_tokens'):
        op.create_table(
            'oidc_refresh_tokens',
            sa.Column('id', sa.String(36), primary_key=True),
            sa.Column('token_hash', sa.String(64), nullable=False),
            sa.Column('client_id', sa.String(36), nullable=False),
            sa.Column('user_id', sa.String(36), nullable=False),
            sa.Column('scope', sa.String(512), nullable=True),
            sa.Column('family_id', sa.String(36), nullable=False),
            sa.Column('revoked', sa.Boolean, nullable=False, server_default='0'),
            sa.Column('expires_at', sa.DateTime, nullable=True),
            sa.Column('created_at', sa.DateTime, nullable=True),
        )
        op.create_index('ix_oidc_refresh_tokens_token_hash', 'oidc_refresh_tokens', ['token_hash'], unique=True)
        op.create_index('ix_oidc_refresh_tokens_family_id', 'oidc_refresh_tokens', ['family_id'])
        op.create_index('ix_oidc_refresh_tokens_user_id', 'oidc_refresh_tokens', ['user_id'])

    # ── hook_secrets (may already exist) ─────────────────────────────────────
    if not _table_exists('hook_secrets'):
        op.create_table(
            'hook_secrets',
            sa.Column('id', sa.String(36), primary_key=True),
            sa.Column('hook_id', sa.String(36),
                      sa.ForeignKey('auth_hooks.id', ondelete='CASCADE'), nullable=False),
            sa.Column('key', sa.String(128), nullable=False),
            sa.Column('encrypted_value', sa.Text, nullable=False),
            sa.Column('created_at', sa.DateTime, nullable=True),
        )
        op.create_index('ix_hook_secrets_hook_id', 'hook_secrets', ['hook_id'])

    # ── config_audit_log ──────────────────────────────────────────────────────
    if not _table_exists('config_audit_log'):
        op.create_table(
            'config_audit_log',
            sa.Column('id', sa.String(36), primary_key=True),
            sa.Column('user_id', sa.String(36), nullable=True),
            sa.Column('command', sa.String(128), nullable=False),
            sa.Column('key', sa.String(256), nullable=True),
            sa.Column('before_value', sa.Text, nullable=True),
            sa.Column('after_value', sa.Text, nullable=True),
            sa.Column('ip_address', sa.String(64), nullable=True),
            sa.Column('user_agent', sa.String(512), nullable=True),
            sa.Column('created_at', sa.DateTime, nullable=True),
        )
        op.create_index('ix_config_audit_log_user_id', 'config_audit_log', ['user_id'])
        op.create_index('ix_config_audit_log_created_at', 'config_audit_log', ['created_at'])

    # ── oidc_clients new columns ──────────────────────────────────────────────
    with op.batch_alter_table('oidc_clients') as batch_op:
        if not _column_exists('oidc_clients', 'id_token_signing_alg'):
            batch_op.add_column(sa.Column('id_token_signing_alg', sa.String(16), nullable=True))
        if not _column_exists('oidc_clients', 'custom_claims'):
            batch_op.add_column(sa.Column('custom_claims', sa.JSON, nullable=True))
        if not _column_exists('oidc_clients', 'require_consent'):
            batch_op.add_column(sa.Column('require_consent', sa.Boolean, nullable=False, server_default='0'))

    # ── audit_log integrity_hash ──────────────────────────────────────────────
    if not _column_exists('audit_log', 'integrity_hash'):
        with op.batch_alter_table('audit_log') as batch_op:
            batch_op.add_column(sa.Column('integrity_hash', sa.String(64), nullable=True))


def downgrade() -> None:
    if _column_exists('audit_log', 'integrity_hash'):
        with op.batch_alter_table('audit_log') as batch_op:
            batch_op.drop_column('integrity_hash')

    with op.batch_alter_table('oidc_clients') as batch_op:
        for col in ('require_consent', 'custom_claims', 'id_token_signing_alg'):
            if _column_exists('oidc_clients', col):
                batch_op.drop_column(col)

    if _table_exists('config_audit_log'):
        op.drop_index('ix_config_audit_log_created_at', table_name='config_audit_log')
        op.drop_index('ix_config_audit_log_user_id', table_name='config_audit_log')
        op.drop_table('config_audit_log')

    if _table_exists('hook_secrets'):
        op.drop_index('ix_hook_secrets_hook_id', table_name='hook_secrets')
        op.drop_table('hook_secrets')

    if _table_exists('oidc_refresh_tokens'):
        op.drop_index('ix_oidc_refresh_tokens_user_id', table_name='oidc_refresh_tokens')
        op.drop_index('ix_oidc_refresh_tokens_family_id', table_name='oidc_refresh_tokens')
        op.drop_index('ix_oidc_refresh_tokens_token_hash', table_name='oidc_refresh_tokens')
        op.drop_table('oidc_refresh_tokens')
