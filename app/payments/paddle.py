"""Paddle payment adapter."""
from __future__ import annotations

import hashlib
import hmac
import json
import time
from urllib.parse import quote

from utils.errors import ValidationError

from payments import http
from payments.base import (
    CheckoutResult,
    EventType,
    LicenseUpdate,
    NormalizedEvent,
    PaymentProvider,
    PortalResult,
    seal,
    seal_ok,
    unverified,
)
from payments.registry import register

# Paddle.js can open a checkout with any custom data and price, so Bastionary
# seals the fields it set, and the price, at checkout. Only a sealed checkout
# paid at the sealed price creates a licence.
_DOMAIN = "bastionary/paddle/checkout/v1"
_SEALED = ("owner_id", "product_id", "tenant_id", "tier", "purchase_type", "price_id")


def _sealed_values(custom: dict) -> list:
    return [custom.get(k) or "" for k in _SEALED]


def _paid_price(data: dict) -> str | None:
    """The one price a transaction or subscription is for, or None."""
    items = data.get("items")
    if not isinstance(items, list) or len(items) != 1 or not isinstance(items[0], dict):
        return None
    item = items[0]
    price = item.get("price")
    pid = price.get("id") if isinstance(price, dict) else item.get("price_id")
    return pid if isinstance(pid, str) and pid else None


def _s(value) -> str | None:
    return value if isinstance(value, str) and value else None


