"""add_missing_user_phone_metadata_columns

Revision ID: bbe912687aa5
Revises: 976fc379015f
Create Date: 2026-04-10 02:33:03.095165

"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa

revision: str = 'bbe912687aa5'
down_revision: Union[str, None] = '976fc379015f'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Add missing columns to users table
    with op.batch_alter_table('users') as batch_op:
        batch_op.add_column(sa.Column('phone_number', sa.String(length=32), nullable=True))
        batch_op.add_column(sa.Column('phone_verified', sa.Boolean(), nullable=False, server_default=sa.text('0')))
        batch_op.add_column(sa.Column('phone_verified_at', sa.DateTime(), nullable=True))
        batch_op.add_column(sa.Column('metadata_json', sa.JSON(), nullable=True))
        batch_op.create_index('ix_users_phone_number', ['phone_number'], unique=False)

    # Add missing columns to licenses table
    with op.batch_alter_table('licenses') as batch_op:
        batch_op.add_column(sa.Column('is_trial', sa.Boolean(), nullable=False, server_default=sa.text('0')))
        batch_op.add_column(sa.Column('trial_started_at', sa.DateTime(), nullable=True))
        batch_op.add_column(sa.Column('trial_ends_at', sa.DateTime(), nullable=True))
        batch_op.add_column(sa.Column('trial_extended_count', sa.Integer(), nullable=False, server_default=sa.text('0')))
        batch_op.add_column(sa.Column('paused_at', sa.DateTime(), nullable=True))
        batch_op.add_column(sa.Column('pause_reason', sa.String(length=255), nullable=True))
        batch_op.add_column(sa.Column('seats_used', sa.Integer(), nullable=False, server_default=sa.text('0')))
        batch_op.add_column(sa.Column('last_payment_failed_at', sa.DateTime(), nullable=True))
        batch_op.add_column(sa.Column('grace_ends_at', sa.DateTime(), nullable=True))


def downgrade() -> None:
    with op.batch_alter_table('licenses') as batch_op:
        batch_op.drop_column('grace_ends_at')
        batch_op.drop_column('last_payment_failed_at')
        batch_op.drop_column('seats_used')
        batch_op.drop_column('pause_reason')
        batch_op.drop_column('paused_at')
        batch_op.drop_column('trial_extended_count')
        batch_op.drop_column('trial_ends_at')
        batch_op.drop_column('trial_started_at')
        batch_op.drop_column('is_trial')

    with op.batch_alter_table('users') as batch_op:
        batch_op.drop_index('ix_users_phone_number')
        batch_op.drop_column('metadata_json')
        batch_op.drop_column('phone_verified_at')
        batch_op.drop_column('phone_verified')
        batch_op.drop_column('phone_number')
