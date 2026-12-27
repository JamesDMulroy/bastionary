"""Adversarial / edge-case tests — try to force an unsound allow or a leak.

These exist to catch privilege-escalation regressions: the single worst failure
class for an authorization engine. Every test asserts the SAFE outcome.
"""

import pytest
from authz_engine import AuthorizationEngine, InMemoryStore, parse_model
from authz_engine.engine import _split

MODEL = """
model
  schema 1.1
type user
type group
  relations
    define member: [user, group#member]
type document
  relations
    define owner: [user]
    define viewer: [user, group#member] or owner
"""


@pytest.fixture
def engine():
    return AuthorizationEngine(InMemoryStore())


async def _m(engine):
    await engine.put_model(parse_model(MODEL))


async def test_userset_string_in_query_subject_does_not_spoof(engine):
    await _m(engine)
    # A real userset tuple: group members can view
    await engine.write_tuple(object="group:eng", relation="member", subject="user:real")
    await engine.write_tuple(object="document:x", relation="viewer", subject="group:eng#member")
    # An attacker passes a subject that LOOKS like a userset ref. It must be
    # treated as an opaque id, never expanded as a userset.
    d = await engine.check(subject="user:eng#member", action="viewer", resource="document:x")
    assert not d.allowed
    d2 = await engine.check(subject="group:eng#member", action="viewer", resource="document:x")
    assert not d2.allowed


async def test_wildcard_ids_are_literal_not_match_all(engine):
    await _m(engine)
    await engine.write_tuple(object="document:x", relation="owner", subject="user:alice")
    # '*' must be a literal id, never a match-all
    assert not (await engine.check(subject="user:*", action="owner", resource="document:x")).allowed
    assert not (await engine.check(subject="user:alice", action="owner", resource="document:*")).allowed


async def test_empty_component_refs_raise_not_allow(engine):
    await _m(engine)
    # A ref with an empty type or empty id is malformed and must raise — never
    # be silently coerced into something that could match.
    for bad in ["", "user", ":id", "user:", "::", ":"]:
        with pytest.raises(ValueError):
            _split(bad, "subject")
    # via the engine API too
    with pytest.raises(ValueError):
        await engine.check(subject="user", action="viewer", resource="document:x")


async def test_weird_but_nonempty_id_is_opaque_literal(engine):
    await _m(engine)
    # "user::" -> type "user", id ":" — a valid opaque id, treated literally,
    # matching nothing it wasn't explicitly granted.
    await engine.write_tuple(object="document:x", relation="owner", subject="user::")
    assert (await engine.check(subject="user::", action="owner", resource="document:x")).allowed
    assert not (await engine.check(subject="user:other", action="owner", resource="document:x")).allowed


async def test_ids_with_colons_are_preserved(engine):
    await _m(engine)
    # An id may legitimately contain ':' (e.g. a URN). Split only on the first ':'.
    await engine.write_tuple(object="document:urn:isbn:123", relation="owner", subject="user:bob")
    assert (await engine.check(subject="user:bob", action="owner", resource="document:urn:isbn:123")).allowed
    # different id must not match
    assert not (await engine.check(subject="user:bob", action="owner", resource="document:urn:isbn:999")).allowed


async def test_namespace_isolation_is_total(engine):
    await _m(engine)
    await engine.put_model(parse_model(MODEL), namespace="tenant-b")
    await engine.write_tuple(object="document:x", relation="owner", subject="user:a", namespace="tenant-a")
    # same tuple, other namespace -> denied
    assert (await engine.check(subject="user:a", action="owner", resource="document:x", namespace="tenant-a")).allowed
    assert not (await engine.check(subject="user:a", action="owner", resource="document:x", namespace="tenant-b")).allowed
    assert not (await engine.check(subject="user:a", action="owner", resource="document:x", namespace="default")).allowed


async def test_deep_chain_within_depth_resolves(engine):
    # A long parent chain (folders) must resolve within max_depth.
    model = """
model
  schema 1.1
type user
type folder
  relations
    define parent: [folder]
    define viewer: [user] or viewer from parent
"""
    await engine.put_model(parse_model(model))
    await engine.write_tuple(object="folder:f0", relation="viewer", subject="user:deep")
    for i in range(1, 8):
        await engine.write_tuple(object=f"folder:f{i}", relation="parent", subject=f"folder:f{i-1}")
    assert (await engine.check(subject="user:deep", action="viewer", resource="folder:f7")).allowed