@register
class PaddleProvider(PaymentProvider):
    name = "paddle"
    display_name = "Paddle"
    supports_checkout = True
    supports_portal = True
    supports_refund = True
    supports_subscriptions = True

    def is_available(self, settings) -> bool:
        creds = self.creds(settings)
        return bool(_s(creds.get("api_key")) and _s(creds.get("webhook_secret")))

    def _base(self, settings) -> str:
        return ("https://sandbox-api.paddle.com" if self.creds(settings).get("sandbox")
                else "https://api.paddle.com")

    async def _call(self, settings, method: str, path: str, data: dict | None = None) -> dict:
        creds = self.creds(settings)
        return await http.call("paddle", method, self._base(settings) + path,
                               headers={"Authorization": f"Bearer {creds.get('api_key')}"},
                               json=data)

    async def create_checkout(self, settings, *, product, owner_id, success_url, cancel_url,
                              tenant_id=None, tier="standard") -> CheckoutResult:
        price = self.price_for(settings, product.slug)
        price_id = price.get("price_id")
        if not isinstance(price_id, str) or not price_id.startswith("pri_"):
            raise ValidationError("This product has no Paddle price configured")
        recurring = bool(price.get("recurring"))
        custom = {"owner_id": owner_id, "product_id": product.app_id,
                  "tenant_id": tenant_id or "", "tier": tier,
                  "purchase_type": "subscription" if recurring else "one_time",
                  "price_id": price_id}
        custom["sig"] = seal(str(self.creds(settings).get("webhook_secret") or ""),
                             _DOMAIN, _sealed_values(custom))
        data = await self._call(settings, "POST", "/transactions", {
            "items": [{"price_id": price_id, "quantity": 1}],
            "custom_data": custom,
        })
        obj = data.get("data") if isinstance(data.get("data"), dict) else {}
        url = obj.get("checkout", {}).get("url") if isinstance(obj.get("checkout"), dict) else None
        sid = obj.get("id")
        if not isinstance(url, str) or not url.startswith("https://") or not isinstance(sid, str):
            raise ValidationError("Checkout could not be started")
        return CheckoutResult(url, sid, self.name)

    async def create_portal(self, settings, *, provider_customer_id, return_url) -> PortalResult:
        data = await self._call(settings, "POST", f"/customers/{quote(provider_customer_id, safe='')}/portal-sessions", {})
        obj = data.get("data") if isinstance(data.get("data"), dict) else {}
        urls = obj.get("urls") if isinstance(obj.get("urls"), dict) else {}
        general = urls.get("general") if isinstance(urls.get("general"), dict) else {}
        url = general.get("overview")
        return PortalResult(url, self.name)

    async def refund(self, settings, *, provider_payment_id) -> dict:
        data = await self._call(settings, "POST", "/adjustments", {
            "action": "refund", "transaction_id": provider_payment_id,
            "type": "full", "reason": "Refund issued by the seller"})
        return data.get("data", data)

    async def cancel_subscription(self, settings, *, provider_subscription_id) -> dict:
        data = await self._call(settings, "POST",
                                f"/subscriptions/{quote(provider_subscription_id, safe='')}/cancel",
                                {"effective_from": "immediately"})
        return data.get("data", data)

    def parse_webhook(self, settings, payload: bytes, headers: dict) -> NormalizedEvent:
        try:
            secret = _s(self.creds(settings).get("webhook_secret"))
            signature = headers.get("paddle-signature") if isinstance(headers, dict) else None
            parts = signature.split(";") if isinstance(signature, str) else []
            ts_part = parts[0] if parts else ""
            ts = int(ts_part[3:]) if ts_part.startswith("ts=") and ts_part[3:] else None
            h1s = [p[3:] for p in parts[1:] if p.startswith("h1=") and p[3:]]
            if (not secret or ts is None or not h1s or len(h1s) != len(parts) - 1
                    or any(any(c not in "0123456789abcdefABCDEF" for c in h) for h in h1s)):
                return unverified(self.name)
            if abs(time.time() - ts) > 300:
                return unverified(self.name)
            expected = hmac.new(secret.encode(), str(ts).encode() + b":" + payload,
                                hashlib.sha256).hexdigest()
            if not any(hmac.compare_digest(expected, h) for h in h1s):
                return unverified(self.name)
            body = json.loads(payload)
            if not isinstance(body, dict):
                return unverified(self.name)
            kind, eid = body.get("event_type"), _s(body.get("event_id"))
            data = body.get("data")
            if not isinstance(kind, str) or not eid or not isinstance(data, dict):
                return unverified(self.name, kind if isinstance(kind, str) else "")
            custom = data.get("custom_data") if isinstance(data.get("custom_data"), dict) else {}
            granted = (seal_ok(secret, _DOMAIN, _sealed_values(custom), custom.get("sig"))
                       and _paid_price(data) == _s(custom.get("price_id")))
            owner = _s(custom.get("owner_id")) if granted else None
            product = _s(custom.get("product_id"))
            tenant = _s(custom.get("tenant_id"))
            tier = _s(custom.get("tier")) or "standard"

            def ev(event_type, **ids) -> NormalizedEvent:
                update = LicenseUpdate(owner_id=owner, product_id=product, tenant_id=tenant,
                                       tier=tier, purchase_type=ids.pop("purchase_type", "one_time"),
                                       provider_customer_id=_s(data.get("customer_id")), **ids)
                return NormalizedEvent(self.name, eid, event_type, update=update, raw_type=kind)

            if kind == "transaction.completed":
                if _s(data.get("subscription_id")):
                    return NormalizedEvent(self.name, eid, EventType.SUBSCRIPTION_RENEWED, raw_type=kind)
                if not owner:
                    return NormalizedEvent(self.name, eid, EventType.IGNORED, raw_type=kind)
                return ev(EventType.PURCHASE, provider_payment_id=_s(data.get("id")))
            if kind == "subscription.created":
                if not owner:
                    return NormalizedEvent(self.name, eid, EventType.IGNORED, raw_type=kind)
                return ev(EventType.SUBSCRIPTION_CREATED, purchase_type="subscription",
                          provider_subscription_id=_s(data.get("id")))
            if kind == "subscription.canceled":
                return ev(EventType.SUBSCRIPTION_CANCELLED,
                          provider_subscription_id=_s(data.get("id")), reason="subscription_cancelled")
            if kind == "transaction.payment_failed":
                return ev(EventType.PAYMENT_FAILED, provider_payment_id=_s(data.get("id")),
                          provider_subscription_id=_s(data.get("subscription_id")))
            if kind in ("adjustment.created", "adjustment.updated") and data.get("action") == "refund" and data.get("status") == "approved":
                return ev(EventType.REFUND, provider_payment_id=_s(data.get("transaction_id")), reason="refund")
            return NormalizedEvent(self.name, eid, EventType.IGNORED, raw_type=kind)
        except Exception:
            return unverified(self.name)
