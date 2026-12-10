"""encrypt mfa secrets at rest: widen secret cols + hash recovery codes

Encrypts TOTP seeds at rest (Fernet ciphertext is longer than the old
String(64), so widen mfa_devices.secret and users.mfa_secret to String(255))
and replaces the plaintext mfa_recovery_codes.code with a sha256 code_hash
(backfilled with the same normalization verify_recovery_code uses:
strip().upper()).

NOTE: these tables are create_all-driven; on a FRESH database create_all
already builds the new schema, so this migration only matters for databases
that pre-date the change (dev bastion.db, existing prod). It ALTERs in place.

Revision ID: b7e1c9a4d2f8
Revises: 5f8d451b5894
Create Date: 2026-06-09

"""
from typing import Sequence, Union
import hashlib

from alembic import op
import sqlalchemy as sa


revision: str = 'b7e1c9a4d2f8'
down_revision: Union[str, None] = '5f8d451b5894'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Widen TOTP-seed columns to hold Fernet ciphertext (was String(64)).
    with op.batch_alter_table('mfa_devices') as b:
        b.alter_column('secret', type_=sa.String(255))
    with op.batch_alter_table('users') as b:
        b.alter_column('mfa_secret', type_=sa.String(255))

    # Add the hash column (nullable for backfill), then backfill from plaintext.
    with op.batch_alter_table('mfa_recovery_codes') as b:
        b.add_column(sa.Column('code_hash', sa.String(64), nullable=True))

    conn = op.get_bind()
    rows = conn.execute(sa.text("SELECT id, code FROM mfa_recovery_codes")).fetchall()
    for row in rows:
        code = row[1]
        if code is None:
            continue
        digest = hashlib.sha256(code.strip().upper().encode()).hexdigest()
        conn.execute(
            sa.text("UPDATE mfa_recovery_codes SET code_hash = :h WHERE id = :id"),
            {"h": digest, "id": row[0]},
        )

    # Index the hash (matches the model's index=True name) and drop plaintext.
    with op.batch_alter_table('mfa_recovery_codes') as b:
        b.create_index('ix_mfa_recovery_codes_code_hash', ['code_hash'])
        b.drop_column('code')


def downgrade() -> None:
    # Plaintext codes cannot be recovered from the hash; re-add an empty column.
    # (Recovery codes are regenerable, so this is acceptable.)
    with op.batch_alter_table('mfa_recovery_codes') as b:
        b.add_column(sa.Column('code', sa.String(20), nullable=True))
        b.drop_index('ix_mfa_recovery_codes_code_hash')
        b.drop_column('code_hash')
    with op.batch_alter_table('users') as b:
        b.alter_column('mfa_secret', type_=sa.String(64))
    with op.batch_alter_table('mfa_devices') as b:
        b.alter_column('secret', type_=sa.String(64))
