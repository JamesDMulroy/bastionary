"""The Keep migration is idempotent and matches the declared models."""

import importlib.util
from pathlib import Path

import pytest

sa = pytest.importorskip("sqlalchemy")
pytest.importorskip("alembic")

from alembic.migration import MigrationContext  # noqa: E402
from alembic.operations import Operations  # noqa: E402


_MIGRATION = (
    Path(__file__).resolve().parents[2]
    / "app" / "alembic" / "versions" / "a912fa0a2026_keep_tables.py"
)
_TABLES = {"keep_objects", "keep_sync_deltas", "keep_sync_cursors", "keep_search_docs"}


def _load():
    spec = importlib.util.spec_from_file_location("migration_a912", _MIGRATION)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _run(conn, fn):
    with Operations.context(MigrationContext.configure(conn)):
        fn()


def test_upgrade_twice_creates_keep_tables_and_downgrade_removes_them():
    mig = _load()
    assert mig.down_revision == "a913fa0a2026"
    engine = sa.create_engine("sqlite://")
    with engine.begin() as conn:
        _run(conn, mig.upgrade)
        _run(conn, mig.upgrade)
        insp = sa.inspect(conn)
        assert _TABLES <= set(insp.get_table_names())
        assert {c["name"] for c in insp.get_columns("keep_objects")} == {
            "id", "tenant_id", "bucket", "key", "size_bytes", "content_type",
            "sha256", "storage_path", "created_by", "created_at", "updated_at",
        }
        assert {c["name"] for c in insp.get_columns("keep_sync_deltas")} == {
            "id", "tenant_id", "app_name", "entity_id", "op", "payload", "payload_bytes",
            "client_id", "client_delta_id", "client_ts", "server_ts", "superseded",
        }
        assert {c["name"] for c in insp.get_columns("keep_sync_cursors")} == {
            "tenant_id", "app_name", "client_id", "cursor", "updated_at",
        }
        assert {c["name"] for c in insp.get_columns("keep_search_docs")} == {
            "tenant_id", "app_name", "doc_id", "body", "text", "size_bytes", "updated_at",
        }
        assert {c["name"] for c in insp.get_unique_constraints("keep_objects")} == {
            "uq_keep_objects_tenant_bucket_key",
        }
        assert {c["name"] for c in insp.get_unique_constraints("keep_sync_deltas")} == {
            "uq_keep_sync_deltas_idem",
        }
        with pytest.raises(sa.exc.IntegrityError):
            conn.execute(sa.text(
                "INSERT INTO keep_objects "
                "(id, tenant_id, bucket, key, size_bytes, content_type, sha256, storage_path) "
                "VALUES ('1', 't', 'b', 'k', 0, 'application/octet-stream', 's', 'p')"
            ))
            conn.execute(sa.text(
                "INSERT INTO keep_objects "
                "(id, tenant_id, bucket, key, size_bytes, content_type, sha256, storage_path) "
                "VALUES ('2', 't', 'b', 'k', 0, 'application/octet-stream', 's', 'p')"
            ))
    with engine.begin() as conn:
        _run(conn, mig.downgrade)
        assert not (_TABLES & set(sa.inspect(conn).get_table_names()))


def test_base_create_all_declares_keep_tables():
    from database import Base
    import models.keep  # noqa: F401

    engine = sa.create_engine("sqlite://")
    Base.metadata.create_all(engine)
    assert _TABLES <= set(sa.inspect(engine).get_table_names())
    indexes = {index["name"] for index in sa.inspect(engine).get_indexes("keep_sync_deltas")}
    assert {
        "ix_keep_sync_deltas_tenant_app_id",
        "ix_keep_sync_deltas_entity",
    } <= indexes
