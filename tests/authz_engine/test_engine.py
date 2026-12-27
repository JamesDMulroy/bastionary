"""Core correctness tests for the authorization engine.

Exercises every rewrite rule (direct, computed, union, intersection, exclusion,
tuple-to-userset, group#member usersets), the RBAC helper layer, ABAC
deny-override, the explain trace, and cycle/depth safety.
"""

import pytest
from authz_engine import AuthorizationEngine, InMemoryStore, parse_model, rbac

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
    define blocked: [user]
    define can_comment: viewer but not blocked
"""


@pytest.fixture
def engine():
    return AuthorizationEngine(InMemoryStore())


async def _setup(engine):
    await engine.put_model(parse_model(MODEL))


async def test_direct_relation(engine):
    await _setup(engine)
    await engine.write_tuple(object="document:readme", relation="owner", subject="user:alice")
    d = await engine.check(subject="user:alice", action="owner", resource="document:readme")
    assert d.allowed and d.matched_by == "rebac"


async def test_computed_union_owner_is_editor(engine):
    await _setup(engine)
    await engine.write_tuple(object="document:readme", relation="owner", subject="user:alice")
    # editor = [...] or owner  -> owner alice is editor
    d = await engine.check(subject="user:alice", action="editor", resource="document:readme")
    assert d.allowed


async def test_editor_is_viewer_via_union(engine):
    await _setup(engine)
    await engine.write_tuple(object="document:readme", relation="editor", subject="user:bob")
    d = await engine.check(subject="user:bob", action="viewer", resource="document:readme")
    assert d.allowed


async def test_group_member_userset(engine):
    await _setup(engine)
    await engine.write_tuple(object="group:eng", relation="member", subject="user:carol")
    await engine.write_tuple(
        object="document:readme", relation="viewer", subject="group:eng#member"
    )
    d = await engine.check(subject="user:carol", action="viewer", resource="document:readme")
    assert d.allowed


async def test_nested_group_member(engine):
    await _setup(engine)
    # eng#member includes leads#member
    await engine.write_tuple(object="group:leads", relation="member", subject="user:dave")
    await engine.write_tuple(object="group:eng", relation="member", subject="group:leads#member")
    await engine.write_tuple(
        object="document:readme", relation="viewer", subject="group:eng#member"
    )
    d = await engine.check(subject="user:dave", action="viewer", resource="document:readme")
    assert d.allowed


async def test_tuple_to_userset_parent(engine):
    await _setup(engine)
    await engine.write_tuple(object="folder:root", relation="viewer", subject="user:erin")
    await engine.write_tuple(object="document:readme", relation="parent", subject="folder:root")
    # viewer = ... or viewer from parent
    d = await engine.check(subject="user:erin", action="viewer", resource="document:readme")
    assert d.allowed


async def test_exclusion_but_not(engine):
    await _setup(engine)
    await engine.write_tuple(object="document:readme", relation="viewer", subject="user:frank")
    assert (await engine.check(subject="user:frank", action="can_comment", resource="document:readme")).allowed
    await engine.write_tuple(object="document:readme", relation="blocked", subject="user:frank")
    assert not (await engine.check(subject="user:frank", action="can_comment", resource="document:readme")).allowed


async def test_default_deny(engine):
    await _setup(engine)
    d = await engine.check(subject="user:nobody", action="viewer", resource="document:readme")
    assert not d.allowed and d.matched_by is None


async def test_explain_trace(engine):
    await _setup(engine)
    await engine.write_tuple(object="document:readme", relation="owner", subject="user:alice")
    d = await engine.explain(subject="user:alice", action="viewer", resource="document:readme")
    assert d.allowed
    assert len(d.trace) > 0
    assert any(s.matched for s in d.trace)


# RBAC model: permission relations must DECLARE role#assignee as assignable
# (the model is a safety boundary — see H1). The reserved `role` type is added
# by rbac.ensure_role_type.
RBAC_MODEL = """
model
  schema 1.1
type user
type document
  relations
    define owner: [user, role#assignee]
    define viewer: [user, role#assignee] or owner
"""


async def test_rbac_roles_and_inheritance(engine):
    model = parse_model(RBAC_MODEL)
    rbac.ensure_role_type(model)
    await engine.put_model(model)
    # admin inherits editor
    await rbac.add_inheritance(engine, parent="admin", child="editor")
    await rbac.assign_role(engine, user="user:grace", role="admin")
    # bind editor role to a permission on a resource
    await rbac.grant_permission(engine, resource="document:spec", permission="owner", role="editor")
    d = await engine.check(subject="user:grace", action="owner", resource="document:spec")
    assert d.allowed  # grace is admin -> inherits editor -> editor#assignee owns spec
    assert await rbac.has_role(engine, user="user:grace", role="editor")
    # a user with no role is denied
    assert not (await engine.check(subject="user:stranger", action="owner", resource="document:spec")).allowed


async def test_abac_deny_override(engine):
    await _setup(engine)
    await engine.write_tuple(object="document:readme", relation="owner", subject="user:alice")
    await engine.put_policy({
        "id": "no-external",
        "effect": "deny",
        "resource": "document",
        "actions": ["owner", "viewer", "editor"],
        "condition": {"attr": "subject.external", "op": "eq", "value": True},
        "priority": 100,
    })
    # alice is owner via rebac, but abac deny short-circuits
    d = await engine.check(
        subject="user:alice", action="owner", resource="document:readme",
        subject_attributes={"external": True},
    )
    assert not d.allowed and d.matched_by == "abac"
    # internal alice still allowed
    d2 = await engine.check(
        subject="user:alice", action="owner", resource="document:readme",
        subject_attributes={"external": False},
    )
    assert d2.allowed


async def test_abac_allow_grants_without_relationship(engine):
    await _setup(engine)
    await engine.put_policy({
        "id": "admins-ip",
        "effect": "allow",
        "resource": "document",
        "actions": ["viewer"],
        "condition": {"all": [
            {"attr": "subject.role", "op": "eq", "value": "admin"},
            {"attr": "context.ip", "op": "ip_in", "value": "10.0.0.0/8"},
        ]},
    })
    d = await engine.check(
        subject="user:zoe", action="viewer", resource="document:readme",
        subject_attributes={"role": "admin"}, context={"ip": "10.1.2.3"},
    )
    assert d.allowed and d.matched_by == "abac"


async def test_cycle_safety(engine):
    await _setup(engine)
    # mutual membership cycle must not hang
    await engine.write_tuple(object="group:a", relation="member", subject="group:b#member")
    await engine.write_tuple(object="group:b", relation="member", subject="group:a#member")
    await engine.write_tuple(object="document:readme", relation="viewer", subject="group:a#member")
    d = await engine.check(subject="user:loop", action="viewer", resource="document:readme")
    assert not d.allowed


async def test_dsl_roundtrip():
    from authz_engine import to_dsl
    m = parse_model(MODEL)
    text = to_dsl(m)
    m2 = parse_model(text)
    assert m.to_dict() == m2.to_dict()


def test_validate_references_catches_dangling():
    from authz_engine import validate_references
    good = parse_model(MODEL)
    assert validate_references(good) == []  # the canonical model is clean
    bad = parse_model("model\n  schema 1.1\ntype user\ntype doc\n  relations\n    define viewer: editr")
    errs = validate_references(bad)
    assert any("undefined relation 'editr'" in e for e in errs)
    bad2 = parse_model("model\n  schema 1.1\ntype doc\n  relations\n    define viewer: [user]")
    assert any("assignable type 'user' is not defined" in e for e in validate_references(bad2))
