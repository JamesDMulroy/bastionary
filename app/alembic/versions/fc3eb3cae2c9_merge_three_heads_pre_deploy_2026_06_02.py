"""merge three heads pre-deploy 2026-06-02

Revision ID: fc3eb3cae2c9
Revises: 20260521001, a9b3c7d2e1f0, b9e2f1a3c845
Create Date: 2026-06-02 03:28:12.786730

"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'fc3eb3cae2c9'
down_revision: Union[str, None] = ('20260521001', 'a9b3c7d2e1f0', 'b9e2f1a3c845')
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    pass


def downgrade() -> None:
    pass
