"""SQLAlchemy store + YAML policy loader tests (against an in-memory SQLite)."""

import pytest
from authz_engine import AuthorizationEngine, parse_model
from authz_engine.persistence import SqlAlchemyStore
from authz_engine.policy_yaml import PolicyValidationError, loads
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

MODEL = """
model
  schema 1.1
type user
type document
  relations
    define owner: [user]
    define viewer: [user] or owner
"""


@pytest.fixture
async def engine():
    sa_engine = create_async_engine("sqlite+aiosqlite:///:memory:")
    store = SqlAlchemyStore(async_sessionmaker(sa_engine, expire_on_commit=False))
    await store.create_all(sa_engine)
    yield AuthorizationEngine(store)
    await sa_engine.dispose()


async def test_persisted_check_and_explain(engine):
    await engine.put_model(parse_model(MODEL))
    assert await engine.write_tuple(object="document:d1", relation="owner", subject="user:al")
    # idempotent
    assert not await engine.write_tuple(object="document:d1", relation="owner", subject="user:al")
    d = await engine.check(subject="user:al", action="viewer", resource="document:d1")
    assert d.allowed
    ex = await engine.explain(subject="user:al", action="viewer", resource="document:d1")
    assert ex.allowed and ex.trace


async def test_persisted_delete_and_query(engine):
    await engine.put_model(parse_model(MODEL))
    await engine.write_tuple(object="document:d1", relation="owner", subject="user:al")
    rows = await engine.read_tuples(object_type="document")
    assert len(rows) == 1
    assert await engine.delete_tuple(object="document:d1", relation="owner", subject="user:al")
    assert not (await engine.check(subject="user:al", action="viewer", resource="document:d1")).allowed


async def test_persisted_policy_crud(engine):
    await engine.put_policy({"id": "p1", "effect": "deny", "resource": "document",
                             "actions": ["viewer"],
                             "condition": {"attr": "subject.banned", "op": "eq", "value": True}})
    assert len(await engine.list_policies()) == 1
    d = await engine.check(subject="user:al", action="viewer", resource="document:d1",
                           subject_attributes={"banned": True})
    assert not d.allowed and d.matched_by == "abac"
    assert await engine.delete_policy("p1")
    assert len(await engine.list_policies()) == 0


def test_yaml_loader_validates():
    pols = loads("""
policies:
  - id: business-hours
    effect: allow
    resource: document
    actions: [viewer]
    condition:
      all:
        - { attr: context.time, op: time_between, value: "09:00-17:00" }
""")
    assert pols[0]["id"] == "business-hours"
    with pytest.raises(PolicyValidationError):
        loads("- {effect: allow}")  # missing id
    with pytest.raises(PolicyValidationError):
        loads("- {id: x, condition: {attr: a, op: bogus}}")  # bad op


def test_condition_depth_cap_rejected():
    # M-NEW-1: an over-deep ABAC condition is rejected at validation (no stack DoS).
    from authz_engine.policy_yaml import MAX_CONDITION_DEPTH, PolicyValidationError, validate_policy
    cond = {"attr": "subject.x", "op": "eq", "value": 1}
    for _ in range(MAX_CONDITION_DEPTH + 50):
        cond = {"not": cond}
    with pytest.raises(PolicyValidationError):
        validate_policy({"id": "deep", "effect": "deny", "resource": "doc",
                         "actions": ["v"], "condition": cond})


def test_eval_condition_depth_fails_closed():
    # Defence-in-depth: eval beyond the cap fails closed (no match), never grants.
    from authz_engine.abac import eval_condition
    cond = {"attr": "subject.x", "op": "eq", "value": 1}
    for _ in range(200):
        cond = {"any": [cond]}
    assert eval_condition(cond, {"subject": {"x": 1}}) is False


def test_model_rewrite_depth_cap():
    # M-NEW-2: from_dict on an over-deep rewrite tree raises (caught -> 422 at API).
    from authz_engine.model import MAX_REWRITE_DEPTH, AuthorizationModel, ModelDepthError
    node = {"type": "this", "directly_assignable": ["user"]}
    for _ in range(MAX_REWRITE_DEPTH + 50):
        node = {"type": "union", "children": [node]}
    with pytest.raises(ModelDepthError):
        AuthorizationModel.from_dict({"schema": "1.1", "types": {"doc": {"v": node}}})
