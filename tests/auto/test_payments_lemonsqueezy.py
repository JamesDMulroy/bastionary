"""Lemon Squeezy adapter (merge plan K6): signature check, event mapping, API calls."""
import hashlib
import hmac
import json
from types import SimpleNamespace

import pytest

import payments  # noqa: F401 - registers the adapters
from payments import lemonsqueezy, registry
from payments.base import EventType
from utils.errors import ValidationError

SECRET = "ls_signing_secret"
CFG = {"lemonsqueezy": {"api_key": "ls_key", "webhook_secret": SECRET, "store_id": "77",
                        "products": {"widget": {"variant_id": "101"},
                                     "pro": {"variant_id": "202", "recurring": True}}}}


def _settings(providers=CFG):
    return SimpleNamespace(payment_providers=providers, stripe_secret_key="", stripe_webhook_secret="")


def _signed(body: dict, secret=SECRET):
    raw = json.dumps(body).encode()
    return raw, {"x-signature": hmac.new(secret.encode(), raw, hashlib.sha256).hexdigest()}


def _sealed(custom, secret=SECRET):
    """Custom data as Bastionary's checkout signs it."""
    return dict(custom, sig=lemonsqueezy._sign(secret, custom))


ONE = _sealed({"owner_id": "u1", "product_id": "app1", "tenant_id": "", "tier": "pro",
               "purchase_type": "one_time", "variant_id": "101"})
SUB = _sealed({"owner_id": "u1", "product_id": "app1", "tenant_id": "", "tier": "pro",
               "purchase_type": "subscription", "variant_id": "202"})
PAID_101 = {"status": "paid", "first_order_item": {"variant_id": 101}}


def _evt(name, rid, attrs, custom=None):
    return {"meta": {"event_name": name, "custom_data": custom or {}},
            "data": {"type": "x", "id": rid, "attributes": attrs}}


P = lemonsqueezy.LemonSqueezyProvider()


def _parse(body, **kw):
    raw, headers = _signed(body, **kw)
    return P.parse_webhook(_settings(), raw, headers)


def test_registered_gated_and_honest_about_refunds():
    entry = {p["name"]: p for p in registry.list_providers(_settings())}["lemonsqueezy"]
    assert entry["available"] and entry["supports"]["checkout"] and entry["supports"]["portal"]
    assert entry["supports"]["refund"] is False
    assert not P.is_available(_settings({"lemonsqueezy": {"api_key": "k", "store_id": "1"}}))
    assert not P.is_available(_settings({"lemonsqueezy": {"api_key": "k", "webhook_secret": "s"}}))


@pytest.mark.parametrize("headers", [{}, {"x-signature": "00"}, {"x-signature": ""}])
def test_bad_signature_is_unverified(headers):
    raw = json.dumps(_evt("order_created", 1, {}, ONE)).encode()
    ev = P.parse_webhook(_settings(), raw, headers)
    assert ev.handled is False and ev.event_id == ""


def test_wrong_secret_and_missing_secret_rejected():
    body = _evt("order_created", 1, {"status": "paid"}, ONE)
    assert _parse(body, secret="other").handled is False
    raw, headers = _signed(body)
    no_secret = _settings({"lemonsqueezy": {"api_key": "k", "store_id": "1"}})
    assert P.parse_webhook(no_secret, raw, headers).handled is False


def test_one_time_order_is_a_purchase():
    ev = _parse(_evt("order_created", 9001, dict(PAID_101, customer_id=55), ONE))
    assert ev.handled and ev.event_type == EventType.PURCHASE
    assert ev.event_id == "order_created:9001" and ev.raw_type == "order_created"
    u = ev.update
    assert (u.owner_id, u.product_id, u.tenant_id, u.tier) == ("u1", "app1", None, "pro")
    assert (u.provider_payment_id, u.provider_customer_id) == ("9001", "55")


def test_subscription_order_does_not_make_a_second_licence():
    ev = _parse(_evt("order_created", 9002, {"status": "paid", "first_order_item": {"variant_id": 202}}, SUB))
    assert ev.event_type == EventType.IGNORED
    ev = _parse(_evt("subscription_created", 300, {"customer_id": 55, "variant_id": 202}, SUB))
    assert ev.event_type == EventType.SUBSCRIPTION_CREATED
    assert ev.update.provider_subscription_id == "300"
    assert ev.update.purchase_type == "subscription"


def test_unpaid_or_ownerless_order_ignored():
    assert _parse(_evt("order_created", 1, {"status": "pending"}, ONE)).event_type == EventType.IGNORED
    assert _parse(_evt("order_created", 2, PAID_101, {})).event_type == EventType.IGNORED


@pytest.mark.parametrize("field,value", [("tier", "enterprise"), ("product_id", "other_app"),
                                         ("owner_id", "u2"), ("tenant_id", "t9")])
def test_custom_data_edited_by_the_buyer_grants_nothing(field, value):
    # A buyer can set custom data on a shareable checkout link; without
    # Bastionary's signature over it, no licence is made.
    forged = dict(ONE, **{field: value})
    assert _parse(_evt("order_created", 3, PAID_101, forged)).event_type == EventType.IGNORED
    unsigned = {k: v for k, v in ONE.items() if k != "sig"}
    assert _parse(_evt("order_created", 4, PAID_101, unsigned)).event_type == EventType.IGNORED
    resigned = _sealed({k: v for k, v in forged.items() if k != "sig"}, secret="guess")
    assert _parse(_evt("order_created", 5, PAID_101, resigned)).event_type == EventType.IGNORED


