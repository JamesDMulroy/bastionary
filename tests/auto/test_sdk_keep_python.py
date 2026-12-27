"""The Python Keep client in sdk/python against the real Keep routes (Keep piece 10).

The client takes the same transport callable as the access client, so these
tests drive it through Starlette's TestClient instead of a network socket.
"""
import sys
from contextlib import asynccontextmanager
from pathlib import Path

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "sdk" / "python"))

import models  # noqa: E402,F401
from config import get_settings  # noqa: E402
from database import Base, get_db  # noqa: E402
from middleware.auth import require_user  # noqa: E402
from models.user import User  # noqa: E402
from routers.keep_realtime import router as realtime_router  # noqa: E402
from routers.keep_search import router as search_router  # noqa: E402
from routers.keep_shares import router as shares_router  # noqa: E402
from routers.keep_storage import router as storage_router  # noqa: E402
from routers.keep_sync import router as sync_router  # noqa: E402
from services import keep_storage  # noqa: E402

from bastionary_authz import BastionaryError, KeepClient  # noqa: E402


def _app() -> FastAPI:
    state = {}

    @asynccontextmanager
    async def lifespan(app):
        engine = create_async_engine("sqlite+aiosqlite:///:memory:")
        async with engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)
        factory = async_sessionmaker(engine, expire_on_commit=False)
        async with factory() as db:
            state["user"] = User(email="owner@keep-sdk.invalid", username="keep-sdk",
                                 password_hash="synthetic-not-a-credential", is_active=True)
            state["friend"] = User(email="friend@keep-sdk.invalid", username="keep-sdk-friend",
                                   password_hash="synthetic-not-a-credential", is_active=True)
            db.add_all([state["user"], state["friend"]])
            await db.commit()
            await db.refresh(state["user"])
            await db.refresh(state["friend"])
        state["factory"] = factory
        yield
        await engine.dispose()

    app = FastAPI(lifespan=lifespan)
    for r in (storage_router, sync_router, search_router, realtime_router, shares_router):
        app.include_router(r, prefix="/api/keep/v1")

    async def _db():
        async with state["factory"]() as session:
            yield session

    app.dependency_overrides[get_db] = _db
    app.dependency_overrides[require_user] = lambda: state["user"]
    app.state.users = state
    return app


@pytest.fixture
def keep(tmp_path, monkeypatch):
    get_settings.cache_clear()
    settings = get_settings()
    monkeypatch.setattr(settings, "keep_max_object_bytes", 1024 * 1024)
    monkeypatch.setattr(settings, "keep_storage_quota_bytes", 0)
    monkeypatch.setattr(keep_storage, "get_backend", lambda: keep_storage.LocalBackend(tmp_path))
    app = _app()
    tc = TestClient(app)
    tc.__enter__()
    seen = []

    def transport(method, url, headers, body):
        seen.append((method, url, dict(headers), body))
        r = tc.request(method, url, headers=headers, content=body)
        return r.status_code, r.content

    client = KeepClient("http://test", token="synthetic-token", transport=transport)
    client.seen = seen
    client.uid = str(app.state.users["user"].id)
    client.friend_id = str(app.state.users["friend"].id)
    yield client
    tc.__exit__(None, None, None)
    get_settings.cache_clear()


def test_storage_round_trip_sends_bytes_and_token(keep):
    put = keep.put_object("photos", "2026/cat one.png", b"\x89PNG\x00raw", content_type="image/png")
    assert put["size"] == 8
    method, url, headers, body = keep.seen[0]
    assert (method, body) == ("PUT", b"\x89PNG\x00raw")
    assert url == "http://test/api/keep/v1/storage/photos/2026/cat%20one.png"
    assert headers["Content-Type"] == "image/png"
    assert headers["Authorization"] == "Bearer synthetic-token"
    assert keep.get_object("photos", "2026/cat one.png") == b"\x89PNG\x00raw"
    listed = keep.list_keys("photos", prefix="2026/")
    assert [i["key"] for i in listed["items"]] == ["2026/cat one.png"]
    assert listed["next_cursor"] is None
    assert isinstance(keep.usage(), dict)
    assert keep.delete_object("photos", "2026/cat one.png") is None
    with pytest.raises(BastionaryError) as missing:
        keep.get_object("photos", "2026/cat one.png")
    assert missing.value.status == 404


