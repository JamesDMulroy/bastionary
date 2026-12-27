"""list-objects, list-subjects, and contextual-tuple tests."""

import pytest
from authz_engine import AuthorizationEngine, InMemoryStore, parse_model
from authz_engine.types import Tuple

MODEL = """
model
  schema 1.1
type user
type group
  relations
    define member: [user, group#member]
type folder
  relations
    define viewer: [user, group#member]
type document
  relations
    define parent: [folder]
    define owner: [user]
    define editor: [user, group#member] or owner
    define viewer: [user, group#member] or editor or viewer from parent
    define banned: [user]
    define can_comment: viewer but not banned
"""


@pytest.fixture
def engine():
    return AuthorizationEngine(InMemoryStore())


async def _setup(engine):
    await engine.put_model(parse_model(MODEL))


# --- list-objects ("what can this subject access?") -------------------------

async def test_list_objects_basic(engine):
    await _setup(engine)
    await engine.write_tuple(object="document:a", relation="owner", subject="user:alice")
    await engine.write_tuple(object="document:b", relation="viewer", subject="user:alice")
    await engine.write_tuple(object="document:c", relation="owner", subject="user:bob")
    objs = await engine.list_objects(subject="user:alice", relation="viewer", object_type="document")
    assert objs == ["document:a", "document:b"]  # owner⊆viewer; c is bob's


async def test_list_objects_via_group_and_parent(engine):
    await _setup(engine)
    await engine.write_tuple(object="group:eng", relation="member", subject="user:carol")
    await engine.write_tuple(object="folder:root", relation="viewer", subject="group:eng#member")
    await engine.write_tuple(object="document:d", relation="parent", subject="folder:root")
    # carol sees document:d via folder:root viewer (group member) + viewer-from-parent
    objs = await engine.list_objects(subject="user:carol", relation="viewer", object_type="document")
    assert objs == ["document:d"]


async def test_list_objects_consistent_with_check(engine):
    await _setup(engine)
    await engine.write_tuple(object="document:x", relation="viewer", subject="user:dan")
    await engine.write_tuple(object="document:x", relation="banned", subject="user:dan")
    # dan is viewer but banned -> can_comment is false; list_objects(can_comment) excludes x
    assert await engine.list_objects(subject="user:dan", relation="can_comment", object_type="document") == []
    assert await engine.list_objects(subject="user:dan", relation="viewer", object_type="document") == ["document:x"]


async def test_list_objects_limit(engine):
    await _setup(engine)
    for i in range(5):
        await engine.write_tuple(object=f"document:n{i}", relation="owner", subject="user:e")
    objs = await engine.list_objects(subject="user:e", relation="viewer", object_type="document", limit=3)
    assert len(objs) == 3


# --- list-subjects ("who can access this?") ---------------------------------

async def test_list_subjects_recursive(engine):
    await _setup(engine)
    await engine.write_tuple(object="document:r", relation="owner", subject="user:olive")
    await engine.write_tuple(object="group:eng", relation="member", subject="user:pat")
    await engine.write_tuple(object="document:r", relation="viewer", subject="group:eng#member")
    subs = await engine.list_subjects(object="document:r", relation="viewer")
    # olive (owner⊆editor⊆viewer) + pat (group member)
    assert set(subs) == {"user:olive", "user:pat"}


async def test_list_subjects_nested_groups(engine):
    await _setup(engine)
    await engine.write_tuple(object="group:leads", relation="member", subject="user:quinn")
    await engine.write_tuple(object="group:eng", relation="member", subject="group:leads#member")
    await engine.write_tuple(object="document:s", relation="viewer", subject="group:eng#member")
    subs = await engine.list_subjects(object="document:s", relation="viewer")
    assert subs == ["user:quinn"]


async def test_list_subjects_exclusion(engine):
    await _setup(engine)
    await engine.write_tuple(object="document:t", relation="viewer", subject="user:rob")
    await engine.write_tuple(object="document:t", relation="viewer", subject="user:sue")
    await engine.write_tuple(object="document:t", relation="banned", subject="user:sue")
    subs = await engine.list_subjects(object="document:t", relation="can_comment")
    assert subs == ["user:rob"]  # sue is banned


async def test_list_subjects_type_filter(engine):
    await _setup(engine)
    await engine.write_tuple(object="document:u", relation="owner", subject="user:tina")
    subs = await engine.list_subjects(object="document:u", relation="viewer", subject_type="user")
    assert subs == ["user:tina"]


# --- contextual tuples (ephemeral, not persisted) ---------------------------

async def test_contextual_tuple_grants_for_one_check(engine):
    await _setup(engine)
    ctx = engine.parse_context_tuples([{"object": "document:v", "relation": "viewer", "subject": "user:val"}])
    d = await engine.check(subject="user:val", action="viewer", resource="document:v", context_tuples=ctx)
    assert d.allowed
    # not persisted: a plain check without the contextual tuple is denied
    d2 = await engine.check(subject="user:val", action="viewer", resource="document:v")
    assert not d2.allowed
    # and nothing was written to the store
    assert await engine.read_tuples(object_type="document", object_id="v") == []


