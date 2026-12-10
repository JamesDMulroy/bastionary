"""No-op (superseded): composite index on users(org_id, email).

Revision ID: 20260521001
Revises: f3a8b9c2d1e0
Create Date: 2026-05-21 04:50:00.000000

NEUTRALIZED 2026-06-03. The original body created a UNIQUE index on
users(org_id, email), but `users` has no `org_id` column — it is not in
app/models/user.py and no migration creates it. Bastionary models employees
as GLOBAL identities (email is globally unique, see User.email unique=True);
a user's organization is linked via metadata_json.scim.org_id + enterprise
connections + UserRole/team associations, never an org_id column on users.
The original index reflected an abandoned per-org user-namespacing design the
codebase never adopted, so it could never run on a real (migration-built) DB:
`alembic upgrade head` failed on prod with `column "org_id" does not exist`,
and it only ever "passed" on dev via env.py's empty-database create_all+stamp
fast-path that skips migration SQL. No environment ever applied the index, so
making both directions no-ops is consistent everywhere. The revision id and
down_revision are kept intact so the migration DAG is unchanged.
"""
from alembic import op  # noqa: F401
import sqlalchemy as sa  # noqa: F401


# revision identifiers, used by Alembic.
revision = '20260521001'
down_revision = 'f3a8b9c2d1e0'
branch_labels = None
depends_on = None


def upgrade() -> None:
    """No-op: see module docstring (users has no org_id; index abandoned)."""
    pass


def downgrade() -> None:
    """No-op: nothing was ever created."""
    pass
