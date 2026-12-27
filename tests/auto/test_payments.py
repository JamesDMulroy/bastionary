"""Payment providers (merge plan K5): registry, Stripe adapter, exactly-once processor."""
import hashlib
import hmac
import json
import time
from types import SimpleNamespace

import pytest
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

import models  # noqa: F401 - registers every table
import payments  # noqa: F401 - registers the adapters
from database import Base
from models.app import App
from models.license import License
from models.user import User
from payments import processor, registry
from payments.base import EventType, LicenseUpdate, NormalizedEvent
from payments.stripe import StripeProvider
from sales import stripe_api
from utils.errors import NotFoundError, ValidationError

WHSEC = "whsec_test_provider"
CFG = {"stripe": {"secret_key": "sk_test_x", "webhook_secret": WHSEC,
                  "products": {"widget": {"price_id": "price_123"},
                               "pro": {"price_id": "price_456", "recurring": True}}}}


def _settings(providers=CFG):
    return SimpleNamespace(payment_providers=providers, stripe_secret_key="",
                           stripe_webhook_secret="whsec_storefront")


def _signed(event: dict, secret=WHSEC):
    body = json.dumps(event).encode()
    t = str(int(time.time()))
    sig = hmac.new(secret.encode(), t.encode() + b"." + body, hashlib.sha256).hexdigest()
    return body, {"stripe-signature": f"t={t},v1={sig}"}


def _evt(eid, kind, obj):
    return {"id": eid, "type": kind, "data": {"object": obj}}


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


def _purchase(eid="evt_1", pi="pi_1", tenant=None, owner="u1"):
    return NormalizedEvent("stripe", eid, EventType.PURCHASE, update=LicenseUpdate(
        owner_id=owner, product_id="app1", tenant_id=tenant, provider_payment_id=pi,
        provider_customer_id="cus_1"))


def _refund(eid="evt_r", pi="pi_1", tenant=None):
    return NormalizedEvent("stripe", eid, EventType.REFUND, update=LicenseUpdate(
        tenant_id=tenant, provider_payment_id=pi, reason="refund"))


# --- registry ---------------------------------------------------------------

def test_registry_lists_and_gates():
    names = [p["name"] for p in registry.list_providers(_settings())]
    assert "stripe" in names
    stripe_row = next(p for p in registry.list_providers(_settings()) if p["name"] == "stripe")
    assert stripe_row["available"] and stripe_row["supports"]["refund"]
    with pytest.raises(NotFoundError):
        registry.get_provider("nope", _settings())
    with pytest.raises(ValidationError):
        registry.get_provider("stripe", _settings({}))
    assert registry.get_provider("stripe", _settings({}), require_available=False).name == "stripe"


# --- Stripe webhook parsing ---------------------------------------------------

def test_stripe_bad_or_missing_signature_is_unverified():
    p = StripeProvider()
    body, _ = _signed(_evt("evt_1", "charge.refunded", {"payment_intent": "pi_1"}))
    assert not p.parse_webhook(_settings(), body, {"stripe-signature": "t=1,v1=00"}).handled
    assert not p.parse_webhook(_settings(), body, {}).handled
    # the storefront secret does not open this endpoint
    body2, h2 = _signed(_evt("evt_1", "charge.refunded", {}), secret="whsec_storefront")
    assert not p.parse_webhook(_settings(), body2, h2).handled
    # no webhook secret configured: nothing verifies
    assert not p.parse_webhook(_settings({"stripe": {"secret_key": "sk"}}), *_signed({})).handled


def test_stripe_checkout_completed_maps_to_purchase():
    meta = {"owner_id": "u1", "product_id": "app1", "tenant_id": "", "tier": "pro"}
    body, h = _signed(_evt("evt_9", "checkout.session.completed", {
        "mode": "payment", "payment_status": "paid", "payment_intent": "pi_9",
        "customer": "cus_9", "metadata": meta}))
    ev = StripeProvider().parse_webhook(_settings(), body, h)
    assert ev.handled and ev.event_type == EventType.PURCHASE and ev.event_id == "evt_9"
    u = ev.update
    assert (u.owner_id, u.product_id, u.tenant_id, u.tier) == ("u1", "app1", None, "pro")
    assert (u.provider_payment_id, u.provider_customer_id) == ("pi_9", "cus_9")


def test_stripe_storefront_and_unpaid_sessions_are_ignored():
    p = StripeProvider()
    store = _signed(_evt("evt_s", "checkout.session.completed", {
        "mode": "payment", "payment_status": "paid", "metadata": {"product_slug": "widget"}}))
    assert p.parse_webhook(_settings(), *store).event_type == EventType.IGNORED
    unpaid = _signed(_evt("evt_u", "checkout.session.completed", {
        "mode": "payment", "payment_status": "unpaid", "metadata": {"owner_id": "u1"}}))
    assert p.parse_webhook(_settings(), *unpaid).event_type == EventType.IGNORED


def test_stripe_subscription_events():
    p = StripeProvider()
    sub = _signed(_evt("evt_a", "checkout.session.completed", {
        "mode": "subscription", "subscription": "sub_1",
        "metadata": {"owner_id": "u1", "product_id": "app1", "tenant_id": "t1"}}))
    ev = p.parse_webhook(_settings(), *sub)
    assert ev.event_type == EventType.SUBSCRIPTION_CREATED
    assert (ev.update.provider_subscription_id, ev.update.tenant_id) == ("sub_1", "t1")
    gone = p.parse_webhook(_settings(), *_signed(_evt("evt_b", "customer.subscription.deleted",
                                                      {"id": "sub_1", "metadata": {"tenant_id": "t1"}})))
    assert gone.event_type == EventType.SUBSCRIPTION_CANCELLED
    assert gone.update.provider_subscription_id == "sub_1"
    failed = p.parse_webhook(_settings(), *_signed(_evt("evt_c", "invoice.payment_failed",
                                                        {"subscription": "sub_1"})))
    assert failed.event_type == EventType.PAYMENT_FAILED


