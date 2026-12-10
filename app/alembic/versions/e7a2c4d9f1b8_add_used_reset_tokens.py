"""add used_reset_tokens

Creates the single-use password-reset token ledger on prod Postgres. The model
(UsedResetToken) is registered in the models package, but prod skips create_all
(schema is Alembic-owned), so without this migration reset_password() failed
with "no such table: used_reset_tokens" (Audit B5).

Revision ID: e7a2c4d9f1b8
Revises: d4f9b7c2a601
Create Date: 2026-06-04 00:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "e7a2c4d9f1b8"
down_revision: Union[str, None] = "d4f9b7c2a601"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "used_reset_tokens",
        sa.Column("jti", sa.String(length=255), nullable=False),
        sa.Column("expires_epoch", sa.Float(), nullable=False),
        sa.Column("used_at", sa.DateTime(), server_default=sa.func.now(), nullable=False),
        sa.PrimaryKeyConstraint("jti"),
    )


def downgrade() -> None:
    op.drop_table("used_reset_tokens")
