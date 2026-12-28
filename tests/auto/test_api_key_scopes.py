"""API-key scopes narrow what a key may do (merge plan W9).

Unscoped and legacy-scoped keys keep their owner's full access. A key with an
authorization scope reaches only the authz/FGA routes and commands its scopes
grant, and is refused everywhere else. Keys go through the real X-API-Key path.
"""
import commands.definitions  # noqa: F401 -- register the real command handlers
import models  # noqa: F401
import pytest
from database import Base, get_db
from fastapi import FastAPI
from httpx import ASGITransport, AsyncClient
from models.user import User
from pydantic import ValidationError
from routers import apps, authz_v1, execute, fga, fga_model
from schemas.app import ApiKeyCreateParams
from services import api_key_scopes as sc
from services import audit as audit_svc
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

TUPLE = {"object_type": "doc", "object_id": "readme", "relation": "viewer",
             "subject_type": "user", "subject_id": "al"}


def test_scope_map():
    assert not sc.is_restricted([])
    assert not sc.is_restricted(None)
    assert not sc.is_restricted(["read", "write", "billing"])
    assert sc.is_restricted(["read", "decision-only"])
    assert sc.capabilities_for(["decision-only"]) == {sc.CAP_DECISION}
    assert sc.capabilities_for(["nope"]) == frozenset()
    assert sc.unknown_scopes(["read", "tuple-writer", "root"]) == ["root"]
    assert sc.route_capability("post", "/api/authz/v1/check/") == sc.CAP_DECISION
    for p in ("evaluation", "evaluations", "search/subject", "search/resource", "search/action"):
        assert sc.route_capability("POST", f"/api/access/v1/{p}") == sc.CAP_DECISION
    assert sc.route_capability("GET", "/api/fga/model/versions/3") == sc.CAP_MODEL_READ
    assert sc.route_capability("PUT", "/api/fga/model") == sc.CAP_MODEL_WRITE
    assert sc.route_capability("POST", "/api/fga/model/diff") == sc.CAP_MODEL_READ
    # impact lists who can reach what, so it needs tuple read, not model read
    assert sc.route_capability("POST", "/api/fga/model/impact") == sc.CAP_TUPLE_READ
    assert sc.route_capability("GET", "/api/users/me") is None
    assert sc.route_capability("GET", "/api/fga/write") is None
    assert sc.command_capability("FGA.WRITE") == sc.CAP_TUPLE_WRITE
    assert sc.command_capability("KEY.CREATE") is None


def test_mint_validates_scope_names():
    ok = ApiKeyCreateParams(name="k", scopes=["read", "decision-only", "read"])
    assert ok.scopes == ["read", "decision-only"]
    for legacy in ("admin", "webhooks", "licenses", "teams", "billing"):
        ApiKeyCreateParams(name="k", scopes=[legacy])
    with pytest.raises(ValidationError):
        ApiKeyCreateParams(name="k", scopes=["superuser"])
    with pytest.raises(ValidationError):
        ApiKeyCreateParams(name="k", scopes=["read"] * 17)


@pytest.fixture
async def env():
    engine = create_async_engine("sqlite+aiosqlite:///:memory:")
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    factory = async_sessionmaker(engine, expire_on_commit=False)
    keys = {}
    async with factory() as db:
        root = User(email="root@scopes.invalid", username="root",
                    password_hash="synthetic-not-a-credential", is_active=True, is_superadmin=True)
        db.add(root)
        await db.flush()
        for name, scopes in (("full", []), ("legacy", ["read", "write"]),
                             ("decision", ["decision-only"]), ("writer", ["tuple-writer"]),
                             ("policy", ["policy-admin"]), ("mixed", ["write", "auditor"])):
            made = await audit_svc.create_api_key(db, root.id, name=name, scopes=scopes)
            keys[name] = made["key"]
        await db.commit()

    app = FastAPI()
    for r in (fga.router, fga_model.router, authz_v1.router, apps.router):
        app.include_router(r, prefix="/api")
    app.include_router(execute.router, prefix="/api/v1")

    async def _db():
        async with factory() as session:
            yield session

    app.dependency_overrides[get_db] = _db
    client = AsyncClient(transport=ASGITransport(app=app), base_url="http://test")
    yield client, keys
    await client.aclose()
    await engine.dispose()


async def _rest(client, key, method, path, body=None):
    return await client.request(method, path, json=body, headers={"X-API-Key": key})


async def _cmd(client, key, command, params=None):
    r = await client.post("/api/v1/execute", json={"command": command, "params": params or {}},
                          headers={"X-API-Key": key})
    return r.json()


CHECK = {"subject": "user:al", "action": "viewer", "resource": "doc:readme"}


async def test_decision_key_checks_but_cannot_write_or_roam(env):
    client, keys = env
    k = keys["decision"]
    assert (await _rest(client, k, "POST", "/api/authz/v1/check", CHECK)).status_code == 200
    assert (await _rest(client, k, "POST", "/api/fga/write", TUPLE)).status_code == 403
    assert (await _rest(client, k, "PUT", "/api/fga/model", {"model": {}})).status_code == 403
    assert (await _rest(client, k, "GET", "/api/keys")).status_code == 403
    assert (await _cmd(client, k, "FGA.CHECK", TUPLE))["ok"] is True
    for command in ("FGA.WRITE", "KEY.LIST", "KEY.CREATE"):
        out = await _cmd(client, k, command, TUPLE if command.startswith("FGA") else {"name": "x"})
        assert out["ok"] is False and out["error"]["code"] == "FORBIDDEN", command


async def test_writer_and_policy_keys_stay_in_their_lane(env):
    client, keys = env
    w, p = keys["writer"], keys["policy"]
    assert (await _rest(client, w, "POST", "/api/fga/write", TUPLE)).status_code == 200
    assert (await _rest(client, w, "GET", "/api/fga/model")).status_code == 403
    assert (await _rest(client, w, "GET", "/api/fga/changes")).status_code == 403
    assert (await _rest(client, p, "GET", "/api/fga/model")).status_code == 200
    assert (await _rest(client, p, "POST", "/api/fga/write", TUPLE)).status_code == 403
    assert (await _rest(client, p, "POST", "/api/authz/v1/check", CHECK)).status_code == 403


async def test_legacy_names_do_not_widen_a_restricted_key(env):
    client, keys = env
    k = keys["mixed"]  # "write" is legacy; "auditor" restricts
    assert (await _rest(client, k, "GET", "/api/fga/changes")).status_code == 200
    assert (await _rest(client, k, "POST", "/api/fga/write", TUPLE)).status_code == 403


@pytest.mark.parametrize("name", ["full", "legacy"])
async def test_unscoped_and_legacy_keys_keep_full_access(env, name):
    client, keys = env
    k = keys[name]
    assert (await _rest(client, k, "POST", "/api/fga/write", TUPLE)).status_code == 200
    assert (await _rest(client, k, "GET", "/api/keys")).status_code == 200
    assert (await _cmd(client, k, "KEY.LIST"))["ok"] is True
