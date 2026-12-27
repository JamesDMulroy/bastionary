"""The FGA engine migration upgrades the live fga_tuples shape and reverses cleanly.

Production's fga_tuples was built by create_all from the old FGATuple model:
no time bounds, three single-column indexes and the composite lookup index.
The migration must keep its rows, end with the same schema the engine's model
declares, and be safe to run twice.
"""
import importlib.util
from pathlib import Path

import pytest

sa = pytest.importorskip("sqlalchemy")
pytest.importorskip("alembic")

from alembic.migration import MigrationContext  # noqa: E402
from alembic.operations import Operations  # noqa: E402

_MIGRATION = (
    Path(__file__).resolve().parents[2]
    / "app" / "alembic" / "versions" / "a907fa0a2026_fga_engine_tables.py"
)

_OLD_SCHEMA = (
    "create table fga_tuples (id varchar(36) primary key, object_type varchar(128) not null,"
    " object_id varchar(256) not null, relation varchar(128) not null,"
    " subject_type varchar(128) not null, subject_id varchar(256) not null,"
    " subject_relation varchar(128), namespace varchar(128) not null,"
    " created_at datetime, created_by varchar(36))",
    "create index ix_fga_lookup on fga_tuples (namespace, object_type, object_id, relation,"
    " subject_type, subject_id)",
    "create index ix_fga_tuples_object_type on fga_tuples (object_type)",
    "create index ix_fga_tuples_object_id on fga_tuples (object_id)",
    "create index ix_fga_tuples_relation on fga_tuples (relation)",
    "insert into fga_tuples (id, object_type, object_id, relation, subject_type, subject_id,"
    " namespace) values ('t1', 'doc', 'readme', 'viewer', 'user', 'u1', 'default')",
)

_ENGINE_COLUMNS = {"starts_at", "expires_at", "metadata_json"}
_NEW_INDEXES = {"ix_fga_tuple_subject", "ix_fga_tuple_page", "uq_fga_tuple_direct"}
_OLD_INDEXES = {"ix_fga_tuples_object_type", "ix_fga_tuples_object_id", "ix_fga_tuples_relation"}


def _load():
    spec = importlib.util.spec_from_file_location("migration_a907", _MIGRATION)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _run(conn, fn):
    with Operations.context(MigrationContext.configure(conn)):
        fn()


def _shape(conn):
    insp = sa.inspect(conn)
    return (
        set(insp.get_table_names()),
        {c["name"] for c in insp.get_columns("fga_tuples")},
        {i["name"] for i in insp.get_indexes("fga_tuples")},
        {u["name"] for u in insp.get_unique_constraints("fga_tuples")},
    )


def test_upgrade_live_shape_twice_then_downgrade(tmp_path):
    migration = _load()
    engine = sa.create_engine(f"sqlite:///{tmp_path / 'old.db'}")
    try:
        with engine.begin() as conn:
            for statement in _OLD_SCHEMA:
                conn.execute(sa.text(statement))
            _run(conn, migration.upgrade)
            _run(conn, migration.upgrade)  # a second run changes nothing

            tables, cols, indexes, uniques = _shape(conn)
            assert {"fga_models", "fga_policies"} <= tables
            assert _ENGINE_COLUMNS <= cols
            assert _NEW_INDEXES | {"ix_fga_lookup"} <= indexes
            assert not _OLD_INDEXES & indexes
            assert "uq_fga_tuple" in uniques
            row = conn.execute(sa.text("select subject_id, expires_at from fga_tuples")).one()
            assert row.subject_id == "u1" and row.expires_at is None

            _run(conn, migration.downgrade)
            tables, cols, indexes, uniques = _shape(conn)
            assert not {"fga_models", "fga_policies"} & tables
            assert not _ENGINE_COLUMNS & cols
            assert _OLD_INDEXES <= indexes and not _NEW_INDEXES & indexes
            assert conn.execute(sa.text("select count(*) from fga_tuples")).scalar() == 1
    finally:
        engine.dispose()


def test_fresh_database_matches_the_engine_model(tmp_path):
    from authz_engine.persistence import RelationTuple, StoredModel, StoredPolicy

    migration = _load()
    migrated = sa.create_engine(f"sqlite:///{tmp_path / 'm.db'}")
    declared = sa.create_engine(f"sqlite:///{tmp_path / 'd.db'}")
    try:
        with migrated.begin() as conn:
            _run(conn, migration.upgrade)
            got = _shape(conn)
        with declared.begin() as conn:
            RelationTuple.metadata.create_all(
                conn, tables=[RelationTuple.__table__, StoredModel.__table__, StoredPolicy.__table__]
            )
            want = _shape(conn)
        assert got == want
    finally:
        migrated.dispose()
        declared.dispose()


def _insert(conn, tid, subject_id="u1", subject_relation=None):
    conn.execute(sa.text(
        "insert into fga_tuples (id, object_type, object_id, relation, subject_type,"
        " subject_id, subject_relation, namespace) values"
        " (:id, 'doc', 'readme', 'viewer', 'user', :sid, :srel, 'default')"
    ), {"id": tid, "sid": subject_id, "srel": subject_relation})


def test_upgrade_folds_duplicates_and_blocks_new_ones(tmp_path):
    migration = _load()
    engine = sa.create_engine(f"sqlite:///{tmp_path / 'dup.db'}")
    try:
        with engine.begin() as conn:
            conn.execute(sa.text(_OLD_SCHEMA[0]))
            for tid in ("d1", "d2"):          # duplicate direct tuple
                _insert(conn, tid)
            for tid in ("s1", "s2"):          # duplicate subject-set tuple
                _insert(conn, tid, "team1", "member")
            _insert(conn, "x1", "u2")         # distinct
            _run(conn, migration.upgrade)
            ids = sorted(r[0] for r in conn.execute(sa.text("select id from fga_tuples")))
            assert ids == ["d1", "s1", "x1"]
        with pytest.raises(sa.exc.IntegrityError):
            with engine.begin() as conn:
                _insert(conn, "d3")
    finally:
        engine.dispose()


def test_downgrade_drops_time_bounded_tuples(tmp_path):
    migration = _load()
    engine = sa.create_engine(f"sqlite:///{tmp_path / 'tb.db'}")
    try:
        with engine.begin() as conn:
            conn.execute(sa.text(_OLD_SCHEMA[0]))
            _run(conn, migration.upgrade)
            _insert(conn, "keep")
            _insert(conn, "temp", "u2")
            conn.execute(sa.text("update fga_tuples set expires_at = '2030-01-01' where id = 'temp'"))
            _run(conn, migration.downgrade)
            ids = [r[0] for r in conn.execute(sa.text("select id from fga_tuples"))]
            assert ids == ["keep"]  # an expiring grant must not become permanent
    finally:
        engine.dispose()
