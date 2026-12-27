"""PayPal payment adapter (one-time purchases).

Webhooks are verified by PayPal's own verify-webhook-signature API, so this
server never downloads a certificate from a URL named in a request header.
Only PAYMENT.CAPTURE.COMPLETED creates a licence: CHECKOUT.ORDER.APPROVED just
captures the order (idempotently), so one sale can never make two licences.
A refund revokes the licence only once the whole capture is refunded.

PayPal's public client id lets anyone create an order on the merchant account
with any custom_id and amount. So each order Bastionary creates carries, in its
invoice_id, a tag sealed over its custom_id and amount. Only an order whose tag
verifies is captured or licensed. The random part also keeps invoice ids unique.
"""
from __future__ import annotations

import json
import re
import secrets
from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation

from payments import http
from payments.base import (CheckoutResult, EventType, LicenseUpdate, NormalizedEvent,
                           PaymentProvider, seal, seal_ok, unverified)
from payments.registry import register
from utils.errors import ValidationError

_SIG_HEADERS = ("paypal-transmission-id", "paypal-transmission-time", "paypal-transmission-sig",
                "paypal-cert-url", "paypal-auth-algo")
_ID = re.compile(r"^[A-Za-z0-9-]{1,64}$")
_MAX_SKEW = 300  # seconds; an older or future-dated delivery is refused before any PayPal call


def _fresh(stamp) -> bool:
    try:
        sent = datetime.fromisoformat(str(stamp).replace("Z", "+00:00"))
    except ValueError:
        return False
    if sent.tzinfo is None:
        return False
    return abs((datetime.now(timezone.utc) - sent).total_seconds()) <= _MAX_SKEW
_CAPTURE_LINK = re.compile(r"/v2/payments/captures/([A-Za-z0-9-]{1,64})$")
_MAX_CUSTOM_ID = 127
_DOMAIN = "bastionary/paypal/checkout/v1"
_INVOICE = re.compile(r"^bst-([0-9a-f]{16})-([0-9a-f]{32})$")


def _s(value) -> str | None:
    return value if isinstance(value, str) and value else None


def pack_custom_id(owner_id: str, product_id: str, tenant_id: str | None, tier: str) -> str:
    parts = [owner_id, product_id, tenant_id or "", tier]
    if any("|" in p for p in parts):
        raise ValidationError("PayPal checkout ids may not contain '|'")
    packed = "|".join(parts)
    if len(packed) > _MAX_CUSTOM_ID:
        raise ValidationError("PayPal checkout details are too long")
    return packed


def _money(amount) -> tuple[str, str] | None:
    """(currency, value) as Bastionary seals them, or None."""
    if not isinstance(amount, dict):
        return None
    currency, value = amount.get("currency_code"), amount.get("value")
    if not isinstance(currency, str) or not re.fullmatch(r"[A-Za-z]{3}", currency):
        return None
    try:
        num = Decimal(str(value)) if isinstance(value, (str, int)) else None
    except (InvalidOperation, ValueError):
        return None
    if num is None or not num.is_finite() or num <= 0:
        return None
    return currency.upper(), f"{num:.2f}"


def seal_invoice(secret: str, custom_id: str, money: tuple[str, str]) -> str:
    nonce = secrets.token_hex(8)
    return f"bst-{nonce}-{seal(secret, _DOMAIN, [nonce, custom_id, *money])[:32]}"


def sealed_unit(secret: str | None, unit) -> bool:
    """True when a purchase unit or capture is one Bastionary created, unchanged."""
    if not isinstance(unit, dict):
        return False
    invoice = unit.get("invoice_id")
    m = _INVOICE.fullmatch(invoice) if isinstance(invoice, str) else None
    money, custom_id = _money(unit.get("amount")), unit.get("custom_id")
    if not m or not money or not isinstance(custom_id, str):
        return False
    return seal_ok(secret, _DOMAIN, [m.group(1), custom_id, *money], m.group(2), length=32)


def unpack_custom_id(value) -> dict:
    parts = value.split("|") if isinstance(value, str) else []
    if len(parts) != 4:
        return {}
    owner, product, tenant, tier = parts
    return {"owner_id": owner or None, "product_id": product or None,
            "tenant_id": tenant or None, "tier": tier or "standard"}


