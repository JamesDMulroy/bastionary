"""OIDC clients record how they authenticate; "none" marks a public PKCE client."""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy import inspect


revision: str = "a914fa0a2026"
down_revision: Union[str, None] = "a912fa0a2026"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def _columns() -> set[str]:
    return {c["name"] for c in inspect(op.get_bind()).get_columns("oidc_clients")}


def upgrade() -> None:
    if "token_endpoint_auth_method" not in _columns():
        op.add_column(
            "oidc_clients",
            sa.Column(
                "token_endpoint_auth_method",
                sa.String(32),
                nullable=False,
                server_default="client_secret_post",
            ),
        )


def downgrade() -> None:
    if "token_endpoint_auth_method" in _columns():
        with op.batch_alter_table("oidc_clients") as batch:
            batch.drop_column("token_endpoint_auth_method")
