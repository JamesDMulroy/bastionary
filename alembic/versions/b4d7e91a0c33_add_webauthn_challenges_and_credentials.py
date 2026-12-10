"""add webauthn_challenges and webauthn_credentials tables

Creates two tables that previously existed only in the ORM models
(``services.webauthn_challenges``) but were never migrated for prod Postgres:

* ``webauthn_challenges`` — durable, single-use, TTL-expired passkey/FIDO2
  ceremony challenges. The WebAuthn service was rewired from a process-local
  in-memory dict to this DB store so registration/login ceremonies work under
  multi-worker gunicorn (a challenge created on worker A can be verified on
  worker B) and survive restarts (Audit: WebAuthn in-memory challenge loss).
* ``webauthn_credentials`` — persistent registered passkey/security-key
  credentials, likewise moved off the in-memory dict.

Both creates are guarded by an inspector check so the migration is safe on a DB
where create_all already built the table (dev), and chains to the current head.

Revision ID: b4d7e91a0c33
Revises: f1c9a3b7d204
Create Date: 2026-06-05 00:00:00.000000
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy import inspect


revision: str = "b4d7e91a0c33"
down_revision: Union[str, None] = "f1c9a3b7d204"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def _has_table(name: str) -> bool:
    bind = op.get_bind()
    return name in inspect(bind).get_table_names()


def upgrade() -> None:
    if not _has_table('webauthn_challenges'):
        op.create_table(
            'webauthn_challenges',
            sa.Column('id', sa.String(length=36), nullable=False),
            sa.Column('challenge_type', sa.String(length=16), nullable=False),
            sa.Column('challenge', sa.String(length=256), nullable=False),
            sa.Column('user_id', sa.String(length=36), nullable=False),
            sa.Column('user_name', sa.String(length=128), nullable=True),
            sa.Column('rp_id', sa.String(length=256), nullable=False),
            sa.Column('allowed_credentials', sa.JSON(), nullable=True),
            sa.Column('used', sa.Boolean(), nullable=True),
            sa.Column('created_at', sa.DateTime(), nullable=True),
            sa.Column('expires_at', sa.DateTime(), nullable=False),
            sa.PrimaryKeyConstraint('id'),
        )
        op.create_index('ix_webauthn_challenges_challenge_type', 'webauthn_challenges', ['challenge_type'])
        op.create_index('ix_webauthn_challenges_user_id', 'webauthn_challenges', ['user_id'])
    if not _has_table('webauthn_credentials'):
        op.create_table(
            'webauthn_credentials',
            sa.Column('id', sa.String(length=36), nullable=False),
            sa.Column('credential_id', sa.String(length=512), nullable=False),
            sa.Column('public_key', sa.String(length=2048), nullable=False),
            sa.Column('sign_count', sa.BigInteger(), nullable=True),
            sa.Column('user_id', sa.String(length=36), nullable=False),
            sa.Column('aaguid', sa.String(length=64), nullable=True),
            sa.Column('device_name', sa.String(length=128), nullable=True),
            sa.Column('created_at', sa.DateTime(), nullable=True),
            sa.PrimaryKeyConstraint('id'),
            sa.UniqueConstraint('credential_id'),
        )
        op.create_index('ix_webauthn_credentials_credential_id', 'webauthn_credentials', ['credential_id'], unique=True)
        op.create_index('ix_webauthn_credentials_user_id', 'webauthn_credentials', ['user_id'])


def downgrade() -> None:
    if _has_table('webauthn_credentials'):
        op.drop_table('webauthn_credentials')
    if _has_table('webauthn_challenges'):
        op.drop_table('webauthn_challenges')
