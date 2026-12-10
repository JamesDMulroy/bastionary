"""fix_consent_types_and_user_consents_schema

Revision ID: 512173a8ca55
Revises: bbe912687aa5
Create Date: 2026-04-10 02:42:53.404555

"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa


revision: str = '512173a8ca55'
down_revision: Union[str, None] = 'bbe912687aa5'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Rename consent_types.code -> consent_types.key
    with op.batch_alter_table('consent_types') as batch_op:
        batch_op.alter_column('code', new_column_name='key', existing_type=sa.String(64))

    # Add missing columns to user_consents: version_at_grant, withdrawn_at
    # and rename 'granted' -> fix schema to match model
    with op.batch_alter_table('user_consents') as batch_op:
        # Add missing columns
        batch_op.add_column(sa.Column('version_at_grant', sa.Integer(), nullable=False, server_default=sa.text('1')))
        batch_op.add_column(sa.Column('withdrawn_at', sa.DateTime(), nullable=True))
        # granted_at is already present; just ensure it's non-nullable
        batch_op.alter_column('granted_at', existing_type=sa.DateTime(), nullable=False,
                               existing_server_default=None)


def downgrade() -> None:
    with op.batch_alter_table('user_consents') as batch_op:
        batch_op.drop_column('withdrawn_at')
        batch_op.drop_column('version_at_grant')

    with op.batch_alter_table('consent_types') as batch_op:
        batch_op.alter_column('key', new_column_name='code', existing_type=sa.String(64))
