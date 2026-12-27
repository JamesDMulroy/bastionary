"""The OpenID AuthZEN adapter (merge plan W13), mounted at /access/v1.

Same access rule as /authz/v1: a signed-in user may ask about their own
subject; anyone else, and subject search, need a global admin. Answers are
plain AuthZEN JSON, not the Bastionary envelope.
"""
import pytest
from fastapi import FastAPI
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

import models  # noqa: F401
from authz_engine.dsl import parse_model
from database import Base, get_db
from middleware.auth import get_current_user
from models.user import User
from routers.authzen import router
from routers.well_known import router as well_known_router
import services.fga_service as fga_svc

DSL = """model
  schema 1.1
type user
type doc
  relations
    define editor: [user]
    define viewer: [user] or editor
"""


@pytest.fixture
async def client_for():
    engine = create_async_engine("sqlite+aiosqlite:///:memory:")
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    factory = async_sessionmaker(engine, expire_on_commit=False)
    async with factory() as db:
        users = {}
        for name in ("plain", "root"):
            users[name] = User(email=f"{name}@authzen.invalid", username=name,
                               password_hash="synthetic-not-a-credential", is_active=True,
                               is_superadmin=name == "root")
            db.add(users[name])
        await db.flush()
        await fga_svc.store_for(db).put_model("default", parse_model(DSL), session=db)
        await fga_svc.write_tuple(db, object_type="doc", object_id="readme", relation="editor",
                                  subject_type="user", subject_id=str(users["plain"].id))
        await db.commit()

    clients = []

    def make(name):
        app = FastAPI()
        app.include_router(router)
        app.include_router(well_known_router, prefix="/.well-known")

        async def _db():
            async with factory() as session:
                yield session

        app.dependency_overrides[get_db] = _db
        app.dependency_overrides[get_current_user] = lambda: users[name]
        client = AsyncClient(transport=ASGITransport(app=app), base_url="http://test")
        clients.append(client)
        return client

    make.id = lambda name: str(users[name].id)
    yield make
    for client in clients:
        await client.aclose()
    await engine.dispose()


def _eval(uid, action="viewer", doc="readme"):
    return {"subject": {"type": "user", "id": uid}, "action": {"name": action},
            "resource": {"type": "doc", "id": doc}}


async def test_evaluation_answers_plain_authzen_json(client_for):
    plain = client_for("plain")
    me = client_for.id("plain")
    r = await plain.post("/access/v1/evaluation", json=_eval(me),
                         headers={"X-Request-ID": "req-42"})
    assert r.status_code == 200
    assert r.json()["decision"] is True and "ok" not in r.json()
    assert r.headers["X-Request-ID"] == "req-42"
    r2 = await plain.post("/access/v1/evaluation", json=_eval(me),
                          headers={"X-Request-ID": "bad id<script>"})
    assert "X-Request-ID" not in r2.headers
    r = await plain.post("/access/v1/evaluation", json=_eval(me, doc="other"))
    assert r.json()["decision"] is False


async def test_other_subject_needs_admin(client_for):
    r = await client_for("plain").post("/access/v1/evaluation", json=_eval("someone-else"))
    assert r.status_code == 403
    r = await client_for("root").post("/access/v1/evaluation", json=_eval(client_for.id("plain")))
    assert r.json()["decision"] is True


async def test_type_with_a_colon_is_refused(client_for):
    body = _eval(client_for.id("plain"))
    body["resource"]["type"] = "doc:x"
    assert (await client_for("root").post("/access/v1/evaluation", json=body)).status_code == 422


async def test_evaluations_use_defaults_and_semantics(client_for):
    plain = client_for("plain")
    me = client_for.id("plain")
    body = {"subject": {"type": "user", "id": me}, "action": {"name": "viewer"},
            "evaluations": [{"resource": {"type": "doc", "id": "other"}},
                            {"resource": {"type": "doc", "id": "readme"}}]}
    r = await plain.post("/access/v1/evaluations", json=body)
    assert [e["decision"] for e in r.json()["evaluations"]] == [False, True]
    body["options"] = {"evaluations_semantic": "deny_on_first_deny"}
    r = await plain.post("/access/v1/evaluations", json=body)
    assert [e["decision"] for e in r.json()["evaluations"]] == [False]
    body["options"] = {"evaluations_semantic": "permit_on_first_permit"}
    body["evaluations"].reverse()
    r = await plain.post("/access/v1/evaluations", json=body)
    assert [e["decision"] for e in r.json()["evaluations"]] == [True]


async def test_evaluations_authorise_every_item_first(client_for):
    me = client_for.id("plain")
    body = {"evaluations": [_eval(me), _eval("someone-else")]}
    assert (await client_for("plain").post("/access/v1/evaluations", json=body)).status_code == 403


async def test_resource_and_action_search(client_for):
    plain = client_for("plain")
    me = client_for.id("plain")
    r = await plain.post("/access/v1/search/resource", json={
        "subject": {"type": "user", "id": me}, "action": {"name": "viewer"},
        "resource": {"type": "doc"}})
    assert r.json()["results"] == [{"type": "doc", "id": "readme"}]
    r = await plain.post("/access/v1/search/action", json={
        "subject": {"type": "user", "id": me}, "resource": {"type": "doc", "id": "readme"}})
    assert r.json()["results"] == [{"name": "editor"}, {"name": "viewer"}]


async def test_subject_search_is_admin_only(client_for):
    body = {"subject": {"type": "user"}, "action": {"name": "viewer"},
            "resource": {"type": "doc", "id": "readme"}}
    assert (await client_for("plain").post("/access/v1/search/subject", json=body)).status_code == 403
    r = await client_for("root").post("/access/v1/search/subject", json=body)
    assert r.json()["results"] == [{"type": "user", "id": client_for.id("plain")}]


async def test_metadata_names_every_endpoint(client_for):
    r = await client_for("plain").get("/.well-known/authzen-configuration")
    meta = r.json()
    assert meta["policy_decision_point"] == "http://test"
    assert meta["access_evaluation_endpoint"] == "http://test/api/access/v1/evaluation"
    for key in ("access_evaluations_endpoint", "search_subject_endpoint",
                "search_resource_endpoint", "search_action_endpoint"):
        assert meta[key].startswith("http://test/api/access/v1/")
