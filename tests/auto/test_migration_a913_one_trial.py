"""The one-trial migration adds a partial unique index, twice safely, and reverses."""
import importlib.util
from pathlib import Path

import pytest

sa = pytest.importorskip("sqlalchemy")
pytest.importorskip("alembic")

from alembic.migration import MigrationContext  # noqa: E402
from alembic.operations import Operations  # noqa: E402

_MIGRATION = (
    Path(__file__).resolve().parents[2]
    / "app" / "alembic" / "versions" / "a913fa0a2026_one_trial_per_user.py"
)
_INDEX = "uq_licenses_one_trial"


def _load():
    spec = importlib.util.spec_from_file_location("migration_a913", _MIGRATION)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _run(conn, fn):
    with Operations.context(MigrationContext.configure(conn)):
        fn()


def _insert(conn, lid, trial):
    conn.execute(sa.text("INSERT INTO licenses (id, app_id, user_id, is_trial) VALUES (:i, 'a', 'u', :t)"),
                 {"i": lid, "t": trial})


def test_upgrade_twice_blocks_a_second_trial_then_downgrade_removes_it(tmp_path):
    mig = _load()
    assert mig.down_revision == "a911fa0a2026"
    engine = sa.create_engine(f"sqlite:///{tmp_path / 'm.db'}")
    with engine.begin() as conn:
        conn.execute(sa.text("CREATE TABLE licenses (id VARCHAR(36) PRIMARY KEY, app_id VARCHAR(36),"
                             " user_id VARCHAR(36), is_trial BOOLEAN)"))
        _run(conn, mig.upgrade)
        _run(conn, mig.upgrade)
        assert _INDEX in {i["name"] for i in sa.inspect(conn).get_indexes("licenses")}
        _insert(conn, "1", True)
        _insert(conn, "2", False)
        _insert(conn, "3", False)  # paid licences are not limited
    with pytest.raises(sa.exc.IntegrityError), engine.begin() as conn:
        _insert(conn, "4", True)
    with engine.begin() as conn:
        _run(conn, mig.downgrade)
        _run(conn, mig.downgrade)
        assert _INDEX not in {i["name"] for i in sa.inspect(conn).get_indexes("licenses")}
        _insert(conn, "4", True)


def test_model_declares_the_same_index():
    from models.license import License

    idx = {i.name: i for i in License.__table__.indexes}
    assert idx[_INDEX].unique
    assert [c.name for c in idx[_INDEX].columns] == ["app_id", "user_id"]
