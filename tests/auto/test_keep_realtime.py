"""Keep realtime socket: first-frame auth, tenant-scoped channels, sharing,
size limits and closing on session revocation."""

import asyncio
import time
from datetime import datetime, timedelta, timezone

import pytest
from fastapi import FastAPI
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine
from sqlalchemy.pool import NullPool
from starlette.testclient import TestClient
from starlette.websockets import WebSocketDisconnect

import models  # noqa: F401  (registers every table)
from database import Base
from models.user import Session, User
from routers import keep_realtime
from services import fga_service
from services.revocation_hub import publish_session_revoked
from utils.security import create_access_token


def _future():
    return datetime.now(timezone.utc).replace(tzinfo=None) + timedelta(days=1)


@pytest.fixture
def env(tmp_path, monkeypatch):
    engine = create_async_engine(f"sqlite+aiosqlite:///{tmp_path / 'rt.db'}", poolclass=NullPool)
    factory = async_sessionmaker(engine, expire_on_commit=False)
    ids = {}

    async def setup():
        async with engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)
        async with factory() as db:
            for name in ("owner", "other", "off"):
                user = User(email=f"{name}@realtime.invalid", username=name,
                            password_hash="synthetic-not-a-credential", is_active=name != "off")
                db.add(user)
                await db.flush()
                session = Session(user_id=user.id, refresh_token_hash=f"synthetic-{name}",
                                  expires_at=_future(), revoked=False)
                db.add(session)
                await db.flush()
                ids[name] = (str(user.id), str(session.id))
            await db.commit()

    asyncio.run(setup())
    monkeypatch.setattr(keep_realtime, "session_factory", lambda: factory())
    keep_realtime.hub.channels.clear()
    keep_realtime.hub.sockets.clear()

    app = FastAPI()
    app.include_router(keep_realtime.router)

    @app.post("/_revoke/{name}")
    async def revoke(name: str):
        user_id, sid = ids[name]
        await publish_session_revoked(sid, user_id)
        return {"ok": True}

    def token(name, **extra):
        user_id, sid = ids[name]
        return create_access_token(user_id, extra={"sid": sid, **extra})

    def run(coro):
        return asyncio.run(coro)

    async def share(owner, other, channel, relation):
        async with factory() as db:
            await fga_service.write_tuple(
                db, object_type="keep_bucket", object_id=f"channel:{channel}", relation=relation,
                subject_type="user", subject_id=ids[other][0], namespace=f"keep:{ids[owner][0]}")
            await db.commit()

    async def unshare(owner, other, channel, relation):
        async with factory() as db:
            await fga_service.delete_tuple(
                db, object_type="keep_bucket", object_id=f"channel:{channel}", relation=relation,
                subject_type="user", subject_id=ids[other][0], namespace=f"keep:{ids[owner][0]}")
            await db.commit()

    async def disable(name):
        async with factory() as db:
            user = await db.get(User, ids[name][0])
            user.is_active = False
            await db.commit()

    async def mark_revoked(name):
        async with factory() as db:
            session = await db.get(Session, ids[name][1])
            session.revoked = True
            await db.commit()

    with TestClient(app) as client:
        yield {"client": client, "token": token, "ids": ids, "run": run,
               "share": share, "unshare": unshare, "disable": disable,
               "mark_revoked": mark_revoked}
    keep_realtime.hub.channels.clear()
    keep_realtime.hub.sockets.clear()
    asyncio.run(engine.dispose())


def _open(env, name, **extra):
    ws = env["client"].websocket_connect("/realtime")
    sock = ws.__enter__()
    sock.send_json({"action": "auth", "token": env["token"](name, **extra)})
    ready = sock.receive_json()
    assert ready["type"] == "ready"
    return ws, sock


def _close_code(env, first_frame):
    with env["client"].websocket_connect("/realtime") as sock:
        if first_frame is not None:
            sock.send_json(first_frame)
        with pytest.raises(WebSocketDisconnect) as info:
            sock.receive_json()
    return info.value.code


def test_auth_refusals(env):
    assert _close_code(env, {"action": "subscribe", "channel": "x"}) == 4401
    assert _close_code(env, {"action": "auth", "token": "not-a-token"}) == 4401
    assert _close_code(env, {"action": "auth", "token": env["token"]("off")}) == 4401
    refresh = create_access_token(env["ids"]["owner"][0], extra={"sid": env["ids"]["owner"][1]},
                                  token_type="refresh")
    assert _close_code(env, {"action": "auth", "token": refresh}) == 4401
    assert _close_code(env, {"action": "auth", "token": env["token"]("owner", aud="client")}) == 4401
    no_sid = create_access_token(env["ids"]["owner"][0])
    assert _close_code(env, {"action": "auth", "token": no_sid}) == 4401
    env["run"](env["mark_revoked"]("other"))
    assert _close_code(env, {"action": "auth", "token": env["token"]("other")}) == 4401


