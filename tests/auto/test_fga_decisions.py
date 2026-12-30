"""FGA decision log and its JSONL / CEF export (merge plan W10)."""

import json
from datetime import UTC, datetime, timedelta
from types import SimpleNamespace

import commands.definitions  # noqa: F401 -- register the real command handlers
import models  # noqa: F401
import pytest
from authz_engine.persistence import DecisionLog
from database import Base, get_db
from fastapi import FastAPI
from httpx import ASGITransport, AsyncClient
from models.user import User
from routers import authz_v1, execute, fga
from services import audit as audit_svc
from services import fga_decisions as fd
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

TUPLE = {"object_type": "doc", "object_id": "readme", "relation": "viewer",
         "subject_type": "user", "subject_id": "al"}
CHECK = {"subject": "user:al", "action": "viewer", "resource": "doc:readme"}
ROW = {"id": 1, "timestamp": "2026-12-27T10:00:00", "namespace": "default",
       "subject": "user:a|b", "action": "view=x", "resource": "doc:1\nnext",
       "allowed": False, "matched_by": None, "reason": "no path\\here",
       "actor": "u1", "api_key_id": "k1", "latency_ms": 1.5}


def test_jsonl_is_one_sorted_compact_object_per_line():
    out = fd.to_jsonl([ROW, {**ROW, "id": 2}])
    lines = out.splitlines()
    assert len(lines) == 2 and out.endswith("\n")
    assert json.loads(lines[0]) == ROW and lines[0].startswith('{"action":')


def test_cef_escapes_header_and_extension():
    line = fd.to_cef([ROW]).rstrip("\n")
    assert line.startswith("CEF:0|Bastionary|Bastionary|1|deny|authorization denied|7|")
    assert "suser=user:a|b" in line          # pipes are literal in extensions
    assert "act=view\\=x" in line and "cs2=doc:1\\nnext" in line
    assert "reason=no path\\\\here" in line and "outcome=failure" in line
    assert "rt=1798365600000" in line and "cs4=k1" in line and "cfp1=1.5" in line
    allowed = fd.to_cef([{**ROW, "allowed": True}])
    assert "|allow|authorization allowed|3|" in allowed and "outcome=success" in allowed


@pytest.fixture
async def env():
    engine = create_async_engine("sqlite+aiosqlite:///:memory:")
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    factory = async_sessionmaker(engine, expire_on_commit=False)
    keys = {}
    async with factory() as db:
        root = User(email="root@decisions.invalid", username="root",
                    password_hash="synthetic-not-a-credential", is_active=True, is_superadmin=True)
        db.add(root)
        await db.flush()
        for name, scopes in (("full", []), ("auditor", ["auditor"]), ("decision", ["decision-only"])):
            keys[name] = await audit_svc.create_api_key(db, root.id, name=name, scopes=scopes)
        await db.commit()
        keys["root_id"] = str(root.id)

    app = FastAPI()
    for r in (fga.router, authz_v1.router):
        app.include_router(r, prefix="/api")
    app.include_router(execute.router, prefix="/api/v1")

    async def _db():
        async with factory() as session:
            try:
                yield session
                await session.commit()
            except Exception:
                await session.rollback()
                raise

    app.dependency_overrides[get_db] = _db
    client = AsyncClient(transport=ASGITransport(app=app), base_url="http://test")
    yield client, keys, factory
    await client.aclose()
    await engine.dispose()


def _h(keys, name):
    return {"X-API-Key": keys[name]["key"]}