def test_stripe_only_a_full_refund_revokes():
    p = StripeProvider()
    part = p.parse_webhook(_settings(), *_signed(_evt("evt_p", "charge.refunded",
                                                      {"payment_intent": "pi_1", "refunded": False})))
    assert part.event_type == EventType.IGNORED
    full = p.parse_webhook(_settings(), *_signed(_evt("evt_f", "charge.refunded",
                                                      {"payment_intent": "pi_1", "refunded": True})))
    assert full.event_type == EventType.REFUND


async def test_stripe_cancel_refuses_a_bad_subscription_id():
    for bad in ("bad/../id", "", "sub_", "cus_123"):
        with pytest.raises(ValidationError):
            await StripeProvider().cancel_subscription(_settings(), provider_subscription_id=bad)


# --- Stripe checkout ----------------------------------------------------------

async def test_stripe_checkout_carries_owner_and_product(monkeypatch):
    calls = []

    async def fake_call(method, path, data=None, key=None):
        calls.append((method, path, data, key))
        return {"id": "cs_1", "url": "https://checkout.stripe.com/c/pay/cs_1"}

    monkeypatch.setattr(stripe_api, "_call", fake_call)
    product = SimpleNamespace(slug="pro", app_id="app1")
    res = await StripeProvider().create_checkout(
        _settings(), product=product, owner_id="u1", success_url="https://s.example/ok",
        cancel_url="https://s.example/no", tenant_id="t1")
    assert res.checkout_url.startswith("https://checkout.stripe.com/") and res.session_id == "cs_1"
    method, path, data, key = calls[0]
    assert (method, path, key) == ("POST", "/checkout/sessions", "sk_test_x")
    assert data["mode"] == "subscription"
    assert data["metadata"]["owner_id"] == "u1" and data["metadata"]["product_id"] == "app1"
    assert data["subscription_data"]["metadata"]["tenant_id"] == "t1"
    with pytest.raises(ValidationError):
        await StripeProvider().create_checkout(
            _settings(), product=SimpleNamespace(slug="unsold", app_id="app1"), owner_id="u1",
            success_url="https://s/ok", cancel_url="https://s/no")


# --- processor ----------------------------------------------------------------

async def test_purchase_creates_licence_once(db):
    first = await processor.process_event(db, _purchase())
    assert first["action"] == "license_created" and not first["already_processed"]
    assert "key" not in json.dumps(first)
    lic = await db.get(License, first["license_id"])
    assert (lic.user_id, lic.app_id, lic.payment_provider, lic.provider_payment_id,
            lic.provider_customer_id) == ("u1", "app1", "stripe", "pi_1", "cus_1")
    replay = await processor.process_event(db, _purchase())
    assert replay["already_processed"]
    resent = await processor.process_event(db, _purchase(eid="evt_2"))
    assert resent["action"] == "already_licensed" and resent["license_id"] == lic.id


async def test_unverified_and_ownerless_events_change_nothing(db):
    from payments.base import unverified
    assert not (await processor.process_event(db, unverified("stripe")))["handled"]
    assert (await processor.process_event(db, _purchase(owner="ghost")))["action"] == "skipped"
    assert (await processor.process_event(db, _purchase(eid="evt_x", owner=None)))["action"] == "skipped"


async def test_refund_revokes_and_is_tenant_scoped(db):
    made = await processor.process_event(db, _purchase(tenant="t1"))
    other = await processor.process_event(db, _refund(eid="evt_o", tenant="t2"))
    assert other["action"] == "skipped"
    assert (await db.get(License, made["license_id"])).status == "active"
    done = await processor.process_event(db, _refund(tenant="t1"))
    assert done["action"] == "license_revoked"
    assert (await db.get(License, made["license_id"])).status == "revoked"
    again = await processor.process_event(db, _refund(eid="evt_r2", tenant="t1"))
    assert again["action"] == "already_revoked"


async def test_payment_failed_is_recorded(db):
    sub = NormalizedEvent("stripe", "evt_s", EventType.SUBSCRIPTION_CREATED, update=LicenseUpdate(
        owner_id="u1", product_id="app1", purchase_type="subscription",
        provider_subscription_id="sub_1"))
    made = await processor.process_event(db, sub)
    lic = await db.get(License, made["license_id"])
    assert lic.purchase_type == "subscription" and lic.last_payment_failed_at is None
    fail = NormalizedEvent("stripe", "evt_f", EventType.PAYMENT_FAILED,
                           update=LicenseUpdate(provider_subscription_id="sub_1"))
    assert (await processor.process_event(db, fail))["action"] == "payment_failure_recorded"
    assert lic.last_payment_failed_at is not None


async def test_failed_effect_releases_the_claim(db, monkeypatch):
    from services import license as license_svc

    async def boom(*a, **k):
        raise RuntimeError("transient")

    real = license_svc.create_license
    monkeypatch.setattr(license_svc, "create_license", boom)
    with pytest.raises(RuntimeError):
        await processor.process_event(db, _purchase())
    monkeypatch.setattr(license_svc, "create_license", real)
    retry = await processor.process_event(db, _purchase())
    assert retry["action"] == "license_created"
