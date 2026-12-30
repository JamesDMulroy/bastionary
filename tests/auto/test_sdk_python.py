"""The Python SDK in sdk/python against the real access routes .

The SDK takes a transport callable, so these tests drive it through
Starlette's TestClient instead of a network socket. The database lives in the
app's lifespan so it shares the TestClient's event loop.
"""
import sys
import urllib.request
from contextlib import asynccontextmanager
from pathlib import Path

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "sdk" / "python"))

import models  # noqa: F401
import services.fga_service as fga_svc
from authz_engine.dsl import parse_model
from bastionary_authz import BastionaryClient, BastionaryError
from database import Base, get_db
from error_handlers import register_error_handlers
from middleware.auth import get_current_user
from models.user import User
from routers.authz_v1 import router as authz_router
from routers.fga import router as fga_router
from routers.fga_model import router as model_router

DSL = """model
  schema 1.1
type user
type doc
  relations
    define editor: [user]
    define viewer: [user] or editor
"""


def _app(who: str) -> FastAPI:
    state = {}

    @asynccontextmanager
    async def lifespan(app):
        engine = create_async_engine("sqlite+aiosqlite:///:memory:")
        async with engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)
        factory = async_sessionmaker(engine, expire_on_commit=False)
        async with factory() as db:
            for name in ("plain", "root"):
                state[name] = User(email=f"{name}@sdk.invalid", username=name,
                                   password_hash="synthetic-not-a-credential", is_active=True,
                                   is_superadmin=name == "root")
                db.add(state[name])
            await db.flush()
            await fga_svc.store_for(db).put_model("default", parse_model(DSL), session=db)
            await fga_svc.write_tuple(db, object_type="doc", object_id="readme",
                                      relation="editor", subject_type="user",
                                      subject_id=str(state["plain"].id))
            await db.commit()
        state["factory"] = factory
        yield
        await engine.dispose()

    app = FastAPI(lifespan=lifespan)
    register_error_handlers(app)
    for r in (authz_router, fga_router, model_router):
        app.include_router(r, prefix="/api")

    async def _db():
        async with state["factory"]() as session:
            yield session

    app.dependency_overrides[get_db] = _db
    app.dependency_overrides[get_current_user] = lambda: state[who]
    app.state.users = state
    return app


@pytest.fixture
def sdk_for():
    clients = []

    def make(who: str, **kw):
        app = _app(who)
        tc = TestClient(app)
        tc.__enter__()
        clients.append(tc)
        seen = []

        def transport(method, url, headers, body):
            seen.append((method, url, dict(headers)))
            r = tc.request(method, url, headers=headers, content=body)
            return r.status_code, r.content

        sdk = BastionaryClient("http://test", transport=transport, **kw)
        sdk.seen = seen
        sdk.uid = lambda name: str(app.state.users[name].id)
        return sdk

    yield make
    for tc in clients:
        tc.__exit__(None, None, None)


def test_check_unwraps_the_envelope_and_sends_the_api_key(sdk_for):
    sdk = sdk_for("plain", api_key="bk_test_synthetic")
    me = f"user:{sdk.uid('plain')}"
    d = sdk.check(me, "viewer", "doc:readme")
    assert d["allowed"] is True and d["consistency_token"]
    assert sdk.check(me, "viewer", "doc:other")["allowed"] is False
    method, url, headers = sdk.seen[0]
    assert (method, url) == ("POST", "http://test/api/authz/v1/check")
    assert headers["X-API-Key"] == "bk_test_synthetic" and "Authorization" not in headers
    assert headers["Content-Type"] == "application/json"


def test_bearer_token_and_batch_check(sdk_for):
    sdk = sdk_for("plain", token="jwt.synthetic.value")
    me = f"user:{sdk.uid('plain')}"
    out = sdk.batch_check([{"subject": me, "action": "viewer", "resource": "doc:readme"},
                           {"subject": me, "action": "editor", "resource": "doc:nope"}])
    assert [r["allowed"] for r in out["results"]] == [True, False]
    assert sdk.seen[0][2]["Authorization"] == "Bearer jwt.synthetic.value"


def test_list_objects(sdk_for):
    sdk = sdk_for("plain")
    me = f"user:{sdk.uid('plain')}"
    assert sdk.list_objects(me, "viewer", "doc") == ["doc:readme"]


