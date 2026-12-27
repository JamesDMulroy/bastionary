"""The licence-commerce migration adds what the model declares, twice safely, and reverses."""
import importlib.util
from pathlib import Path

import pytest

sa = pytest.importorskip("sqlalchemy")
pytest.importorskip("alembic")

from alembic.migration import MigrationContext  # noqa: E402
from alembic.operations import Operations  # noqa: E402

_MIGRATION = (
    Path(__file__).resolve().parents[2]
    / "app" / "alembic" / "versions" / "a911fa0a2026_license_commerce.py"
)
_NEW = {
    "tenant_id", "purchase_type", "payment_provider", "provider_customer_id",
    "provider_subscription_id", "provider_payment_id", "concurrent_limit",
    "last_payment_failed_at",
}
_INDEXED = {"tenant_id", "payment_provider", "provider_customer_id",
            "provider_subscription_id", "provider_payment_id"}


def _load():
    spec = importlib.util.spec_from_file_location("migration_a911", _MIGRATION)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _run(conn, fn):
    with Operations.context(MigrationContext.configure(conn)):
        fn()


def _shape(conn):
    insp = sa.inspect(conn)
    cols = {c["name"]: c["nullable"] for c in insp.get_columns("licenses")}
    idx = {i["name"]: tuple(i["column_names"]) for i in insp.get_indexes("licenses")}
    return cols, idx


def test_upgrade_twice_adds_columns_then_downgrade_removes_them(tmp_path):
    mig = _load()
    assert mig.down_revision == "a910fa0a2026"
    engine = sa.create_engine(f"sqlite:///{tmp_path / 'm.db'}")
    with engine.begin() as conn:
        conn.execute(sa.text("CREATE TABLE licenses (id VARCHAR(36) PRIMARY KEY, key VARCHAR(64))"))
        conn.execute(sa.text("INSERT INTO licenses (id, key) VALUES ('a', 'k')"))
        _run(conn, mig.upgrade)
        _run(conn, mig.upgrade)
        cols, idx = _shape(conn)
        assert _NEW <= set(cols)
        assert all(cols[c] for c in _NEW)
        for c in _INDEXED:
            assert idx.get(f"ix_licenses_{c}") == (c,)
        row = conn.execute(sa.text("SELECT purchase_type FROM licenses WHERE id='a'")).scalar()
        assert row == "one_time"
    with engine.begin() as conn:
        _run(conn, mig.downgrade)
        cols, idx = _shape(conn)
        assert not (_NEW & set(cols))
        assert {"id", "key"} <= set(cols)
        assert not any(n.startswith("ix_licenses_") for n in idx)


def test_model_declares_the_same_columns():
    from models.license import License

    table = License.__table__
    assert _NEW <= set(table.c.keys())
    assert all(table.c[c].nullable for c in _NEW)
    assert {c for c in _NEW if table.c[c].index} == _INDEXED
