"""The /fga/model review routes: analyze, diff and impact, before publishing.

Analyze lints a model; diff labels each changed relation widened, narrowed or
changed; impact replays the stored tuples against both models and lists the
decisions that would flip. Nothing is stored by any of them.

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
from routers.fga_model import router as model_router
from routers.fga_review import router as review_router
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
            users[name] = User(email=f"{name}@fga-review.invalid", username=name,
                               password_hash="synthetic-not-a-credential", is_active=True,
                               is_superadmin=name == "root")
            db.add(users[name])
        await db.commit()

    clients = []

    def make(name):
        app = FastAPI()
        app.include_router(model_router)
        app.include_router(review_router)

        async def _db():
            async with factory() as session:
                yield session

        app.dependency_overrides[get_db] = _db
        app.dependency_overrides[get_current_user] = lambda: users[name]
        client = AsyncClient(transport=ASGITransport(app=app), base_url="http://test")
        clients.append(client)
        return client

    yield make, factory
    for client in clients:
        await client.aclose()
    await engine.dispose()


async def test_analyze_finds_dangling_reference(env):
    make, _ = env
    root = make("root")
    data = (await root.post("/fga/model/analyze", json={"dsl": DANGLING})).json()["data"]
    assert "dangling-reference" in {f["code"] for f in data["findings"]}
    assert data["summary"]["error"] >= 1


async def test_analyze_current_model_and_empty_namespace(env):
    make, _ = env
    root = make("root")
    empty = (await root.post("/fga/model/analyze", json={})).json()["data"]
    assert empty == {"findings": [], "summary": {"error": 0, "warning": 0, "info": 0}}
    assert (await root.put("/fga/model", json={"dsl": DSL_V1})).status_code == 200
    data = (await root.post("/fga/model/analyze", json={})).json()["data"]
    assert data["summary"]["error"] == 0


async def test_diff_labels_narrowed_relation(env):
    make, _ = env
    root = make("root")
    assert (await root.put("/fga/model", json={"dsl": DSL_V1})).status_code == 200
    r = await root.post("/fga/model/diff", json={"dsl": DSL_V2})
    assert r.status_code == 200, r.text
    data = r.json()["data"]
    assert data["relations_changed"] == ["doc.viewer"]
    assert data["relations_impact"][0]["impact"] == "narrowed"

    # Between stored versions, and the reverse direction widens.
    assert (await root.put("/fga/model", json={"dsl": DSL_V2})).status_code == 200
    seqs = [v["seq"] for v in (await root.get("/fga/model/versions")).json()["data"]["versions"]]
    back = (await root.post("/fga/model/diff", json={"from_version": seqs[0], "to_version": seqs[1]})).json()["data"]
    assert back["relations_impact"][0]["impact"] == "widened"


async def test_impact_lists_lost_decision(env):
    make, factory = env
    root = make("root")
    assert (await root.put("/fga/model", json={"dsl": DSL_V1})).status_code == 200
    async with factory() as db:
        await fga_service.write_tuple(db, object_type="doc", object_id="readme", relation="editor",
                                      subject_type="user", subject_id="al")
        await db.commit()
    r = await root.post("/fga/model/impact", json={"dsl": DSL_V2})
    assert r.status_code == 200, r.text
    data = r.json()["data"]
    assert data["lost"] == 1 and data["gained"] == 0 and data["truncated"] is False
    assert data["changes"] == [{"subject": "user:al", "relation": "doc.viewer", "resource": "doc:readme",
                                "before": "allow", "after": "deny"}]
    # Nothing was stored: the current model still lets editors view.
    assert "or editor" in (await root.get("/fga/model")).json()["data"]["dsl"]


@pytest.mark.parametrize("path", ["/fga/model/diff", "/fga/model/impact"])
async def test_exactly_one_target_and_bad_input(env, path):
    make, _ = env
    root = make("root")
    assert (await root.post(path, json={})).status_code == 422
    assert (await root.post(path, json={"dsl": DSL_V1, "to_version": 1})).status_code == 422
    assert (await root.post(path, json={"dsl": "type doc\n  relations\n    define x: [[["})).status_code == 422
    assert (await root.post(path, json={"to_version": 99})).status_code == 404


@pytest.mark.parametrize("path", ["/fga/model/analyze", "/fga/model/diff", "/fga/model/impact"])
async def test_plain_user_is_refused(env, path):
    make, _ = env
    assert (await make("plain").post(path, json={"dsl": DSL_V1})).status_code == 403
