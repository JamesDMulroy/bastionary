"""The /authz/v1 decision API (merge plan W6).

A signed-in user may ask about their own subject; other subjects, the graph
(explain, expand, list-subjects) and context tuples are for a global admin.
Authentication is overridden with synthetic principals.
"""
import pytest
from fastapi import FastAPI
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

import models  # noqa: F401
from database import Base, get_db
from middleware.auth import get_current_user
from models.user import User
from routers.authz_v1 import router
import services.fga_service as fga_svc

from tests.auto.test_fga_rest_admin_boundary import _grant_sys_admin_in_team


@pytest.fixture
async def client_for():
    engine = create_async_engine("sqlite+aiosqlite:///:memory:")
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    factory = async_sessionmaker(engine, expire_on_commit=False)
    async with factory() as db:
        users = {}
        for name in ("plain", "root", "teamadmin"):
            users[name] = User(email=f"{name}@authz-v1.invalid", username=name,
                               password_hash="synthetic-not-a-credential", is_active=True,
                               is_superadmin=name == "root")
            db.add(users[name])
        await db.flush()
        await _grant_sys_admin_in_team(db, users["teamadmin"])
        await fga_svc.write_tuple(db, object_type="doc", object_id="readme", relation="viewer",
                                  subject_type="user", subject_id=str(users["plain"].id))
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

    make.me = lambda name: f"user:{users[name].id}"
    yield make
    for client in clients:
        await client.aclose()
    await engine.dispose()


def _check(subject, resource="doc:readme", **extra):
    return {"subject": subject, "action": "viewer", "resource": resource} | extra


CTX = [{"object": "doc:secret", "relation": "viewer", "subject": "user:x"}]


async def test_user_checks_themselves(client_for):
    plain = client_for("plain")
    r = await plain.post("/authz/v1/check", json=_check(client_for.me("plain")))
    assert r.status_code == 200 and r.json()["data"]["allowed"] is True
    r = await plain.post("/authz/v1/check", json=_check(client_for.me("plain"), "doc:other"))
    assert r.json()["data"]["allowed"] is False


@pytest.mark.parametrize("subject", ["user:someone-else", "group:eng#member"])
async def test_other_subject_needs_admin(client_for, subject):
    assert (await client_for("plain").post("/authz/v1/check", json=_check(subject))).status_code == 403
    assert (await client_for("teamadmin").post("/authz/v1/check", json=_check(subject))).status_code == 403
    assert (await client_for("root").post("/authz/v1/check", json=_check(subject))).status_code == 200


async def test_context_tuples_are_admin_only(client_for):
    body = _check(client_for.me("plain"), "doc:secret", context_tuples=CTX)
    assert (await client_for("plain").post("/authz/v1/check", json=body)).status_code == 403
    body = _check("user:x", "doc:secret", context_tuples=CTX)
    r = await client_for("root").post("/authz/v1/check", json=body)
    assert r.status_code == 200 and r.json()["data"]["allowed"] is True


async def test_batch_refuses_whole_batch_if_one_item_is_not_theirs(client_for):
    me = client_for.me("plain")
    ok = {"checks": [_check(me), _check(me, "doc:other")]}
    r = await client_for("plain").post("/authz/v1/batch-check", json=ok)
    assert [x["allowed"] for x in r.json()["data"]["results"]] == [True, False]
    mixed = {"checks": [_check(me), _check("user:someone-else")]}
    assert (await client_for("plain").post("/authz/v1/batch-check", json=mixed)).status_code == 403


async def test_batch_is_bounded(client_for):
    body = {"checks": [_check(client_for.me("plain"))] * 101}
    assert (await client_for("plain").post("/authz/v1/batch-check", json=body)).status_code == 422


@pytest.mark.parametrize("path,body", [
    ("/authz/v1/explain", _check("user:x")),
    ("/authz/v1/expand", {"object": "doc:readme", "relation": "viewer"}),
    ("/authz/v1/list-subjects", {"object": "doc:readme", "relation": "viewer"}),
])
async def test_graph_reads_are_admin_only(client_for, path, body):
    assert (await client_for("plain").post(path, json=body)).status_code == 403
    assert (await client_for("teamadmin").post(path, json=body)).status_code == 403
    assert (await client_for("root").post(path, json=body)).status_code == 200


async def test_admin_graph_answers(client_for):
    root, me = client_for("root"), client_for.me("plain")
    r = await root.post("/authz/v1/explain", json=_check(me))
    assert r.json()["data"]["allowed"] is True and isinstance(r.json()["data"]["trace"], list)
    r = await root.post("/authz/v1/expand", json={"object": "doc:readme", "relation": "viewer"})
    assert r.json()["data"]["subjects"] == [me]
    r = await root.post("/authz/v1/list-subjects", json={"object": "doc:readme", "relation": "viewer"})
    assert r.json()["data"]["subjects"] == [me]


async def test_list_objects_for_self_only(client_for):
    me = client_for.me("plain")
    body = {"subject": me, "relation": "viewer", "object_type": "doc"}
    r = await client_for("plain").post("/authz/v1/list-objects", json=body)
    assert r.status_code == 200 and r.json()["data"]["objects"] == ["doc:readme"]
    other = body | {"subject": "user:someone-else"}
    assert (await client_for("plain").post("/authz/v1/list-objects", json=other)).status_code == 403


@pytest.mark.parametrize("path,body", [
    ("/authz/v1/check", _check("user:x", "no-colon")),
    ("/authz/v1/expand", {"object": "no-colon", "relation": "viewer"}),
])
async def test_malformed_refs_are_422(client_for, path, body):
    r = await client_for("root").post(path, json=body)
    assert r.status_code == 422
