"""PayPal adapter (merge plan K6): API-verified webhooks, single licence path, full refunds only."""
import json
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace

import pytest
from sqlalchemy import select
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

import models  # noqa: F401 - registers every table
from database import Base
from models.app import App
from models.license import License
from models.user import User
from payments import paypal, processor, registry
from payments.base import EventType
from utils.errors import ValidationError

CFG = {"paypal": {"client_id": "cid", "client_secret": "csecret", "webhook_id": "WH1",
                  "products": {"widget": {"amount": "19.5", "currency": "usd", "name": "Widget"}}}}
HDRS = {"paypal-transmission-id": "t1", "paypal-transmission-time": datetime.now(timezone.utc).isoformat(),
        "paypal-transmission-sig": "sig", "paypal-cert-url": "https://evil.example/cert.pem",
        "paypal-auth-algo": "SHA256withRSA"}
P = paypal.PayPalProvider()


@pytest.fixture(autouse=True)
def _fresh_transmission_time():
    # PayPal refuses stale webhook times, so stamp each test, not the import.
    HDRS["paypal-transmission-time"] = datetime.now(timezone.utc).isoformat()


def _settings(providers=CFG):
    return SimpleNamespace(payment_providers=providers, stripe_secret_key="", stripe_webhook_secret="")


class FakeApi:
    def __init__(self, verify="SUCCESS", capture_status="REFUNDED"):
        self.calls = []
        self.verify = verify
        self.capture_status = capture_status

    async def __call__(self, provider, method, url, *, headers=None, json=None, data=None, auth=None):
        self.calls.append(SimpleNamespace(method=method, url=url, headers=headers or {}, json=json,
                                          data=data, auth=auth))
        if url.endswith("/v1/oauth2/token"):
            return {"access_token": "tok"}
        if url.endswith("/verify-webhook-signature"):
            return {"verification_status": self.verify}
        if url.endswith("/v2/checkout/orders"):
            return {"id": "ORDER1", "links": [{"rel": "approve", "href": "https://www.paypal.com/checkoutnow?token=ORDER1"}]}
        if "/capture" in url and method == "POST":
            return {"id": "ORDER1", "status": "COMPLETED"}
        if "/v2/payments/captures/" in url and method == "GET":
            return {"id": "CAP1", "status": self.capture_status, "custom_id": "u1|app1||standard"}
        return {}

    def urls(self):
        return [c.url for c in self.calls]


@pytest.fixture
def api(monkeypatch):
    fake = FakeApi()
    monkeypatch.setattr(paypal.http, "call", fake)
    return fake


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


def _body(eid, kind, resource):
    return json.dumps({"id": eid, "event_type": kind, "resource": resource}).encode()


MONEY = ("USD", "19.50")


def _unit(custom="u1|app1||standard", money=MONEY):
    return {"custom_id": custom, "amount": {"currency_code": money[0], "value": money[1]},
            "invoice_id": paypal.seal_invoice("csecret", custom, money)}


def _capture(cid="CAP1", status="COMPLETED", custom="u1|app1||standard"):
    return {"id": cid, "status": status, **_unit(custom)}


def _order(oid="ORDER1", units=None):
    return {"id": oid, "purchase_units": [_unit()] if units is None else units}


def _refund(capture="CAP1"):
    return {"id": "REF1", "status": "COMPLETED", "links": [
        {"rel": "up", "href": f"https://api.paypal.com/v2/payments/captures/{capture}"}]}


def test_registered_and_gated():
    assert "paypal" in registry.all_providers()
    assert P.is_available(_settings())
    assert not P.is_available(_settings({"paypal": {"client_id": "cid", "client_secret": "s"}}))


async def test_checkout_creates_an_order_with_compact_custom_id(api):
    res = await P.create_checkout(_settings(), product=SimpleNamespace(slug="widget", app_id="app1"),
                                  owner_id="u1", success_url="https://s.example/ok",
                                  cancel_url="https://s.example/no", tenant_id="t1", tier="pro")
    assert res.checkout_url.startswith("https://www.paypal.com/") and res.session_id == "ORDER1"
    order = next(c for c in api.calls if c.url.endswith("/v2/checkout/orders"))
    assert order.url.startswith("https://api-m.paypal.com/")
    unit = order.json["purchase_units"][0]
    assert unit["amount"] == {"currency_code": "USD", "value": "19.50"}
    assert unit["custom_id"] == "u1|app1|t1|pro"
    assert paypal.sealed_unit("csecret", unit) and not paypal.sealed_unit("other", unit)
    assert order.headers["Authorization"] == "Bearer tok"