@register
class PayPalProvider(PaymentProvider):
    name = "paypal"
    display_name = "PayPal"
    supports_checkout = True
    supports_portal = False
    supports_refund = True
    supports_subscriptions = False

    def is_available(self, settings) -> bool:
        c = self.creds(settings)
        return all(_s(c.get(k)) for k in ("client_id", "client_secret", "webhook_id"))

    def _base(self, settings) -> str:
        return ("https://api-m.sandbox.paypal.com" if self.creds(settings).get("sandbox")
                else "https://api-m.paypal.com")

    async def _token(self, settings) -> str:
        c = self.creds(settings)
        body = await http.call("paypal", "POST", self._base(settings) + "/v1/oauth2/token",
                               data={"grant_type": "client_credentials"},
                               auth=(c.get("client_id", ""), c.get("client_secret", "")))
        token = _s(body.get("access_token"))
        if not token:
            raise ValidationError("PayPal did not issue an access token")
        return token

    async def _call(self, settings, method: str, path: str, data: dict | None = None,
                    headers: dict | None = None) -> dict:
        token = await self._token(settings)
        return await http.call("paypal", method, self._base(settings) + path,
                               headers={"Authorization": f"Bearer {token}", **(headers or {})},
                               json=data)

    async def create_checkout(self, settings, *, product, owner_id, success_url, cancel_url,
                              tenant_id=None, tier="standard") -> CheckoutResult:
        price = self.price_for(settings, product.slug)
        currency = price.get("currency")
        try:
            amount = Decimal(str(price.get("amount")))
        except (InvalidOperation, ValueError):
            amount = Decimal(0)
        if (not isinstance(currency, str) or not re.fullmatch(r"[A-Za-z]{3}", currency)
                or not amount.is_finite() or amount <= 0):
            raise ValidationError("This product has no PayPal price configured")
        money = (currency.upper(), f"{amount:.2f}")
        custom_id = pack_custom_id(owner_id, product.app_id, tenant_id, tier)
        unit = {"amount": {"currency_code": money[0], "value": money[1]}, "custom_id": custom_id,
                "invoice_id": seal_invoice(self.creds(settings)["client_secret"], custom_id, money)}
        if _s(price.get("name")):
            unit["description"] = price["name"][:127]
        order = await self._call(settings, "POST", "/v2/checkout/orders", {
            "intent": "CAPTURE", "purchase_units": [unit],
            "application_context": {"return_url": success_url, "cancel_url": cancel_url,
                                    "user_action": "PAY_NOW"},
        })
        oid = _s(order.get("id"))
        url = next((lk.get("href") for lk in order.get("links") or []
                    if isinstance(lk, dict) and lk.get("rel") in ("approve", "payer-action")), None)
        if not oid or not isinstance(url, str) or not url.startswith("https://"):
            raise ValidationError("Checkout could not be started")
        return CheckoutResult(url, oid, self.name)

    async def refund(self, settings, *, provider_payment_id) -> dict:
        if not _ID.fullmatch(provider_payment_id or ""):
            raise ValidationError("Not a PayPal capture id")
        return await self._call(settings, "POST",
                                f"/v2/payments/captures/{provider_payment_id}/refund", {})

    async def _verified(self, settings, headers: dict, body: dict) -> bool:
        if not isinstance(headers, dict) or not all(_s(headers.get(h)) for h in _SIG_HEADERS):
            return False
        if not _fresh(headers["paypal-transmission-time"]):
            return False
        reply = await self._call(settings, "POST", "/v1/notifications/verify-webhook-signature", {
            "auth_algo": headers["paypal-auth-algo"],
            "cert_url": headers["paypal-cert-url"],
            "transmission_id": headers["paypal-transmission-id"],
            "transmission_sig": headers["paypal-transmission-sig"],
            "transmission_time": headers["paypal-transmission-time"],
            "webhook_id": self.creds(settings)["webhook_id"],
            "webhook_event": body,
        })
        return reply.get("verification_status") == "SUCCESS"

    async def parse_webhook(self, settings, payload: bytes, headers: dict) -> NormalizedEvent:  # type: ignore[override]
        try:
            if not self.is_available(settings):
                return unverified(self.name)
            body = json.loads(payload)
            if not isinstance(body, dict) or not await self._verified(settings, headers, body):
                return unverified(self.name)
            kind, eid, res = body.get("event_type"), _s(body.get("id")), body.get("resource")
            if not isinstance(kind, str) or not eid or not isinstance(res, dict):
                return unverified(self.name, kind if isinstance(kind, str) else "")
            ignored = NormalizedEvent(self.name, eid, EventType.IGNORED, raw_type=kind)
            secret = self.creds(settings).get("client_secret")

            if kind == "CHECKOUT.ORDER.APPROVED":
                oid = _s(res.get("id"))
                units = res.get("purchase_units")
                if (not oid or not _ID.fullmatch(oid) or not isinstance(units, list)
                        or len(units) != 1 or not sealed_unit(secret, units[0])):
                    return ignored  # not an order Bastionary created: never capture it
                # Same request id on every retry: PayPal captures the order once.
                await self._call(settings, "POST", f"/v2/checkout/orders/{oid}/capture", {},
                                 headers={"PayPal-Request-Id": f"capture-{oid}"})
                return ignored  # PAYMENT.CAPTURE.COMPLETED creates the licence

            if kind == "PAYMENT.CAPTURE.COMPLETED":
                custom = unpack_custom_id(res.get("custom_id"))
                if (not custom.get("owner_id") or res.get("status") != "COMPLETED"
                        or not sealed_unit(secret, res)):
                    return ignored
                return NormalizedEvent(self.name, eid, EventType.PURCHASE, raw_type=kind,
                                       update=LicenseUpdate(provider_payment_id=_s(res.get("id")),
                                                            **custom))

            if kind == "PAYMENT.CAPTURE.REFUNDED":
                up = next((lk.get("href") for lk in res.get("links") or []
                           if isinstance(lk, dict) and lk.get("rel") == "up"), None)
                m = _CAPTURE_LINK.search(up) if isinstance(up, str) else None
                if not m:
                    return ignored
                # Read the capture from our own API base, never from the link's host.
                capture = await self._call(settings, "GET", f"/v2/payments/captures/{m.group(1)}")
                if capture.get("status") != "REFUNDED":  # PARTIALLY_REFUNDED keeps the licence
                    return ignored
                custom = unpack_custom_id(capture.get("custom_id") or res.get("custom_id"))
                return NormalizedEvent(self.name, eid, EventType.REFUND, raw_type=kind,
                                       update=LicenseUpdate(provider_payment_id=m.group(1),
                                                            tenant_id=custom.get("tenant_id"),
                                                            reason="refund"))
            return ignored
        except Exception:
            return unverified(self.name)