def test_tuples_write_read_delete(sdk_for):
    sdk = sdk_for("root")
    w = sdk.write_tuple("doc", "plan", "viewer", "user", "42")
    assert w["consistency_token"]
    page = sdk.read_tuples(object_type="doc", object_id="plan")
    assert [t["subject"] for t in page["tuples"]] == ["user:42"]
    assert sdk.delete_tuple("doc", "plan", "viewer", "user", "42")["deleted"]
    assert sdk.read_tuples(object_type="doc", object_id="plan")["tuples"] == []


def test_model_get_validate_put(sdk_for):
    sdk = sdk_for("root")
    assert "doc" in sdk.get_model()["dsl"]
    bad = sdk.validate_model("model\n  schema 1.1\ntype doc\n  relations\n    define x: [nobody]\n")
    assert bad["valid"] is False and bad["errors"]
    assert sdk.validate_model(DSL)["valid"] is True
    saved = sdk.put_model(DSL + "    define owner: [user]\n", notes="sdk test")
    assert saved["consistency_token"]
    assert "owner" in sdk.get_model()["dsl"]


def test_errors_carry_status_code_and_message(sdk_for):
    plain = sdk_for("plain")
    with pytest.raises(BastionaryError) as forbidden:
        plain.write_tuple("doc", "x", "viewer", "user", "1")
    assert forbidden.value.status == 403 and forbidden.value.message
    with pytest.raises(BastionaryError) as invalid:
        plain.check("", "viewer", "doc:readme", namespace="n" * 200)
    assert invalid.value.status == 422 and invalid.value.code == "validation_error"
    with pytest.raises(BastionaryError) as other:
        plain.check("user:someone-else", "viewer", "doc:readme")
    assert other.value.status == 403


def test_base_url_must_be_http(sdk_for):
    with pytest.raises(ValueError):
        BastionaryClient("file:///etc/passwd")
    with pytest.raises(ValueError):
        BastionaryClient("http://test", api_key="a", token="b")


def test_ok_false_without_error_is_an_error_and_redirects_are_refused():
    client = BastionaryClient("http://test", api_key="k",
                              transport=lambda m, u, h, b: (200, b'{"ok": false}'))
    with pytest.raises(BastionaryError) as caught:
        client.check("user:1", "viewer", "doc:a")
    assert caught.value.status == 200 and caught.value.code == "http_200"
    handler = next(x for x in BastionaryClient("http://test")._opener.handlers
                   if isinstance(x, urllib.request.HTTPRedirectHandler))
    assert handler.redirect_request(None, None, 302, "Found", {}, "http://elsewhere/") is None


class _FailingOpener:
    def __init__(self, error):
        self.error = error

    def open(self, request, timeout=None):
        raise self.error


@pytest.mark.parametrize("error, code", [
    (urllib.error.URLError(ConnectionRefusedError()), "network_error"),
    (urllib.error.URLError(TimeoutError()), "timeout"),
    (TimeoutError(), "timeout"),
    (ConnectionResetError(), "network_error"),
])
def test_network_failures_become_bastionary_errors(error, code):
    client = BastionaryClient("http://test", api_key="k")
    client._opener = _FailingOpener(error)
    with pytest.raises(BastionaryError) as caught:
        client.check("user:1", "viewer", "doc:a")
    assert caught.value.status == 0 and caught.value.code == code
    assert caught.value.__cause__ is error


@pytest.mark.parametrize("status, raw, code, message", [
    (403, b'{"ok": false, "error": "nope"}', "http_403", "request failed"),
    (403, b'{"ok": false, "error": {"code": 7, "message": ["x"]}}', "http_403", "request failed"),
    (422, b'{"detail": [{"loc": ["body"], "msg": "bad"}]}', "validation_error", "request failed"),
    (500, b'{"detail": {"why": "x"}}', "http_500", "request failed"),
])
def test_malformed_error_bodies_give_clean_messages(status, raw, code, message):
    client = BastionaryClient("http://test", api_key="k",
                              transport=lambda m, u, h, b: (status, raw))
    with pytest.raises(BastionaryError) as caught:
        client.check("user:1", "viewer", "doc:a")
    assert caught.value.code == code and caught.value.message == message