async def test_contextual_tuple_in_list_objects(engine):
    await _setup(engine)
    await engine.write_tuple(object="group:eng", relation="member", subject="user:wes")
    ctx = engine.parse_context_tuples([{"object": "document:w", "relation": "viewer", "subject": "group:eng#member"}])
    objs = await engine.list_objects(subject="user:wes", relation="viewer", object_type="document", context_tuples=ctx)
    assert objs == ["document:w"]


async def test_contextual_tuple_overlay_is_read_only(engine):
    from authz_engine import OverlayStore
    overlay = OverlayStore(engine.store, [])
    with pytest.raises(RuntimeError):
        await overlay.write(Tuple("document", "x", "viewer", "user", "a", None, "default"))


# --- model assertions (model assertion tests) ----------------------------------------

async def test_run_assertions(engine):
    from authz_engine import run_assertions, summarize_assertions
    await _setup(engine)
    await engine.write_tuple(object="document:a", relation="owner", subject="user:alice")
    asserts = [
        {"subject": "user:alice", "action": "viewer", "resource": "document:a", "expect": True},
        {"subject": "user:bob", "action": "viewer", "resource": "document:a", "expect": False},
        {"subject": "user:bob", "action": "viewer", "resource": "document:a", "expect": True},  # WRONG
        {"subject": "user:ctx", "action": "viewer", "resource": "document:a", "expect": True,
         "context_tuples": [{"object": "document:a", "relation": "viewer", "subject": "user:ctx"}]},
    ]
    results = await run_assertions(engine, asserts)
    assert [r.passed for r in results] == [True, True, False, True]
    s = summarize_assertions(results)
    assert s["total"] == 4 and s["passed"] == 3 and s["failed"] == 1 and not s["ok"]
    assert s["failures"][0]["subject"] == "user:bob"


async def test_assertion_missing_field_raises(engine):
    from authz_engine import run_assertions
    from authz_engine.assertions import AssertionError_
    with pytest.raises(AssertionError_):
        await run_assertions(engine, [{"subject": "user:a", "action": "v"}])  # no resource/expect


async def test_list_objects_applies_abac_deny(engine):
    # list_objects must be consistent with check: an object that check() denies via
    # an ABAC deny policy must NOT appear in list_objects (it uses the full decision).
    await _setup(engine)
    await engine.write_tuple(object="document:p", relation="owner", subject="user:zed")
    await engine.write_tuple(object="document:q", relation="owner", subject="user:zed")
    await engine.put_policy({
        "id": "block-q", "effect": "deny", "resource": "document", "actions": ["viewer"],
        "condition": {"attr": "resource.id", "op": "eq", "value": "q"},
    })
    objs = await engine.list_objects(subject="user:zed", relation="viewer", object_type="document")
    assert objs == ["document:p"]  # q is denied by ABAC even though the relationship exists
    # and check agrees
    assert (await engine.check(subject="user:zed", action="viewer", resource="document:p")).allowed
    assert not (await engine.check(subject="user:zed", action="viewer", resource="document:q")).allowed


async def test_list_objects_scan_is_bounded(engine):
    # M-1 (DoS guard): list_objects evaluates at most max_scan candidates, so a
    # subject with no access can't trigger an unbounded scan of the namespace.
    await _setup(engine)
    for i in range(50):
        await engine.write_tuple(object=f"document:s{i}", relation="owner", subject="user:other")
    # max_scan=5 -> at most 5 candidates checked; no-access subject returns []
    objs = await engine.list_objects(subject="user:noaccess", relation="viewer",
                                     object_type="document", max_scan=5)
    assert objs == []
    # the accessible subject still finds objects within the scanned window
    some = await engine.list_objects(subject="user:other", relation="viewer",
                                     object_type="document", max_scan=5)
    assert 0 < len(some) <= 5


async def test_list_subjects_honors_engine_max_depth():
    # Regression: list_subjects must respect the engine's max_depth, the same way
    # check/explain do — a custom max_depth was previously ignored (hardcoded to
    # the default), so list_subjects could disclose a subject reachable only past
    # the depth bound that check() would deny.
    chain = """
model
  schema 1.1
type user
type folder
  relations
    define parent: [folder]
    define viewer: [user] or viewer from parent
"""
    eng = AuthorizationEngine(InMemoryStore(), max_depth=3)
    await eng.put_model(parse_model(chain))
    await eng.write_tuple(object="folder:f0", relation="viewer", subject="user:deep")
    for i in range(1, 9):
        await eng.write_tuple(object=f"folder:f{i}", relation="parent", subject=f"folder:f{i-1}")
    # user:deep is 8 hops from folder:f8 — beyond max_depth=3. check() denies it,
    # so list_subjects must NOT list it (consistency).
    assert not (await eng.check(subject="user:deep", action="viewer", resource="folder:f8")).allowed
    subjects = await eng.list_subjects(object="folder:f8", relation="viewer")
    assert "user:deep" not in subjects
    # within depth it IS listed
    near = await eng.list_subjects(object="folder:f2", relation="viewer")
    assert "user:deep" in near
