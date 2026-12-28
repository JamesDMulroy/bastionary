"""POST /api/payments/webhook/{provider} (merge plan K7): status codes and exactly-once."""
import models  # noqa: F401 - registers every table
import payments  # noqa: F401 - registers the adapters
import pytest
from database import Base, get_db
from fastapi import FastAPI
from httpx import ASGITransport, AsyncClient
from models.app import App
from models.license import License
from models.user import User
from payments import processor, registry
from payments.base import EventType, LicenseUpdate, NormalizedEvent, PaymentProvider, unverified
from payments.routes import MAX_BODY, router
from sqlalchemy import select
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from config import get_settings

URL = "/api/payments/webhook/fakepay"


class FakePay(PaymentProvider):
    """Accepts a body only when the x-fake header says 'good'; the body is the event id."""
    name = "fakepay"
    display_name = "Fake"

    def is_available(self, settings):
        return bool(self.creds(settings))

    async def create_checkout(self, settings, **kw):
        raise NotImplementedError

    def parse_webhook(self, settings, payload, headers):
        if headers.get("x-fake") != "good":
            return unverified(self.name)
        return NormalizedEvent(self.name, payload.decode(), EventType.PURCHASE, raw_type="sale",
                               update=LicenseUpdate(product_id="app1", owner_id="u1",
                                                    provider_payment_id="pay_" + payload.decode()))


class AsyncPay(FakePay):
    """An adapter that verifies through the provider's API answers a coroutine."""
    name = "asyncpay"

    async def parse_webhook(self, settings, payload, headers):  # type: ignore[override]
        return FakePay.parse_webhook(self, settings, payload, headers)


@pytest.fixture(autouse=True)
def fake_providers(monkeypatch):
    saved = registry.all_providers()
    registry.register(FakePay)
    registry.register(AsyncPay)
    monkeypatch.setattr(get_settings(), "payment_providers", {"fakepay": {"k": 1}, "asyncpay": {"k": 1}})
    yield
    registry._PROVIDERS.clear()
    registry._PROVIDERS.update(saved)


@pytest.fixture
async def db():
    engine = create_async_engine("sqlite+aiosqlite:///:memory:")
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    Session = async_sessionmaker(engine, expire_on_commit=False)
    async with Session() as session:
        session.add(App(id="app1", name="App", slug="app"))
        session.add(User(id="u1", username="u1", email="u1@example.test", password_hash="x"))
        await session.flush()
        yield session
    await engine.dispose()


@pytest.fixture
def client(db):
    app = FastAPI()
    app.include_router(router, prefix="/api")

    async def _db():
        yield db

    app.dependency_overrides[get_db] = _db
    return AsyncClient(transport=ASGITransport(app=app), base_url="http://t")


async def _count(db):
    return len((await db.execute(select(License))).scalars().all())


async def test_verified_event_makes_one_licence_and_replay_is_a_no_op(client, db):
    for _ in range(2):
        r = await client.post(URL, content=b"evt1", headers={"X-Fake": "good"})
        assert r.status_code == 200 and r.json() == {"received": True}
    assert await _count(db) == 1


async def test_async_adapter_is_awaited(client, db):
    r = await client.post("/api/payments/webhook/asyncpay", content=b"evt2", headers={"x-fake": "good"})
    assert r.status_code == 200
    assert await _count(db) == 1


async def test_bad_signature_is_400_and_changes_nothing(client, db):
    r = await client.post(URL, content=b"evt1", headers={"x-fake": "forged"})
    assert r.status_code == 400
    assert "evt1" not in r.text
    assert await _count(db) == 0


async def test_unknown_provider_is_404(client):
    r = await client.post("/api/payments/webhook/nopay", content=b"x")
    assert r.status_code == 404


async def test_registered_but_unconfigured_provider_is_404(client, monkeypatch):
    monkeypatch.setattr(get_settings(), "payment_providers", {})
    r = await client.post(URL, content=b"evt1", headers={"x-fake": "good"})
    assert r.status_code == 404


async def test_oversized_body_is_413(client, db):
    r = await client.post(URL, content=b"x" * (MAX_BODY + 1), headers={"x-fake": "good"})
    assert r.status_code == 413
    assert await _count(db) == 0


async def test_processing_failure_is_500_so_the_provider_retries(client, db, monkeypatch):
    async def boom(db, event):
        raise RuntimeError("database away")

    monkeypatch.setattr(processor, "process_event", boom)
    r = await client.post(URL, content=b"evt1", headers={"x-fake": "good"})
    assert r.status_code == 500
    assert "database away" not in r.text
