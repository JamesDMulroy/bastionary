"""add_per_product_license_key_prefix

Revision ID: c80fdfd6f055
Revises: c7e1a2f4b9d0
Create Date: 2026-06-09 04:41:50.575246

"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'c80fdfd6f055'
down_revision: Union[str, None] = 'c7e1a2f4b9d0'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Per-product license-key prefix (NXT-28). Nullable → existing rows fall back
    # to the global BASTION_LICENSE_KEY_PREFIX.
    with op.batch_alter_table("products") as batch_op:
        batch_op.add_column(sa.Column("license_key_prefix", sa.String(length=16), nullable=True))


def downgrade() -> None:
    with op.batch_alter_table("products") as batch_op:
        batch_op.drop_column("license_key_prefix")
