"""Paddle adapter (merge plan K6): signature check, event mapping, API calls."""
import hashlib
import hmac
import json
import time
from types import SimpleNamespace

import pytest

import payments  # noqa: F401 - registers the adapters
from payments import paddle, registry
from payments.base import EventType
from utils.errors import ValidationError

SECRET = "pdl_ntfset_test"
CFG = {"paddle": {"api_key": "pdl_live_key", "webhook_secret": SECRET,
                  "products": {"widget": {"price_id": "pri_1"},
                               "pro": {"price_id": "pri_2", "recurring": True}}}}


def _settings(providers=CFG):
    return SimpleNamespace(payment_providers=providers, stripe_secret_key="", stripe_webhook_secret="")


def _signed(body: dict, secret=SECRET, ts=None):
    raw = json.dumps(body).encode()
    ts = str(int(time.time()) if ts is None else ts)
    h1 = hmac.new(secret.encode(), ts.encode() + b":" + raw, hashlib.sha256).hexdigest()
    return raw, {"paddle-signature": f"ts={ts};h1={h1}"}


def _evt(kind, data, eid="ntf_1"):
    return {"event_id": eid, "event_type": kind, "data": data}


def _seal(custom):
    c = dict(custom)
    c["sig"] = paddle.seal(SECRET, paddle._DOMAIN, paddle._sealed_values(c))
    return c


CUSTOM = _seal({"owner_id": "u1", "product_id": "app1", "tenant_id": "", "tier": "pro",
                "purchase_type": "one_time", "price_id": "pri_1"})
ITEMS = [{"price": {"id": "pri_1"}}]
P = paddle.PaddleProvider()


def _parse(body, **kw):
    raw, headers = _signed(body, **kw)
    return P.parse_webhook(_settings(), raw, headers)


def test_registered_and_gated():
    names = {p["name"] for p in registry.list_providers(_settings())}
    assert "paddle" in names
    assert P.is_available(_settings())
    assert not P.is_available(_settings({"paddle": {"api_key": "k"}}))
    assert not P.is_available(_settings({}))


@pytest.mark.parametrize("headers", [{}, {"paddle-signature": "garbage"},
                                     {"paddle-signature": "ts=1;h1=00"}])
def test_bad_signature_is_unverified(headers):
    raw = json.dumps(_evt("transaction.completed", {"id": "txn_1"})).encode()
    ev = P.parse_webhook(_settings(), raw, headers)
    assert ev.handled is False and ev.event_id == ""


def test_wrong_secret_and_stale_timestamp_rejected():
    body = _evt("transaction.completed", {"id": "txn_1", "custom_data": CUSTOM})
    assert _parse(body, secret="other").handled is False
    assert _parse(body, ts=int(time.time()) - 3600).handled is False


def test_no_secret_configured_verifies_nothing():
    raw, headers = _signed(_evt("transaction.completed", {"id": "txn_1"}))
    assert P.parse_webhook(_settings({"paddle": {"api_key": "k"}}), raw, headers).handled is False


def test_rotated_secret_second_h1_accepted():
    body = _evt("transaction.completed", {"id": "txn_1", "custom_data": CUSTOM})
    raw, headers = _signed(body)
    ts = headers["paddle-signature"].split(";")[0]
    good = headers["paddle-signature"].split(";")[1]
    headers = {"paddle-signature": f"{ts};h1=deadbeef;{good}"}
    assert P.parse_webhook(_settings(), raw, headers).handled is True


def test_one_time_purchase():
    ev = _parse(_evt("transaction.completed",
                     {"id": "txn_1", "customer_id": "ctm_1", "custom_data": CUSTOM,
                      "items": ITEMS}))
    assert ev.handled and ev.event_id == "ntf_1" and ev.event_type == EventType.PURCHASE
    u = ev.update
    assert (u.owner_id, u.product_id, u.tenant_id, u.tier) == ("u1", "app1", None, "pro")
    assert (u.provider_payment_id, u.provider_customer_id) == ("txn_1", "ctm_1")
    assert u.purchase_type == "one_time"


def test_subscription_transaction_is_a_renewal_not_a_new_licence():
    ev = _parse(_evt("transaction.completed",
                     {"id": "txn_2", "subscription_id": "sub_1", "custom_data": CUSTOM}))
    assert ev.event_type == EventType.SUBSCRIPTION_RENEWED


def test_transaction_without_owner_ignored():
    ev = _parse(_evt("transaction.completed", {"id": "txn_3"}))
    assert ev.handled and ev.event_type == EventType.IGNORED


@pytest.mark.parametrize("field,value", [("owner_id", "attacker"), ("product_id", "app2"),
                                         ("tier", "enterprise"), ("price_id", "pri_2"),
                                         ("sig", "0" * 64), ("sig", "é" * 64), ("sig", None)])
def test_custom_data_edited_by_the_buyer_grants_nothing(field, value):
    custom = dict(CUSTOM, **{field: value})
    items = [{"price": {"id": custom.get("price_id")}}]
    ev = _parse(_evt("transaction.completed",
                     {"id": "txn_1", "custom_data": custom, "items": items}))
    assert ev.handled and ev.event_type == EventType.IGNORED


@pytest.mark.parametrize("items", [[{"price": {"id": "pri_2"}}], [], None,
                                   [{"price": {"id": "pri_1"}}, {"price": {"id": "pri_2"}}]])
