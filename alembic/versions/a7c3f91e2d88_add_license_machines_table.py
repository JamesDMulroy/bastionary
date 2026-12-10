"""add_license_machines_table

Revision ID: a7c3f91e2d88
Revises: e2ad6cc3d3e2
Create Date: 2026-04-10 04:00:00.000000

"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa


revision: str = 'a7c3f91e2d88'
down_revision: Union[str, None] = 'e2ad6cc3d3e2'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        'license_machines',
        sa.Column('id', sa.String(36), primary_key=True),
        sa.Column('license_id', sa.String(36), sa.ForeignKey('licenses.id', ondelete='CASCADE'), nullable=False, index=True),
        sa.Column('machine_fingerprint', sa.String(255), nullable=False, index=True),
        sa.Column('label', sa.String(128), nullable=True),
        sa.Column('activated_at', sa.DateTime(), server_default=sa.func.now(), nullable=False),
        sa.Column('deactivated_at', sa.DateTime(), nullable=True),
        sa.Column('is_active', sa.Boolean(), default=True, nullable=False),
    )


def downgrade() -> None:
    op.drop_table('license_machines')