def test_publish_subscribe_within_tenant(env):
    ws_a, a = _open(env, "owner")
    ws_b, b = _open(env, "owner")
    try:
        a.send_json({"action": "subscribe", "channel": "chat"})
        assert a.receive_json() == {"type": "ok", "action": "subscribe", "channel": "chat"}
        b.send_json({"action": "publish", "channel": "chat", "message": {"text": "hi"}})
        got = a.receive_json()
        owner_id = env["ids"]["owner"][0]
        assert got == {"channel": "chat", "tenant": owner_id, "message": {"text": "hi"}, "from": owner_id}
        assert b.receive_json()["type"] == "ok"
        a.send_json({"action": "subscribe", "channel": "Bad Name"})
        assert a.receive_json()["error"] == "BAD_NAME"
        a.send_json({"action": "publish", "channel": "chat", "message": "x" * (66 * 1024)})
        assert a.receive_json()["error"] == "TOO_LARGE"
        a.send_text("not json")
        assert a.receive_json()["error"] == "BAD_REQUEST"
    finally:
        ws_a.__exit__(None, None, None)
        ws_b.__exit__(None, None, None)


def test_tenants_isolated_and_sharing(env):
    owner_id = env["ids"]["owner"][0]
    ws_o, o = _open(env, "owner")
    ws_x, x = _open(env, "other")
    try:
        # Same channel name in the other user's own tenant is a different channel.
        x.send_json({"action": "subscribe", "channel": "chat"})
        assert x.receive_json()["type"] == "ok"
        o.send_json({"action": "publish", "channel": "chat", "message": 1})
        assert o.receive_json()["type"] == "ok"
        # Not shared yet: no access to the owner's tenant.
        x.send_json({"action": "subscribe", "channel": "chat", "tenant": owner_id})
        assert x.receive_json()["error"] == "FORBIDDEN"
        env["run"](env["share"]("owner", "other", "chat", "read"))
        x.send_json({"action": "subscribe", "channel": "chat", "tenant": owner_id})
        assert x.receive_json()["type"] == "ok"
        o.send_json({"action": "publish", "channel": "chat", "message": 2})
        assert o.receive_json()["type"] == "ok"
        got = x.receive_json()
        assert got["message"] == 2 and got["tenant"] == owner_id
        # Read is not write.
        x.send_json({"action": "publish", "channel": "chat", "tenant": owner_id, "message": 3})
        assert x.receive_json()["error"] == "FORBIDDEN"
    finally:
        ws_o.__exit__(None, None, None)
        ws_x.__exit__(None, None, None)


def test_bucket_share_does_not_open_channel(env):
    owner_id = env["ids"]["owner"][0]

    async def share_bucket():
        await env["share"]("owner", "other", "x", "read")

    env["run"](share_bucket())
    ws_x, x = _open(env, "other")
    try:
        x.send_json({"action": "subscribe", "channel": "chat", "tenant": owner_id})
        assert x.receive_json()["error"] == "FORBIDDEN"
    finally:
        ws_x.__exit__(None, None, None)


def test_revoked_session_closes_socket(env):
    ws, sock = _open(env, "owner")
    try:
        env["client"].post("/_revoke/other")  # another session: stays open
        sock.send_json({"action": "subscribe", "channel": "chat"})
        assert sock.receive_json()["type"] == "ok"
        env["client"].post("/_revoke/owner")
        with pytest.raises(WebSocketDisconnect) as info:
            while True:
                sock.receive_json()
        assert info.value.code == 4001
    finally:
        ws.__exit__(None, None, None)
    assert keep_realtime.hub.presence(env["ids"]["owner"][0]) == {}


def test_socket_cap_per_user(env, monkeypatch):
    monkeypatch.setattr(keep_realtime, "MAX_SOCKETS_PER_USER", 1)
    ws, sock = _open(env, "owner")
    try:
        code = _close_code(env, {"action": "auth", "token": env["token"]("owner")})
        assert code == 4429
    finally:
        ws.__exit__(None, None, None)