def test_bad_names_raise_the_server_code(keep):
    with pytest.raises(BastionaryError) as bad:
        keep.pull("Bad Name")
    assert (bad.value.status, bad.value.code) == (400, "BAD_NAME")


def test_query_values_are_encoded_not_spliced(keep):
    keep.list_keys("photos", prefix="a&tenant=someone-else")
    url = keep.seen[0][1]
    assert "tenant=" not in url
    assert "prefix=a%26tenant%3Dsomeone-else" in url


def test_tenant_is_sent_on_every_call(keep):
    keep.tenant = keep.uid
    keep.state("notes")
    assert f"tenant={keep.uid}" in keep.seen[0][1]


def test_sync_push_pull_state_and_retry(keep):
    delta = {"id": "d1", "entity_id": "e1", "op": "upsert",
             "payload": {"value": "one"}, "client_ts": "2026-01-01T00:00:00Z"}
    assert keep.push("notes", "client-1", [delta])["accepted"] == 1
    assert keep.push("notes", "client-1", [delta])["duplicates"] == 1
    since = keep.pull("notes", cursor=0, limit=10)
    assert since["deltas"][0]["entity_id"] == "e1"
    assert keep.state("notes", entity_id="e1")["entities"][0]["payload"] == {"value": "one"}


def test_search_index_query_and_remove(keep):
    keep.index("notes", "doc-1", {"title": "Green apple"})
    assert keep.search("notes", "apple")["hits"][0]["doc_id"] == "doc-1"
    assert keep.unindex("notes", "doc-1") is None
    with pytest.raises(BastionaryError) as gone:
        keep.unindex("notes", "doc-1")
    assert gone.value.status == 404


def test_presence_reads_own_tenant(keep):
    assert keep.presence()["tenant"] == keep.uid


def test_path_segments_cannot_escape_the_bucket(keep):
    with pytest.raises(ValueError):
        keep.put_object("photos/../other", "k", b"x")
    with pytest.raises(ValueError):
        keep.get_object("photos", "../other/k")
    with pytest.raises(ValueError):
        keep.get_object("photos", 42)


def test_share_list_and_unshare(keep):
    from urllib.parse import parse_qs, urlsplit
    friend = keep.friend_id
    made = keep.share("bucket", "photos", friend, "read")
    assert made == {"kind": "bucket", "name": "photos", "user_id": friend, "relation": "read"}
    method, url, headers, body = keep.seen[-1]
    assert (method, url) == ("POST", "http://test/api/keep/v1/shares")
    assert headers["Content-Type"] == "application/json"
    everything = keep.share("all", None, friend, "write")
    assert everything["kind"] == "all" and everything["name"] is None
    listed = keep.shares()
    assert sorted(i["kind"] for i in listed["items"]) == ["all", "bucket"]
    assert listed["next_cursor"] is None
    assert keep.unshare("bucket", "photos", friend, "read") == {"deleted": True}
    method, url, _, body = keep.seen[-1]
    assert method == "DELETE" and body is None
    q = parse_qs(urlsplit(url).query)
    assert q == {"kind": ["bucket"], "name": ["photos"], "user_id": [friend], "relation": ["read"]}
    assert keep.unshare("all", None, friend, "write") == {"deleted": True}
    assert "name" not in parse_qs(urlsplit(keep.seen[-1][1]).query)
    assert keep.shares()["items"] == []


def test_shares_never_send_tenant(keep):
    keep.tenant = "someone-else"
    keep.shares()
    assert "tenant" not in keep.seen[-1][1]


def test_share_errors_carry_the_keep_code(keep):
    with pytest.raises(BastionaryError) as err:
        keep.share("bucket", "photos", keep.uid, "read")
    assert (err.value.status, err.value.code) == (400, "BAD_REQUEST")
