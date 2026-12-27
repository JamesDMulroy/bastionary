"""Keep tables store tenant files, sync deltas, cursors, and search documents."""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy import inspect


revision: str = "a912fa0a2026"
down_revision: Union[str, None] = "a913fa0a2026"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    existing = set(inspect(op.get_bind()).get_table_names())

    if "keep_objects" not in existing:
        op.create_table(
            "keep_objects",
            sa.Column("id", sa.String(36), primary_key=True),
            sa.Column("tenant_id", sa.String(36), nullable=False),
            sa.Column("bucket", sa.String(63), nullable=False),
            sa.Column("key", sa.String(512), nullable=False),
            sa.Column("size_bytes", sa.Integer(), nullable=False, server_default=sa.text("0")),
            sa.Column("content_type", sa.String(255), nullable=False, server_default=sa.text("'application/octet-stream'")),
            sa.Column("sha256", sa.String(64), nullable=False),
            sa.Column("storage_path", sa.String(128), nullable=False),
            sa.Column("created_by", sa.String(36), nullable=True),
            sa.Column("created_at", sa.DateTime(), server_default=sa.func.now(), nullable=False),
            sa.Column("updated_at", sa.DateTime(), server_default=sa.func.now(), nullable=False),
            sa.UniqueConstraint("tenant_id", "bucket", "key", name="uq_keep_objects_tenant_bucket_key"),
        )
        op.create_index("ix_keep_objects_tenant_id", "keep_objects", ["tenant_id"])

    if "keep_sync_deltas" not in existing:
        op.create_table(
            "keep_sync_deltas",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("tenant_id", sa.String(36), nullable=False),
            sa.Column("app_name", sa.String(63), nullable=False),
            sa.Column("entity_id", sa.String(255), nullable=False),
            sa.Column("op", sa.String(16), nullable=False),
            sa.Column("payload", sa.JSON(), nullable=True),
            sa.Column("payload_bytes", sa.Integer(), nullable=False, server_default=sa.text("0")),
            sa.Column("client_id", sa.String(128), nullable=False),
            sa.Column("client_delta_id", sa.String(128), nullable=False),
            sa.Column("client_ts", sa.DateTime(timezone=True), nullable=False),
            sa.Column("server_ts", sa.DateTime(), server_default=sa.func.now(), nullable=False),
            sa.Column("superseded", sa.Boolean(), nullable=False, server_default=sa.text("0")),
            sa.Index("ix_keep_sync_deltas_tenant_app_id", "tenant_id", "app_name", "id"),
            sa.Index("ix_keep_sync_deltas_entity", "tenant_id", "app_name", "entity_id"),
            sa.UniqueConstraint("tenant_id", "app_name", "client_id", "client_delta_id", name="uq_keep_sync_deltas_idem"),
        )

    if "keep_sync_cursors" not in existing:
        op.create_table(
            "keep_sync_cursors",
            sa.Column("tenant_id", sa.String(36), primary_key=True),
            sa.Column("app_name", sa.String(63), primary_key=True),
            sa.Column("client_id", sa.String(128), primary_key=True),
            sa.Column("cursor", sa.Integer(), nullable=False, server_default=sa.text("0")),
            sa.Column("updated_at", sa.DateTime(), server_default=sa.func.now(), nullable=False),
        )

    if "keep_search_docs" not in existing:
        op.create_table(
            "keep_search_docs",
            sa.Column("tenant_id", sa.String(36), primary_key=True),
            sa.Column("app_name", sa.String(63), primary_key=True),
            sa.Column("doc_id", sa.String(255), primary_key=True),
            sa.Column("body", sa.JSON(), nullable=False),
            sa.Column("text", sa.Text(), nullable=False),
            sa.Column("size_bytes", sa.Integer(), nullable=False, server_default=sa.text("0")),
            sa.Column("updated_at", sa.DateTime(), server_default=sa.func.now(), nullable=False),
        )


def downgrade() -> None:
    for table in ("keep_search_docs", "keep_sync_cursors", "keep_sync_deltas", "keep_objects"):
        if table in set(inspect(op.get_bind()).get_table_names()):
            op.drop_table(table)
