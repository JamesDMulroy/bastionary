"""Coinbase Commerce adapter (merge plan K6): one-time crypto charges only."""
import hashlib
import hmac
import json
from types import SimpleNamespace

import pytest

import payments  # noqa: F401 - registers the adapters
from payments import coinbase, registry
from payments.base import EventType
from utils.errors import ValidationError

SECRET = "cc_shared_secret"
CFG = {"coinbase": {"api_key": "cc_key", "webhook_secret": SECRET,
                    "products": {"widget": {"amount": "19.00", "currency": "usd",
                                            "name": "Widget licence"}}}}
META = {"owner_id": "u1", "product_id": "app1", "tenant_id": "t1", "tier": "standard"}


def _settings(providers=CFG):
    return SimpleNamespace(payment_providers=providers, stripe_secret_key="", stripe_webhook_secret="")


def _evt(kind, data, eid="ev_1"):
    return {"id": 1, "event": {"id": eid, "type": kind, "data": data}}


def _parse(body, secret=SECRET):
    raw = json.dumps(body).encode()
    sig = hmac.new(secret.encode(), raw, hashlib.sha256).hexdigest()
    return P.parse_webhook(_settings(), raw, {"x-cc-webhook-signature": sig})


P = coinbase.CoinbaseProvider()


def test_registered_one_time_only():
    entry = {p["name"]: p for p in registry.list_providers(_settings())}["coinbase"]
    assert entry["available"] is True
    assert entry["supports"] == {"checkout": True, "portal": False, "refund": False,
                                 "subscriptions": False}
    assert not P.is_available(_settings({"coinbase": {"api_key": "k"}}))


@pytest.mark.parametrize("headers", [{}, {"x-cc-webhook-signature": "ab"}])
def test_bad_signature_is_unverified(headers):
    raw = json.dumps(_evt("charge:confirmed", {"id": "c1", "metadata": META})).encode()
    ev = P.parse_webhook(_settings(), raw, headers)
    assert ev.handled is False and ev.event_id == ""


def test_wrong_secret_rejected():
    assert _parse(_evt("charge:confirmed", {"id": "c1", "metadata": META}), secret="x").handled is False


@pytest.mark.parametrize("kind", ["charge:confirmed", "charge:resolved"])
def test_settled_charge_is_a_purchase(kind):
    ev = _parse(_evt(kind, {"id": "c1", "code": "ABC", "metadata": META}))
    assert ev.handled and ev.event_type == EventType.PURCHASE and ev.event_id == "ev_1"
    u = ev.update
    assert (u.owner_id, u.product_id, u.tenant_id, u.provider_payment_id) == ("u1", "app1", "t1", "c1")
    assert u.purchase_type == "one_time" and ev.raw_type == kind


@pytest.mark.parametrize("kind", ["charge:created", "charge:pending", "charge:failed",
                                  "charge:delayed"])
def test_unsettled_charges_ignored(kind):
    assert _parse(_evt(kind, {"id": "c1", "metadata": META})).event_type == EventType.IGNORED


def test_ownerless_charge_ignored_and_bad_json_unverified():
    assert _parse(_evt("charge:confirmed", {"id": "c1"})).event_type == EventType.IGNORED
    raw = b"[1,"
    sig = hmac.new(SECRET.encode(), raw, hashlib.sha256).hexdigest()
    assert P.parse_webhook(_settings(), raw, {"x-cc-webhook-signature": sig}).handled is False


@pytest.fixture
def calls(monkeypatch):
    seen = []

    async def fake(provider, method, url, **kw):
        seen.append((method, url, kw))
        return {"data": {"id": "c9", "hosted_url": "https://commerce.coinbase.com/pay/c9"}}

    monkeypatch.setattr(coinbase.http, "call", fake)
    return seen


async def test_checkout_charge(calls):
    res = await P.create_checkout(_settings(), product=SimpleNamespace(slug="widget", app_id="app1"),
                                  owner_id="u1", success_url="https://a/ok", cancel_url="https://a/no",
                                  tenant_id="t1")
    assert (res.checkout_url, res.session_id, res.provider) == (
        "https://commerce.coinbase.com/pay/c9", "c9", "coinbase")
    method, url, kw = calls[0]
    assert (method, url) == ("POST", "https://api.commerce.coinbase.com/charges")
    assert kw["headers"]["X-CC-Api-Key"] == "cc_key"
    body = kw["json"]
    assert body["pricing_type"] == "fixed_price"
    assert body["local_price"] == {"amount": "19.00", "currency": "USD"}
    assert body["name"] == "Widget licence"
    assert body["metadata"] == {"owner_id": "u1", "product_id": "app1", "tenant_id": "t1",
                                "tier": "standard"}
    assert (body["redirect_url"], body["cancel_url"]) == ("https://a/ok", "https://a/no")


@pytest.mark.parametrize("product", [{}, {"amount": "abc", "currency": "USD"},
                                     {"amount": "0", "currency": "USD"},
                                     {"amount": "5.00", "currency": "DOLLARS"}])
async def test_bad_price_refused(calls, product):
    cfg = {"coinbase": dict(CFG["coinbase"], products={"w": product} if product else {})}
    with pytest.raises(ValidationError):
        await P.create_checkout(_settings(cfg), product=SimpleNamespace(slug="w", app_id="a"),
                                owner_id="u1", success_url="https://a", cancel_url="https://a")
    assert calls == []


async def test_no_portal_refund_or_cancel():
    for fn, kw in ((P.create_portal, {"provider_customer_id": "x", "return_url": "https://a"}),
                   (P.refund, {"provider_payment_id": "c1"}),
                   (P.cancel_subscription, {"provider_subscription_id": "s"})):
        with pytest.raises(NotImplementedError):
            await fn(_settings(), **kw)
