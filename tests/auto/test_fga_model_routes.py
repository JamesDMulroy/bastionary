"""The /fga/model routes: an admin stores a relation model, and every change is kept.

An admin can read, validate, replace and roll back the model of a namespace.
Each replace or rollback adds one row to the version history and one audit
entry. A stored model changes what checks answer: with "viewer: [user] or
editor", an editor tuple is enough to view. Plain users get 403 everywhere.

Authentication is overridden with synthetic principals.
"""
import pytest
from fastapi import FastAPI
from httpx import ASGITransport, AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

import models  # noqa: F401
from database import Base, get_db
from middleware.auth import get_current_user
from models.audit import AuditLog
from models.user import User
from routers.fga_model import router
from services import fga_service

DSL_V1 = """model
  schema 1.1
type user
type doc
  relations
    define editor: [user]
    define viewer: [user] or editor
"""
DSL_V2 = """model
  schema 1.1
type user
type doc
  relations
    define editor: [user]
    define viewer: [user]
"""
DANGLING = """model
  schema 1.1
type user
type doc
  relations
    define viewer: [user] or edtor
"""


@pytest.fixture
async def env():
    engine = create_async_engine("sqlite+aiosqlite:///:memory:")
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    factory = async_sessionmaker(engine, expire_on_commit=False)
    async with factory() as db:
        users = {}
        for name in ("plain", "root"):
            users[name] = User(email=f"{name}@fga-model.invalid", username=name,
                               password_hash="synthetic-not-a-credential", is_active=True,
                               is_superadmin=name == "root")
            db.add(users[name])
        await db.commit()

    clients = []

    def make(name):
        app = FastAPI()
        app.include_router(router)

        async def _db():
            async with factory() as session:
                yield session

        app.dependency_overrides[get_db] = _db
        app.dependency_overrides[get_current_user] = lambda: users[name]
        client = AsyncClient(transport=ASGITransport(app=app), base_url="http://test")
        clients.append(client)
        return client

    yield make, factory, users
    for client in clients:
        await client.aclose()
    await engine.dispose()


async def test_empty_namespace_has_no_model(env):
    make, _, _ = env
    r = await make("root").get("/fga/model")
    assert r.status_code == 200
    assert r.json()["data"] == {"namespace": "default", "schema": {}, "types": [], "dsl": ""}


async def test_put_stores_model_and_changes_checks(env):
    make, factory, users = env
    root = make("root")
    r = await root.put("/fga/model", json={"dsl": DSL_V1, "notes": "first"})
    assert r.status_code == 200, r.text
    assert r.json()["data"]["types"] == ["user", "doc"]
    assert "define viewer: [user] or editor" in r.json()["data"]["dsl"]

    assert (await root.get("/fga/model")).json()["data"]["types"] == ["user", "doc"]

    async with factory() as db:
        await fga_service.write_tuple(db, object_type="doc", object_id="readme", relation="editor",
                                      subject_type="user", subject_id="al")
        await db.commit()
        assert await fga_service.check(db, object_type="doc", object_id="readme", relation="viewer",
                                       subject_type="user", subject_id="al")

        audit = (await db.execute(select(AuditLog).where(AuditLog.command == "FGA.MODEL.PUT"))).scalars().all()
        assert len(audit) == 1
        assert audit[0].user_id == users["root"].id


async def test_versions_list_detail_and_rollback(env):
    make, factory, _ = env
    root = make("root")
    assert (await root.put("/fga/model", json={"dsl": DSL_V1, "notes": "first"})).status_code == 200
    assert (await root.put("/fga/model", json={"dsl": DSL_V2})).status_code == 200

    versions = (await root.get("/fga/model/versions")).json()["data"]["versions"]
    assert [v["notes"] for v in versions] == [None, "first"]  # newest first
    first = versions[1]["seq"]

    detail = (await root.get(f"/fga/model/versions/{first}")).json()["data"]
    assert "or editor" in detail["dsl"]
    assert detail["schema"]["types"]["doc"]["viewer"]["type"] == "union"

    r = await root.post("/fga/model/rollback", json={"version": first})
    assert r.status_code == 200, r.text
    assert "or editor" in (await root.get("/fga/model")).json()["data"]["dsl"]

    versions = (await root.get("/fga/model/versions")).json()["data"]["versions"]
    assert len(versions) == 3
    assert versions[0]["notes"] == f"rollback to v{first}"

    assert (await root.get("/fga/model/versions/99999")).status_code == 404
    assert (await root.get(f"/fga/model/versions/{first}", params={"namespace": "other"})).status_code == 404

    async with factory() as db:
        audit = (await db.execute(select(AuditLog).where(AuditLog.command == "FGA.MODEL.ROLLBACK"))).scalars().all()
        assert len(audit) == 1


async def test_bad_models_are_refused_and_nothing_is_stored(env):
    make, _, _ = env
    root = make("root")
    assert (await root.put("/fga/model", json={"dsl": "type doc\n  relations\n    define x: [[["})).status_code == 422
    assert (await root.put("/fga/model", json={"model": {"types": {"doc": {"x": {"type": "nope"}}}}})).status_code == 422
    assert (await root.put("/fga/model", json={})).status_code == 422
    assert (await root.put("/fga/model", json={"dsl": DANGLING})).status_code == 422
    assert (await root.get("/fga/model/versions")).json()["data"]["versions"] == []


async def test_validate_reports_errors_without_storing(env):
    make, _, _ = env
    root = make("root")
    ok = (await root.post("/fga/model/validate", json={"dsl": DSL_V1})).json()["data"]
    assert ok == {"valid": True, "errors": []}
    bad = (await root.post("/fga/model/validate", json={"dsl": DANGLING})).json()["data"]
    assert bad["valid"] is False and bad["errors"]
    assert (await root.get("/fga/model")).json()["data"]["types"] == []


async def test_namespaces_are_separate(env):
    make, _, _ = env
    root = make("root")
    assert (await root.put("/fga/model", json={"dsl": DSL_V1, "namespace": "acme"})).status_code == 200
    assert (await root.get("/fga/model")).json()["data"]["types"] == []
    assert (await root.get("/fga/model", params={"namespace": "acme"})).json()["data"]["types"] == ["user", "doc"]


@pytest.mark.parametrize("method,path,body", [
    ("get", "/fga/model", None),
    ("put", "/fga/model", {"dsl": DSL_V1}),
    ("post", "/fga/model/validate", {"dsl": DSL_V1}),
    ("get", "/fga/model/versions", None),
    ("get", "/fga/model/versions/1", None),
    ("post", "/fga/model/rollback", {"version": 1}),
])
async def test_plain_user_is_refused(env, method, path, body):
    make, _, _ = env
    client = make("plain")
    if body is None:
        r = await getattr(client, method)(path)
    else:
        r = await client.request(method.upper(), path, json=body)
    assert r.status_code == 403