async def test_sandbox_uses_the_sandbox_host(api):
    cfg = {"paypal": {**CFG["paypal"], "sandbox": True}}
    await P.create_checkout(_settings(cfg), product=SimpleNamespace(slug="widget", app_id="app1"),
                            owner_id="u1", success_url="https://s/ok", cancel_url="https://s/no")
    assert all(u.startswith("https://api-m.sandbox.paypal.com/") for u in api.urls())


@pytest.mark.parametrize("price", [{"amount": "0", "currency": "USD"}, {"amount": "abc", "currency": "USD"},
                                   {"amount": "5", "currency": "US"}, {"amount": "NaN", "currency": "USD"}])
async def test_bad_price_is_refused(api, price):
    cfg = {"paypal": {**CFG["paypal"], "products": {"w": price}}}
    with pytest.raises(ValidationError):
        await P.create_checkout(_settings(cfg), product=SimpleNamespace(slug="w", app_id="a"),
                                owner_id="u1", success_url="https://s/ok", cancel_url="https://s/no")


def test_custom_id_limits():
    assert paypal.unpack_custom_id(paypal.pack_custom_id("u", "p", None, "standard")) == {
        "owner_id": "u", "product_id": "p", "tenant_id": None, "tier": "standard"}
    with pytest.raises(ValidationError):
        paypal.pack_custom_id("u|x", "p", None, "standard")
    with pytest.raises(ValidationError):
        paypal.pack_custom_id("u" * 100, "p" * 30, None, "standard")
    assert paypal.unpack_custom_id("garbage") == {}


async def test_webhook_is_verified_by_paypal_and_cert_url_is_never_fetched(api):
    ev = await P.parse_webhook(_settings(), _body("WH-1", "PAYMENT.CAPTURE.COMPLETED", _capture()), HDRS)
    assert ev.handled and ev.event_type == EventType.PURCHASE
    verify = next(c for c in api.calls if c.url.endswith("/verify-webhook-signature"))
    assert verify.json["webhook_id"] == "WH1" and verify.json["webhook_event"]["id"] == "WH-1"
    assert not any("evil.example" in u for u in api.urls())


async def test_failed_verification_or_missing_headers_is_unverified(api):
    api.verify = "FAILURE"
    ev = await P.parse_webhook(_settings(), _body("WH-1", "PAYMENT.CAPTURE.COMPLETED", _capture()), HDRS)
    assert not ev.handled
    api.verify = "SUCCESS"
    hdrs = {k: v for k, v in HDRS.items() if k != "paypal-transmission-sig"}
    ev = await P.parse_webhook(_settings(), _body("WH-1", "PAYMENT.CAPTURE.COMPLETED", _capture()), hdrs)
    assert not ev.handled
    ev = await P.parse_webhook(_settings(), b"not json", HDRS)
    assert not ev.handled


async def test_unreachable_paypal_is_unverified(monkeypatch):
    async def down(*a, **kw):
        raise ValidationError("PayPal could not be reached")

    monkeypatch.setattr(paypal.http, "call", down)
    ev = await P.parse_webhook(_settings(), _body("WH-1", "PAYMENT.CAPTURE.COMPLETED", _capture()), HDRS)
    assert not ev.handled


async def test_order_approved_captures_idempotently_and_makes_no_licence(api, db):
    ev = await P.parse_webhook(_settings(), _body("WH-2", "CHECKOUT.ORDER.APPROVED", _order()), HDRS)
    assert ev.handled and ev.event_type == EventType.IGNORED
    cap = next(c for c in api.calls if c.url.endswith("/v2/checkout/orders/ORDER1/capture"))
    assert cap.headers["PayPal-Request-Id"] == "capture-ORDER1"
    await processor.process_event(db, ev)
    assert (await db.execute(select(License))).scalars().all() == []


async def test_bad_order_id_is_not_put_in_a_url(api):
    ev = await P.parse_webhook(_settings(), _body("WH-2", "CHECKOUT.ORDER.APPROVED", _order("../x")), HDRS)
    assert ev.event_type == EventType.IGNORED
    assert not any("/capture" in u for u in api.urls())


