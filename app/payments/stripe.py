"""Stripe adapter for seller checkouts, over the no-SDK helper in sales.stripe_api.

Settings block ``payment_providers["stripe"]``: ``secret_key`` (falls back to
BASTION_STRIPE_SECRET_KEY), ``webhook_secret`` (this endpoint's own signing
secret; required) and ``products``: ``{slug: {"price_id": "price_...",
"recurring": bool}}``. Checkouts started here carry ``owner_id`` in their
metadata; a session without it belongs to the storefront flow (/sales) and is
ignored here, so the two flows never act on the same payment.
"""
from __future__ import annotations

import re

from sales import SalesError, stripe_api
from utils.errors import ValidationError

from config import Settings
from payments.base import (
    CheckoutResult,
    EventType,
    LicenseUpdate,
    NormalizedEvent,
    PaymentProvider,
    PortalResult,
    unverified,
)
from payments.registry import register

_SUB_ID = re.compile(r"^sub_[A-Za-z0-9]{1,64}$")


def _s(v) -> str | None:
    return v if isinstance(v, str) and v else None


@register
class StripeProvider(PaymentProvider):
    name = "stripe"
    display_name = "Stripe"
    supports_checkout = True
    supports_portal = True
    supports_refund = True
    supports_subscriptions = True

    def _key(self, settings: Settings) -> str | None:
        return _s(self.creds(settings).get("secret_key")) or _s(settings.stripe_secret_key)

    def is_available(self, settings: Settings) -> bool:
        return bool(self._key(settings) and _s(self.creds(settings).get("webhook_secret")))

    async def _call(self, settings: Settings, method: str, path: str, data: dict | None = None) -> dict:
        try:
            return await stripe_api._call(method, path, data, key=self._key(settings))
        except SalesError as exc:
            raise ValidationError(exc.message) from None

    async def create_checkout(self, settings, *, product, owner_id, success_url, cancel_url,
                              tenant_id=None, tier="standard") -> CheckoutResult:
        price = self.price_for(settings, product.slug)
        price_id = price.get("price_id")
        if not isinstance(price_id, str) or not price_id.startswith("price_"):
            raise ValidationError("This product has no Stripe price configured")
        recurring = bool(price.get("recurring"))
        meta = {"owner_id": owner_id, "product_id": product.app_id,
                "tenant_id": tenant_id or "", "tier": tier,
                "purchase_type": "subscription" if recurring else "one_time"}
        params = {"mode": "subscription" if recurring else "payment",
                  "line_items": [{"price": price_id, "quantity": 1}],
                  "success_url": success_url, "cancel_url": cancel_url, "metadata": meta}
        if recurring:
            params["subscription_data"] = {"metadata": meta}
        session = await self._call(settings, "POST", "/checkout/sessions", params)
        url, sid = session.get("url"), session.get("id")
        if not isinstance(url, str) or not url.startswith("https://checkout.stripe.com/") or not _s(sid):
            raise ValidationError("Checkout could not be started")
        return CheckoutResult(checkout_url=url, session_id=sid, provider=self.name)

    async def create_portal(self, settings, *, provider_customer_id, return_url) -> PortalResult:
        out = await self._call(settings, "POST", "/billing_portal/sessions",
                               {"customer": provider_customer_id, "return_url": return_url})
        url = out.get("url")
        if not isinstance(url, str) or not url.startswith("https://"):
            raise ValidationError("Billing portal could not be opened")
        return PortalResult(portal_url=url, provider=self.name)

    async def refund(self, settings, *, provider_payment_id) -> dict:
        out = await self._call(settings, "POST", "/refunds", {"payment_intent": provider_payment_id})
        return {"refund_id": out.get("id"), "status": out.get("status")}

    async def cancel_subscription(self, settings, *, provider_subscription_id) -> dict:
        if not _SUB_ID.fullmatch(provider_subscription_id or ""):
            raise ValidationError("Not a Stripe subscription id")
        out = await self._call(settings, "DELETE", f"/subscriptions/{provider_subscription_id}")
        return {"subscription_id": out.get("id"), "status": out.get("status")}

    def parse_webhook(self, settings, payload: bytes, headers: dict) -> NormalizedEvent:
        secret = _s(self.creds(settings).get("webhook_secret"))
        if not secret:
            return unverified(self.name)
        try:
            event = stripe_api.verify_webhook(payload, headers.get("stripe-signature", ""), secret=secret)
        except SalesError:
            return unverified(self.name)
        kind = event.get("type") if isinstance(event.get("type"), str) else ""
        eid = _s(event.get("id"))
        obj = (event.get("data") or {}).get("object") if isinstance(event.get("data"), dict) else None
        if not eid or not isinstance(obj, dict):
            return unverified(self.name, kind)
        meta = obj.get("metadata") if isinstance(obj.get("metadata"), dict) else {}

        def ev(t: EventType, **ids) -> NormalizedEvent:
            upd = LicenseUpdate(owner_id=_s(meta.get("owner_id")), product_id=_s(meta.get("product_id")),
                                tenant_id=_s(meta.get("tenant_id")), tier=_s(meta.get("tier")) or "standard",
                                purchase_type=_s(meta.get("purchase_type")) or "one_time",
                                provider_customer_id=_s(obj.get("customer")), **ids)
            return NormalizedEvent(self.name, eid, t, update=upd, raw_type=kind)

        if kind == "checkout.session.completed" and _s(meta.get("owner_id")):
            if obj.get("mode") == "subscription":
                return ev(EventType.SUBSCRIPTION_CREATED, provider_subscription_id=_s(obj.get("subscription")))
            if obj.get("payment_status") == "paid":
                return ev(EventType.PURCHASE, provider_payment_id=_s(obj.get("payment_intent")))
        elif kind == "charge.refunded" and obj.get("refunded") is True:  # partial refunds keep the licence
            return ev(EventType.REFUND, provider_payment_id=_s(obj.get("payment_intent")), reason="refund")
        elif kind == "customer.subscription.deleted":
            return ev(EventType.SUBSCRIPTION_CANCELLED, provider_subscription_id=_s(obj.get("id")))
        elif kind == "invoice.payment_failed":
            return ev(EventType.PAYMENT_FAILED, provider_subscription_id=_s(obj.get("subscription")))
        elif kind == "invoice.paid" and obj.get("billing_reason") == "subscription_cycle":
            return ev(EventType.SUBSCRIPTION_RENEWED, provider_subscription_id=_s(obj.get("subscription")))
        return NormalizedEvent(self.name, eid, EventType.IGNORED, raw_type=kind)