def test_unshare_ends_subscription_at_next_check(env, monkeypatch):
    monkeypatch.setattr(keep_realtime, "SESSION_CHECK_SECONDS", 0.2)
    owner_id = env["ids"]["owner"][0]
    env["run"](env["share"]("owner", "other", "chat", "read"))
    ws_x, x = _open(env, "other")
    try:
        x.send_json({"action": "subscribe", "channel": "chat", "tenant": owner_id})
        assert x.receive_json()["type"] == "ok"
        assert keep_realtime.hub.presence(owner_id) == {"chat": 1}
        env["run"](env["unshare"]("owner", "other", "chat", "read"))
        got = x.receive_json()
        while got.get("type") == "heartbeat":
            got = x.receive_json()
        assert got == {"type": "error", "error": "FORBIDDEN", "message": "access revoked",
                       "channel": "chat", "tenant": owner_id}
        assert keep_realtime.hub.presence(owner_id) == {}
    finally:
        ws_x.__exit__(None, None, None)


def test_disabled_user_socket_closes(env, monkeypatch):
    monkeypatch.setattr(keep_realtime, "SESSION_CHECK_SECONDS", 0.2)
    ws, sock = _open(env, "other")
    try:
        env["run"](env["disable"]("other"))
        with pytest.raises(WebSocketDisconnect) as info:
            while True:
                sock.receive_json()
        assert info.value.code == 4001
    finally:
        ws.__exit__(None, None, None)


def test_slow_socket_is_dropped_not_waited_on(monkeypatch):
    monkeypatch.setattr(keep_realtime, "MAX_QUEUED_BYTES", 100)

    async def scenario():
        hub = keep_realtime.ChannelHub()
        slow = keep_realtime.Conn(ws=None, user_id="u", session_id="s")
        fast = keep_realtime.Conn(ws=None, user_id="u", session_id="s2")
        key = ("t", "c")
        hub.add(slow, key)
        hub.add(fast, key)
        assert hub.deliver(key, {"m": "x" * 60}) == 2
        fast.queue.get_nowait()
        fast.queued_bytes = 0
        # The slow one now holds about 70 bytes; another frame passes its 100-byte cap.
        assert hub.deliver(key, {"m": "y" * 60}) == 1
        assert slow.dropped and slow.gone.is_set() and not fast.dropped
        assert hub.channels[key] == {fast}
        # A reply to a dropped socket returns at once instead of waiting.
        keep_realtime._reply(slow, {"type": "heartbeat"})
        assert slow.queue.qsize() == 1

    asyncio.run(scenario())


def test_flooding_frames_closes_socket(env, monkeypatch):
    monkeypatch.setattr(keep_realtime, "FRAME_BURST", 3)
    monkeypatch.setattr(keep_realtime, "FRAME_RATE", 0)
    ws, sock = _open(env, "owner")
    try:
        with pytest.raises(WebSocketDisconnect) as info:
            for _ in range(10):
                sock.send_text("not json")
                assert sock.receive_json()["error"] == "BAD_REQUEST"
        assert info.value.code == 4429
    finally:
        ws.__exit__(None, None, None)


def test_session_check_error_keeps_socket_open(env, monkeypatch):
    monkeypatch.setattr(keep_realtime, "SESSION_CHECK_SECONDS", 0.1)
    calls = []

    async def flaky(payload, ws):
        calls.append(1)
        if len(calls) == 1:
            raise RuntimeError("database blip")
        return True

    monkeypatch.setattr(keep_realtime, "_session_alive", flaky)
    ws_a, a = _open(env, "owner")
    ws_b, b = _open(env, "owner")
    try:
        a.send_json({"action": "subscribe", "channel": "chat"})
        assert a.receive_json()["type"] == "ok"
        deadline = time.time() + 5
        while len(calls) < 3 and time.time() < deadline:
            time.sleep(0.05)
        assert len(calls) >= 3
        b.send_json({"action": "publish", "channel": "chat", "message": "still here"})
        got = a.receive_json()
        while got.get("type") == "heartbeat":
            got = a.receive_json()
        assert got["message"] == "still here"
    finally:
        ws_a.__exit__(None, None, None)
        ws_b.__exit__(None, None, None)


def test_client_leaving_before_auth_is_not_an_error():
    """A client that disconnects before signing in must not make the server close twice."""

    class GoneSocket:
        closed = 0

        async def accept(self):
            pass

        async def receive_text(self):
            raise WebSocketDisconnect(code=1001)

        async def close(self, code=1000):
            self.closed += 1
            raise RuntimeError("Unexpected ASGI message 'websocket.close'")

    sock = GoneSocket()
    asyncio.run(keep_realtime.realtime(sock))
    assert sock.closed == 1
