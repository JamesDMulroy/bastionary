"""drop the licensing, product, download and payment tables

Revision ID: a916fa0a2026
Revises: a915fa0a2026

Bastionary is free and open source and no longer sells or licenses anything,
so the tables behind licences, products, downloads, entitlements, launch
offers and payment webhooks go, with the feedback.license_id column. Each
drop is skipped when the table or column is already absent. The data is not
recoverable by a downgrade.
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "a916fa0a2026"
down_revision: Union[str, None] = "a915fa0a2026"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

# Children before parents, so foreign keys never block a drop.
TABLES = (
    "download_link_nonces",
    "download_entitlements",
    "downloads",
    "license_machines",
    "user_entitlement_overrides",
    "entitlements",
    "launch_offer_claims",
    "licenses",
    "processed_webhook_events",
    "products",
)


def upgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    existing = set(inspector.get_table_names())
    cascade = " CASCADE" if bind.dialect.name == "postgresql" else ""
    for table in TABLES:
        if table in existing:
            op.execute(sa.text(f'DROP TABLE IF EXISTS "{table}"{cascade}'))

    if "feedback" in existing:
        columns = {c["name"] for c in inspector.get_columns("feedback")}
        if "license_id" in columns:
            indexes = {i["name"] for i in inspector.get_indexes("feedback")}
            if "ix_feedback_license_id" in indexes:
                op.drop_index("ix_feedback_license_id", table_name="feedback")
            with op.batch_alter_table("feedback") as batch:
                batch.drop_column("license_id")


def downgrade() -> None:
    # The billing code is gone; recreating empty tables would serve nothing.
    pass