def test_paying_for_a_different_price_grants_nothing(items):
    data = {"id": "txn_1", "custom_data": CUSTOM}
    if items is not None:
        data["items"] = items
    ev = _parse(_evt("transaction.completed", data))
    assert ev.handled and ev.event_type == EventType.IGNORED
    ev = _parse(_evt("subscription.created", dict(data, id="sub_1")))
    assert ev.handled and ev.event_type == EventType.IGNORED


def test_subscription_lifecycle():
    ev = _parse(_evt("subscription.created",
                     {"id": "sub_1", "customer_id": "ctm_1", "custom_data": CUSTOM,
                      "items": ITEMS}))
    assert ev.event_type == EventType.SUBSCRIPTION_CREATED
    assert ev.update.provider_subscription_id == "sub_1"
    assert ev.update.purchase_type == "subscription"
    ev = _parse(_evt("subscription.canceled", {"id": "sub_1"}, eid="ntf_2"))
    assert ev.event_type == EventType.SUBSCRIPTION_CANCELLED
    assert ev.update.provider_subscription_id == "sub_1"


def test_payment_failed_carries_ids():
    ev = _parse(_evt("transaction.payment_failed", {"id": "txn_4", "subscription_id": "sub_1"}))
    assert ev.event_type == EventType.PAYMENT_FAILED
    assert ev.update.provider_subscription_id == "sub_1"


@pytest.mark.parametrize("kind", ["adjustment.created", "adjustment.updated"])
def test_only_approved_refunds_revoke(kind):
    ev = _parse(_evt(kind, {"action": "refund", "status": "approved", "transaction_id": "txn_1"}))
    assert ev.event_type == EventType.REFUND and ev.update.provider_payment_id == "txn_1"
    pending = _parse(_evt(kind, {"action": "refund", "status": "pending_approval",
                                 "transaction_id": "txn_1"}))
    assert pending.event_type == EventType.IGNORED
    credit = _parse(_evt(kind, {"action": "credit", "status": "approved", "transaction_id": "t"}))
    assert credit.event_type == EventType.IGNORED


def test_unknown_event_ignored_and_bad_json_unverified():
    assert _parse(_evt("address.created", {"id": "add_1"})).event_type == EventType.IGNORED
    raw = b"not json"
    ts = str(int(time.time()))
    h1 = hmac.new(SECRET.encode(), ts.encode() + b":" + raw, hashlib.sha256).hexdigest()
    ev = P.parse_webhook(_settings(), raw, {"paddle-signature": f"ts={ts};h1={h1}"})
    assert ev.handled is False


@pytest.fixture
def calls(monkeypatch):
    seen = []

    async def fake(provider, method, url, **kw):
        seen.append((method, url, kw))
        if url.endswith("/transactions"):
            return {"data": {"id": "txn_9", "checkout": {"url": "https://pay.paddle.io/c/txn_9"}}}
        if "portal-sessions" in url:
            return {"data": {"urls": {"general": {"overview": "https://customer-portal.paddle.com/x"}}}}
        return {"data": {"id": "x"}}

    monkeypatch.setattr(paddle.http, "call", fake)
    return seen


async def test_checkout_carries_owner_and_product(calls):
    product = SimpleNamespace(slug="widget", app_id="app1")
    res = await P.create_checkout(_settings(), product=product, owner_id="u1",
                                  success_url="https://a/ok", cancel_url="https://a/no")
    assert res.checkout_url == "https://pay.paddle.io/c/txn_9" and res.provider == "paddle"
    method, url, kw = calls[0]
    assert (method, url) == ("POST", "https://api.paddle.com/transactions")
    assert kw["headers"]["Authorization"] == "Bearer pdl_live_key"
    assert kw["json"]["items"] == [{"price_id": "pri_1", "quantity": 1}]
    assert kw["json"]["custom_data"]["owner_id"] == "u1"
    assert kw["json"]["custom_data"]["product_id"] == "app1"
    sent = kw["json"]["custom_data"]
    assert sent["price_id"] == "pri_1" and sent["purchase_type"] == "one_time"
    assert sent["sig"] == paddle.seal(SECRET, paddle._DOMAIN, paddle._sealed_values(sent))


async def test_sandbox_uses_sandbox_api(calls):
    cfg = {"paddle": dict(CFG["paddle"], sandbox=True)}
    product = SimpleNamespace(slug="widget", app_id="app1")
    await P.create_checkout(_settings(cfg), product=product, owner_id="u1",
                            success_url="https://a/ok", cancel_url="https://a/no")
    assert calls[0][1] == "https://sandbox-api.paddle.com/transactions"


async def test_unsold_product_refused(calls):
    with pytest.raises(ValidationError):
        await P.create_checkout(_settings(), product=SimpleNamespace(slug="nope", app_id="a"),
                                owner_id="u1", success_url="https://a", cancel_url="https://a")
    assert calls == []


async def test_portal_refund_cancel(calls):
    res = await P.create_portal(_settings(), provider_customer_id="ctm_1", return_url="https://a")
    assert res.portal_url == "https://customer-portal.paddle.com/x"
    await P.refund(_settings(), provider_payment_id="txn_1")
    method, url, kw = calls[-1]
    assert url.endswith("/adjustments") and kw["json"]["action"] == "refund"
    assert kw["json"]["transaction_id"] == "txn_1" and kw["json"]["type"] == "full"
    await P.cancel_subscription(_settings(), provider_subscription_id="sub_1")
    assert calls[-1][1].endswith("/subscriptions/sub_1/cancel")
    assert calls[-1][2]["json"] == {"effective_from": "immediately"}