async def test_one_sale_one_licence_then_full_refund_revokes(api, db):
    done = await P.parse_webhook(_settings(), _body("WH-3", "PAYMENT.CAPTURE.COMPLETED", _capture()), HDRS)
    assert done.update.provider_payment_id == "CAP1" and done.update.owner_id == "u1"
    await processor.process_event(db, done)
    replay = await P.parse_webhook(_settings(), _body("WH-3", "PAYMENT.CAPTURE.COMPLETED", _capture()), HDRS)
    await processor.process_event(db, replay)
    lics = (await db.execute(select(License))).scalars().all()
    assert len(lics) == 1 and lics[0].payment_provider == "paypal"
    ref = await P.parse_webhook(_settings(), _body("WH-4", "PAYMENT.CAPTURE.REFUNDED", _refund()), HDRS)
    assert ref.event_type == EventType.REFUND and ref.update.provider_payment_id == "CAP1"
    assert any(u == "https://api-m.paypal.com/v2/payments/captures/CAP1" for u in api.urls())
    res = await processor.process_event(db, ref)
    assert res["action"] == "license_revoked"


async def test_partial_refund_keeps_the_licence(api):
    api.capture_status = "PARTIALLY_REFUNDED"
    ev = await P.parse_webhook(_settings(), _body("WH-5", "PAYMENT.CAPTURE.REFUNDED", _refund()), HDRS)
    assert ev.event_type == EventType.IGNORED


async def test_refund_link_to_another_host_is_read_from_our_own_base(api):
    res = _refund()
    res["links"][0]["href"] = "https://evil.example/v2/payments/captures/CAP1"
    await P.parse_webhook(_settings(), _body("WH-6", "PAYMENT.CAPTURE.REFUNDED", res), HDRS)
    assert not any("evil.example" in u for u in api.urls())


def _forged(unit, **change):
    out = dict(unit, **{k: v for k, v in change.items() if k != "value"})
    if "value" in change:
        out["amount"] = dict(unit["amount"], value=change["value"])
    return out


FORGERIES = [{"custom_id": "u2|app1||standard"}, {"custom_id": "u1|app1||enterprise"},
             {"value": "0.01"}, {"amount": {"currency_code": "JPY", "value": "19.50"}},
             {"invoice_id": None}, {"invoice_id": "bst-" + "0" * 16 + "-" + "0" * 32},
             {"invoice_id": "INV-1"}]


@pytest.mark.parametrize("change", FORGERIES)
async def test_an_order_bastionary_did_not_seal_is_never_captured(api, change):
    order = _order(units=[_forged(_unit(), **change)])
    ev = await P.parse_webhook(_settings(), _body("WH-8", "CHECKOUT.ORDER.APPROVED", order), HDRS)
    assert ev.event_type == EventType.IGNORED
    assert not any("/capture" in u for u in api.urls())


@pytest.mark.parametrize("units", [[], [_unit(), _unit()], None])
async def test_an_order_without_exactly_one_sealed_unit_is_never_captured(api, units):
    order = {"id": "ORDER1"} if units is None else _order(units=units)
    ev = await P.parse_webhook(_settings(), _body("WH-8", "CHECKOUT.ORDER.APPROVED", order), HDRS)
    assert ev.event_type == EventType.IGNORED
    assert not any("/capture" in u for u in api.urls())


@pytest.mark.parametrize("change", FORGERIES)
async def test_a_capture_bastionary_did_not_seal_grants_nothing(api, change):
    cap = _forged(_capture(), **change)
    ev = await P.parse_webhook(_settings(), _body("WH-9", "PAYMENT.CAPTURE.COMPLETED", cap), HDRS)
    assert ev.event_type == EventType.IGNORED


async def test_capture_without_owner_or_not_completed_is_ignored(api):
    for cap in (_capture(custom="bad"), _capture(status="PENDING")):
        ev = await P.parse_webhook(_settings(), _body("WH-7", "PAYMENT.CAPTURE.COMPLETED", cap), HDRS)
        assert ev.event_type == EventType.IGNORED


async def test_refund_and_unsupported_operations(api):
    await P.refund(_settings(), provider_payment_id="CAP1")
    assert api.urls()[-1] == "https://api-m.paypal.com/v2/payments/captures/CAP1/refund"
    with pytest.raises(ValidationError):
        await P.refund(_settings(), provider_payment_id="../CAP1")
    with pytest.raises(NotImplementedError):
        await P.cancel_subscription(_settings(), provider_subscription_id="S1")


async def test_a_stale_or_undated_transmission_is_unverified_without_calling_paypal(api):
    api.verify = "SUCCESS"
    body = _body("WH-1", "PAYMENT.CAPTURE.COMPLETED", _capture())
    old = (datetime.now(timezone.utc) - timedelta(seconds=600)).isoformat()
    for stamp in (old, "2026-12-27T00:00:00", "not a time"):
        ev = await P.parse_webhook(_settings(), body, {**HDRS, "paypal-transmission-time": stamp})
        assert not ev.handled
    assert not [c for c in api.calls if c.url.endswith("/verify-webhook-signature")]
