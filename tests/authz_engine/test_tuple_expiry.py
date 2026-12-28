"""Tuple expiration / time-bounding (F47) — engine-level, InMemoryStore + a fake clock.

A tuple is VISIBLE only when (starts_at IS NULL OR starts_at <= now) AND
(expires_at IS NULL OR expires_at > now). Expiry is a STORAGE concern filtered at
read time — it is NEVER part of the frozen ``Tuple`` identity, so re-writing the same
(object,relation,subject) with a new bound updates in place and the graph evaluator's
dedupe/visited is unaffected. NULL/NULL = today's always-active behavior (legacy).
"""
from datetime import datetime, timedelta

import pytest
from authz_engine import AuthorizationEngine, InMemoryStore, parse_model

MODEL = """model
  schema 1.1
type user
type document
  relations
    define viewer: [user]
"""

T0 = datetime(2026, 1, 1, 12, 0, 0)


def _engine_with_clock():
    """An engine whose store reads time from a mutable holder we can advance."""
    holder = {"now": T0}
    store = InMemoryStore(clock=lambda: holder["now"])
    engine = AuthorizationEngine(store)
    return engine, store, holder


async def _setup_model(engine):
    await engine.store.put_model("default", parse_model(MODEL))


@pytest.mark.asyncio
async def test_null_bounds_is_legacy_always_active():
    engine, _store, holder = _engine_with_clock()
    await _setup_model(engine)
    await engine.write_tuple(object="document:a", relation="viewer", subject="user:anne")
    # NULL/NULL → active now and far in the future.
    assert (await engine.check(subject="user:anne", action="viewer", resource="document:a")).allowed
    holder["now"] = T0 + timedelta(days=3650)
    assert (await engine.check(subject="user:anne", action="viewer", resource="document:a")).allowed


@pytest.mark.asyncio
async def test_expires_at_hides_after_expiry():
    engine, _store, holder = _engine_with_clock()
    await _setup_model(engine)
    await engine.write_tuple(
        object="document:a", relation="viewer", subject="user:anne",
        expires_at=T0 + timedelta(hours=1),
    )
    # Before expiry: allowed.
    assert (await engine.check(subject="user:anne", action="viewer", resource="document:a")).allowed
    # At/after expiry: the lazy filter hides it (expires_at > now is false at ==).
    holder["now"] = T0 + timedelta(hours=1)
    assert not (await engine.check(subject="user:anne", action="viewer", resource="document:a")).allowed
    holder["now"] = T0 + timedelta(hours=2)
    assert not (await engine.check(subject="user:anne", action="viewer", resource="document:a")).allowed


@pytest.mark.asyncio
async def test_starts_at_not_yet_active_then_becomes_active():
    engine, _store, holder = _engine_with_clock()
    await _setup_model(engine)
    await engine.write_tuple(
        object="document:a", relation="viewer", subject="user:anne",
        starts_at=T0 + timedelta(hours=1),
    )
    # Before its start: not yet active.
    assert not (await engine.check(subject="user:anne", action="viewer", resource="document:a")).allowed
    # At/after start: active.
    holder["now"] = T0 + timedelta(hours=1)
    assert (await engine.check(subject="user:anne", action="viewer", resource="document:a")).allowed


@pytest.mark.asyncio
async def test_expiry_excluded_from_identity_rewrite_updates_in_place():
    engine, store, holder = _engine_with_clock()
    await _setup_model(engine)
    # Write with a short expiry, then re-write the SAME triple with a longer one.
    await engine.write_tuple(
        object="document:a", relation="viewer", subject="user:anne",
        expires_at=T0 + timedelta(hours=1),
    )
    await engine.write_tuple(
        object="document:a", relation="viewer", subject="user:anne",
        expires_at=T0 + timedelta(hours=10),
    )
    # Exactly ONE stored tuple (identity unchanged — no duplicate), and the bound was
    # updated to the longer expiry.
    assert len(store._tuples) == 1
    holder["now"] = T0 + timedelta(hours=2)
    assert (await engine.check(subject="user:anne", action="viewer", resource="document:a")).allowed


@pytest.mark.asyncio
async def test_list_objects_and_subjects_respect_expiry():
    engine, _store, holder = _engine_with_clock()
    await _setup_model(engine)
    await engine.write_tuple(object="document:live", relation="viewer", subject="user:anne")
    await engine.write_tuple(
        object="document:dead", relation="viewer", subject="user:anne",
        expires_at=T0 + timedelta(hours=1),
    )
    holder["now"] = T0 + timedelta(hours=2)  # document:dead is expired
    objs = await engine.list_objects(subject="user:anne", relation="viewer", object_type="document")
    assert "document:live" in objs
    assert "document:dead" not in objs
    subs = await engine.list_subjects(object="document:dead", relation="viewer")
    assert subs == []  # the only grant expired
