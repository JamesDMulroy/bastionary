"""A signed inbound message is stored in the support queue, and a replayed or
retried delivery of the same svix-id is stored only once."""
import asyncio
import base64
import hashlib
import hmac
import json
import time

import models  # noqa: F401  (registers every table)
import pytest
from database import Base
from error_handlers import register_error_handlers
from fastapi import FastAPI
from models.contact import ContactMessageDB
from routers import resend_webhook as rw
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine
from sqlalchemy.pool import NullPool
from starlette.testclient import TestClient

from config import get_settings

KEY = b"0123456789abcdef0123456789abcdef"


@pytest.fixture
def env(tmp_path, monkeypatch):
    engine = create_async_engine(f"sqlite+aiosqlite:///{tmp_path / 'in.db'}", poolclass=NullPool)
    factory = async_sessionmaker(engine, expire_on_commit=False)

    async def setup():
        async with engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)
    asyncio.run(setup())
    monkeypatch.setattr(rw.database, "async_session", factory)
    monkeypatch.setattr(get_settings(), "resend_webhook_secret", "whsec_" + base64.b64encode(KEY).decode())
    app = FastAPI()
    register_error_handlers(app)
    app.include_router(rw.router)

    async def count():
        async with factory() as db:
            return (await db.execute(select(func.count()).select_from(ContactMessageDB))).scalar_one()
    return TestClient(app), lambda: asyncio.run(count())


def _post(client, msg_id, body):
    raw = json.dumps(body).encode()
    ts = str(int(time.time()))
    sig = base64.b64encode(hmac.new(KEY, f"{msg_id}.{ts}.".encode() + raw, hashlib.sha256).digest()).decode()
    return client.post("/resend/inbound", content=raw, headers={
        "svix-id": msg_id, "svix-timestamp": ts, "svix-signature": "v1," + sig,
        "content-type": "application/json"})


def test_inbound_is_stored_once_per_delivery(env):
    client, count = env
    body = {"type": "email.received", "data": {"from": "a@example.com", "subject": "Hi", "text": "hello"}}
    assert _post(client, "msg_1", body).status_code == 200
    assert count() == 1
    replay = _post(client, "msg_1", body)
    assert replay.status_code == 200 and replay.json()["data"]["duplicate"] is True
    assert count() == 1
    assert _post(client, "msg_2", body).status_code == 200
    assert count() == 2


def test_unsigned_inbound_stores_nothing(env):
    client, count = env
    r = client.post("/resend/inbound", json={"type": "email.received", "data": {}})
    assert r.status_code in (401, 403)
    assert count() == 0