def test_paying_for_a_different_variant_grants_nothing():
    cheap = {"status": "paid", "first_order_item": {"variant_id": 999}}
    assert _parse(_evt("order_created", 6, cheap, ONE)).event_type == EventType.IGNORED
    assert _parse(_evt("order_created", 7, {"status": "paid"}, ONE)).event_type == EventType.IGNORED
    ev = _parse(_evt("subscription_created", 301, {"variant_id": 101}, SUB))
    assert ev.event_type == EventType.IGNORED


def test_cancelled_keeps_access_until_expiry():
    ev = _parse(_evt("subscription_cancelled", 300, {}))
    assert ev.event_type == EventType.IGNORED
    ev = _parse(_evt("subscription_expired", 300, {}))
    assert ev.event_type == EventType.SUBSCRIPTION_CANCELLED
    assert ev.update.provider_subscription_id == "300"
    assert ev.event_id == "subscription_expired:300"


def test_renewal_and_payment_failure():
    ev = _parse(_evt("subscription_payment_success", 41, {"subscription_id": 300}))
    assert ev.event_type == EventType.SUBSCRIPTION_RENEWED
    ev = _parse(_evt("subscription_payment_failed", 42, {"subscription_id": 300}))
    assert ev.event_type == EventType.PAYMENT_FAILED
    assert ev.update.provider_subscription_id == "300"


def test_only_full_refund_revokes():
    ev = _parse(_evt("order_refunded", 9001, {"status": "refunded"}))
    assert ev.event_type == EventType.REFUND and ev.update.provider_payment_id == "9001"
    partial = _parse(_evt("order_refunded", 9001, {"status": "partial_refund"}))
    assert partial.event_type == EventType.IGNORED


def test_unknown_event_and_bad_json():
    assert _parse(_evt("license_key_created", 5, {})).event_type == EventType.IGNORED
    raw = b"{nope"
    sig = hmac.new(SECRET.encode(), raw, hashlib.sha256).hexdigest()
    assert P.parse_webhook(_settings(), raw, {"x-signature": sig}).handled is False


@pytest.fixture
def calls(monkeypatch):
    seen = []

    async def fake(provider, method, url, **kw):
        seen.append((method, url, kw))
        if url.endswith("/checkouts"):
            return {"data": {"id": "chk_1", "attributes": {"url": "https://shop.lemonsqueezy.com/checkout/x"}}}
        if "/customers/" in url:
            return {"data": {"attributes": {"urls": {"customer_portal": "https://shop.lemonsqueezy.com/billing"}}}}
        return {}

    monkeypatch.setattr(lemonsqueezy.http, "call", fake)
    return seen


async def test_checkout_carries_owner_product_and_purchase_type(calls):
    res = await P.create_checkout(_settings(), product=SimpleNamespace(slug="pro", app_id="app1"),
                                  owner_id="u1", success_url="https://a/ok", cancel_url="https://a/no")
    assert res.checkout_url == "https://shop.lemonsqueezy.com/checkout/x"
    assert (res.session_id, res.provider) == ("chk_1", "lemonsqueezy")
    method, url, kw = calls[0]
    assert (method, url) == ("POST", "https://api.lemonsqueezy.com/v1/checkouts")
    assert kw["headers"]["Authorization"] == "Bearer ls_key"
    data = kw["json"]["data"]
    custom = data["attributes"]["checkout_data"]["custom"]
    sig = custom.pop("sig")
    assert custom == {"owner_id": "u1", "product_id": "app1", "tenant_id": "", "tier": "standard",
                      "purchase_type": "subscription", "variant_id": "202"}
    assert sig == lemonsqueezy._sign(SECRET, custom)
    assert data["relationships"]["store"]["data"]["id"] == "77"
    assert data["relationships"]["variant"]["data"]["id"] == "202"
    assert data["attributes"]["product_options"]["redirect_url"] == "https://a/ok"


async def test_unsold_or_malformed_variant_refused(calls):
    with pytest.raises(ValidationError):
        await P.create_checkout(_settings(), product=SimpleNamespace(slug="nope", app_id="a"),
                                owner_id="u1", success_url="https://a", cancel_url="https://a")
    bad = {"lemonsqueezy": dict(CFG["lemonsqueezy"], products={"w": {"variant_id": "../x"}})}
    with pytest.raises(ValidationError):
        await P.create_checkout(_settings(bad), product=SimpleNamespace(slug="w", app_id="a"),
                                owner_id="u1", success_url="https://a", cancel_url="https://a")
    assert calls == []


async def test_portal_and_cancel(calls):
    res = await P.create_portal(_settings(), provider_customer_id="55", return_url="https://a")
    assert res.portal_url == "https://shop.lemonsqueezy.com/billing"
    assert calls[-1][:2] == ("GET", "https://api.lemonsqueezy.com/v1/customers/55")
    await P.cancel_subscription(_settings(), provider_subscription_id="300")
    assert calls[-1][:2] == ("DELETE", "https://api.lemonsqueezy.com/v1/subscriptions/300")
    with pytest.raises(NotImplementedError):
        await P.refund(_settings(), provider_payment_id="9001")