async def test_excessive_depth_fails_closed():
    # Beyond max_depth the engine must DENY (fail-closed), never error-allow.
    eng = AuthorizationEngine(InMemoryStore(), max_depth=3)
    model = """
model
  schema 1.1
type user
type folder
  relations
    define parent: [folder]
    define viewer: [user] or viewer from parent
"""
    await eng.put_model(parse_model(model))
    await eng.write_tuple(object="folder:f0", relation="viewer", subject="user:deep")
    for i in range(1, 10):
        await eng.write_tuple(object=f"folder:f{i}", relation="parent", subject=f"folder:f{i-1}")
    # f9 is 9 hops away, beyond max_depth=3 -> must be denied, not allowed
    assert not (await eng.check(subject="user:deep", action="viewer", resource="folder:f9")).allowed


async def test_no_model_falls_back_to_direct_only(engine):
    # With NO model loaded, only direct tuples grant — never a computed relation.
    await engine.write_tuple(object="document:x", relation="owner", subject="user:alice")
    assert (await engine.check(subject="user:alice", action="owner", resource="document:x")).allowed
    # 'viewer' has no direct tuple and no model to compute from -> deny
    assert not (await engine.check(subject="user:alice", action="viewer", resource="document:x")).allowed


async def test_model_enforces_assignable_types(engine):
    # H1: model says viewer accepts only [user, group#member]. A raw tuple
    # granting a different subject TYPE must be ignored (the model is a boundary).
    await _m(engine)
    await engine.write_tuple(object="document:x", relation="viewer", subject="service:rogue")
    assert not (await engine.check(subject="service:rogue", action="viewer", resource="document:x")).allowed
    # an undeclared userset is likewise ignored
    await engine.write_tuple(object="document:x", relation="viewer", subject="team:eng#member")
    assert not (await engine.check(subject="anyone:x", action="viewer", resource="document:x")).allowed


async def test_undeclared_relation_fails_closed(engine):
    # H1: a relation not declared in the model must NOT grant from a raw tuple.
    await _m(engine)
    await engine.write_tuple(object="document:x", relation="superuser", subject="user:mallory")
    assert not (await engine.check(subject="user:mallory", action="superuser", resource="document:x")).allowed


async def test_declared_types_still_grant(engine):
    # H1 must not break legitimate grants: declared types work.
    await _m(engine)
    await engine.write_tuple(object="document:x", relation="viewer", subject="user:ok")
    assert (await engine.check(subject="user:ok", action="viewer", resource="document:x")).allowed


async def test_abac_deny_beats_every_rebac_path(engine):
    await _m(engine)
    await engine.write_tuple(object="document:x", relation="owner", subject="user:alice")
    await engine.put_policy({
        "id": "kill", "effect": "deny", "resource": "document", "actions": ["*"],
        "condition": {"attr": "subject.quarantined", "op": "eq", "value": True},
    })
    d = await engine.check(subject="user:alice", action="owner", resource="document:x",
                           subject_attributes={"quarantined": True})
    assert not d.allowed and d.matched_by == "abac"


async def test_caller_attributes_cannot_clobber_trusted_identity(engine):
    # C1: a deny keyed on the TRUSTED subject.id must not be dodgeable by passing
    # subject_attributes={"id": "someoneelse"}.
    await _m(engine)
    await engine.write_tuple(object="document:x", relation="owner", subject="user:badguy")
    await engine.put_policy({
        "id": "block-badguy", "effect": "deny", "resource": "document", "actions": ["*"],
        "condition": {"attr": "subject.id", "op": "eq", "value": "badguy"},
    })
    honest = await engine.check(subject="user:badguy", action="owner", resource="document:x")
    assert not honest.allowed  # denied by identity
    spoof = await engine.check(
        subject="user:badguy", action="owner", resource="document:x",
        subject_attributes={"id": "someoneelse", "type": "admin"},
    )
    assert not spoof.allowed and spoof.matched_by == "abac"  # clobber must not win
    # resource identity likewise protected
    await engine.put_policy({
        "id": "block-secret", "effect": "deny", "resource": "document", "actions": ["*"],
        "condition": {"attr": "resource.id", "op": "eq", "value": "x"},
    })
    spoof2 = await engine.check(
        subject="user:badguy", action="owner", resource="document:x",
        resource_attributes={"id": "notx"},
    )
    assert not spoof2.allowed


async def test_dsl_rejects_mixed_operators():
    # H-A: mixing or/and/but-not in one definition must raise, not silently
    # produce a bogus relation name like "b and c".
    from authz_engine import DSLParseError
    for bad in [
        "model\n  schema 1.1\ntype user\ntype doc\n  relations\n    define x: a or b and c",
        "model\n  schema 1.1\ntype user\ntype doc\n  relations\n    define x: a or b but not c",
        "model\n  schema 1.1\ntype user\ntype doc\n  relations\n    define x: a and b but not c",
    ]:
        with pytest.raises(DSLParseError):
            parse_model(bad)
    # single-class definitions still parse fine
    ok = parse_model("model\n  schema 1.1\ntype user\ntype doc\n  relations\n    define x: a or b or c")
    assert ok.types["doc"].relations["x"]