async def test_every_check_path_is_logged_with_who_asked(env):
    client, keys, _ = env
    full = _h(keys, "full")
    assert (await client.post("/api/fga/write", json=TUPLE, headers=full)).status_code == 200
    assert (await client.post("/api/authz/v1/check", json=CHECK, headers=_h(keys, "decision"))).status_code == 200
    batch = {"checks": [CHECK, {**CHECK, "subject": "user:bo"}]}
    assert (await client.post("/api/authz/v1/batch-check", json=batch, headers=full)).status_code == 200
    assert (await client.post("/api/fga/check", json=TUPLE, headers=full)).status_code == 200
    out = (await client.post("/api/v1/execute", json={"command": "FGA.CHECK", "params": TUPLE},
                             headers=full)).json()
    assert out["ok"] is True

    r = await client.get("/api/fga/decisions", headers=full)
    assert r.status_code == 200
    rows = r.json()["data"]["decisions"]
    assert len(rows) == 5 and r.json()["data"]["next_before"] is None
    assert [x["id"] for x in rows] == sorted((x["id"] for x in rows), reverse=True)
    oldest = rows[-1]
    assert oldest["api_key_id"] == keys["decision"]["key_id"] and oldest["allowed"] is True
    assert oldest["actor"] == keys["root_id"] and oldest["latency_ms"] >= 0
    assert rows[0]["api_key_id"] is None  # the command path carries no key id
    assert all("context" not in x for x in rows)

    denied = (await client.get("/api/fga/decisions", params={"allowed": "false"}, headers=full)).json()
    assert [x["subject"] for x in denied["data"]["decisions"]] == ["user:bo"]
    page = (await client.get("/api/fga/decisions", params={"limit": 2}, headers=full)).json()["data"]
    older = (await client.get("/api/fga/decisions", params={"limit": 2, "before": page["next_before"]},
                              headers=full)).json()["data"]
    assert len(page["decisions"]) == 2 and older["decisions"][0]["id"] < page["decisions"][-1]["id"]

    jsonl = await client.get("/api/fga/decisions/export", headers=full)
    assert jsonl.status_code == 200 and jsonl.headers["content-type"].startswith("application/x-ndjson")
    assert len([json.loads(x) for x in jsonl.text.splitlines()]) == 5
    cef = await client.get("/api/fga/decisions/export", params={"format": "cef"}, headers=full)
    assert cef.text.count("CEF:0|Bastionary|") == 5
    bad = await client.get("/api/fga/decisions/export", params={"format": "xml"}, headers=full)
    assert bad.status_code == 422


async def test_only_log_readers_see_the_log(env):
    client, keys, _ = env
    assert (await client.get("/api/fga/decisions", headers=_h(keys, "auditor"))).status_code == 200
    assert (await client.get("/api/fga/decisions/export", headers=_h(keys, "auditor"))).status_code == 200
    assert (await client.get("/api/fga/decisions", headers=_h(keys, "decision"))).status_code == 403
    out = (await client.post("/api/v1/execute", json={"command": "FGA.DECISIONS", "params": {}},
                             headers=_h(keys, "decision"))).json()
    assert out["ok"] is False and out["error"]["code"] == "FORBIDDEN"
    assert (await client.get("/api/fga/decisions")).status_code == 401


async def test_retention_prune_and_off_switch(env, monkeypatch):
    client, keys, factory = env
    async with factory() as db:
        old = datetime.now(UTC).replace(tzinfo=None) - timedelta(days=40)
        db.add(DecisionLog(ts=old, namespace="default", subject="user:x", action="viewer",
                           resource="doc:1", allowed=False))
        await fd.record(db, namespace="default", subject="user:y", action="viewer",
                        resource="doc:1", allowed=True)
        await db.commit()
        assert await fd.prune(db, days=30) == 1
        await db.commit()
        real_get_settings = fd.get_settings
        monkeypatch.setattr(fd, "get_settings",
                            lambda: SimpleNamespace(fga_log_decisions=False, fga_decision_log_days=30))
        await fd.record(db, namespace="default", subject="user:z", action="viewer",
                        resource="doc:1", allowed=True)
        await db.commit()
        assert (await db.execute(select(func.count(DecisionLog.id)))).scalar() == 1
    monkeypatch.setattr(fd, "get_settings", real_get_settings)
    sweep = await client.post("/api/fga/sweep-expired", headers=_h(keys, "full"))
    assert sweep.status_code == 200 and sweep.json()["data"]["decisions_pruned"] == 0
