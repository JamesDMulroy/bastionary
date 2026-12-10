"""fix_role_assignments_string_ids

Revision ID: e2ad6cc3d3e2
Revises: 512173a8ca55
Create Date: 2026-04-10 02:43:39.650925

"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa


revision: str = 'e2ad6cc3d3e2'
down_revision: Union[str, None] = '512173a8ca55'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Change role_assignments.user_id and role_id from INTEGER to String(36)
    with op.batch_alter_table('role_assignments') as batch_op:
        batch_op.alter_column('user_id',
                               existing_type=sa.Integer(),
                               type_=sa.String(36),
                               existing_nullable=False)
        batch_op.alter_column('role_id',
                               existing_type=sa.Integer(),
                               type_=sa.String(36),
                               existing_nullable=False)


def downgrade() -> None:
    with op.batch_alter_table('role_assignments') as batch_op:
        batch_op.alter_column('role_id',
                               existing_type=sa.String(36),
                               type_=sa.Integer(),
                               existing_nullable=False)
        batch_op.alter_column('user_id',
                               existing_type=sa.String(36),
                               type_=sa.Integer(),
                               existing_nullable=False)
