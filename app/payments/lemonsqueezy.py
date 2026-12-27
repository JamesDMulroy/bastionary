"""Lemon Squeezy payment adapter."""
from __future__ import annotations

import hashlib
import hmac
import json
from urllib.parse import quote

from config import Settings
from payments import http
from payments.base import (CheckoutResult, EventType, LicenseUpdate,
                           NormalizedEvent, PaymentProvider, PortalResult,
                           unverified)
from payments.registry import register
from utils.errors import ValidationError


def _s(value) -> str | None:
    return value if isinstance(value, str) and value else None


# Checkout custom data comes back in the webhook, but a buyer can also set it
# through a shareable checkout link. Bastionary signs the fields it set so a
# webhook can only grant what Bastionary itself offered at checkout.
_SIGNED = ("owner_id", "product_id", "tenant_id", "tier", "purchase_type", "variant_id")
_SIG_DOMAIN = b"bastionary/lemonsqueezy/checkout/v1|"


def _sign(secret: str, custom: dict) -> str:
    canonical = json.dumps([str(custom.get(k) or "") for k in _SIGNED], separators=(",", ":"))
    return hmac.new(secret.encode(), _SIG_DOMAIN + canonical.encode(), hashlib.sha256).hexdigest()


def _signed_ok(secret: str, custom: dict) -> bool:
    sig = custom.get("sig")
    return isinstance(sig, str) and hmac.compare_digest(_sign(secret, custom), sig)


def _paid_variant(name: str, attrs: dict) -> str | None:
    if name == "order_created":
        item = attrs.get("first_order_item")
        value = item.get("variant_id") if isinstance(item, dict) else None
    else:
        value = attrs.get("variant_id")
    return None if value is None else str(value)


@register
class LemonSqueezyProvider(PaymentProvider):
    name = "lemonsqueezy"
    display_name = "Lemon Squeezy"
    supports_checkout = True
    supports_portal = True
    supports_refund = False
    supports_subscriptions = True
    _base = "https://api.lemonsqueezy.com/v1"

    def is_available(self, settings: Settings) -> bool:
        creds = self.creds(settings)
        return bool(_s(creds.get("api_key")) and _s(creds.get("webhook_secret"))
                    and _s(creds.get("store_id")))

    def _headers(self, settings: Settings) -> dict:
        return {"Authorization": f"Bearer {self.creds(settings).get('api_key')}",
                "Accept": "application/vnd.api+json",
                "Content-Type": "application/vnd.api+json"}

    async def create_checkout(self, settings, *, product, owner_id, success_url,
                              cancel_url, tenant_id=None, tier="standard") -> CheckoutResult:
        price = self.price_for(settings, product.slug)
        variant = price.get("variant_id")
        if variant is None or not str(variant).isdigit():
            raise ValidationError("This product has no Lemon Squeezy variant configured")
        recurring = bool(price.get("recurring"))
        custom = {"owner_id": owner_id, "product_id": product.app_id,
                  "tenant_id": tenant_id or "", "tier": tier,
                  "purchase_type": "subscription" if recurring else "one_time",
                  "variant_id": str(variant)}
        custom["sig"] = _sign(str(self.creds(settings).get("webhook_secret") or ""), custom)
        body = {"data": {"type": "checkouts", "attributes": {
            "checkout_data": {"custom": custom},
            "product_options": {"redirect_url": success_url}},
            "relationships": {"store": {"data": {"type": "stores",
                "id": str(self.creds(settings).get("store_id"))}},
                "variant": {"data": {"type": "variants", "id": str(variant)}}}}}
        out = await http.call(self.name, "POST", f"{self._base}/checkouts",
                              headers=self._headers(settings), json=body)
        data = out.get("data") if isinstance(out.get("data"), dict) else {}
        attrs = data.get("attributes") if isinstance(data.get("attributes"), dict) else {}
        url = attrs.get("url")
        if not isinstance(url, str) or not url.startswith("https://"):
            raise ValidationError("Checkout could not be started")
        return CheckoutResult(url, str(data.get("id")), self.name)

    async def create_portal(self, settings, *, provider_customer_id, return_url) -> PortalResult:
        path_id = quote(str(provider_customer_id), safe="")
        out = await http.call(self.name, "GET", f"{self._base}/customers/{path_id}",
                              headers=self._headers(settings))
        data = out.get("data") if isinstance(out.get("data"), dict) else {}
        attrs = data.get("attributes") if isinstance(data.get("attributes"), dict) else {}
        urls = attrs.get("urls") if isinstance(attrs.get("urls"), dict) else {}
        url = urls.get("customer_portal")
        if not isinstance(url, str) or not url.startswith("https://"):
            raise ValidationError("Billing portal could not be opened")
        return PortalResult(url, self.name)

    async def cancel_subscription(self, settings, *, provider_subscription_id):
        path_id = quote(str(provider_subscription_id), safe="")
        return await http.call(self.name, "DELETE", f"{self._base}/subscriptions/{path_id}",
                               headers=self._headers(settings))

    def parse_webhook(self, settings, payload: bytes, headers: dict) -> NormalizedEvent:
        secret = _s(self.creds(settings).get("webhook_secret"))
        signature = headers.get("x-signature") if isinstance(headers, dict) else None
        if not secret or not isinstance(signature, str) or not signature:
            return unverified(self.name)
        try:
            expected = hmac.new(secret.encode(), payload, hashlib.sha256).hexdigest()
            if not hmac.compare_digest(expected, signature):
                return unverified(self.name)
            event = json.loads(payload)
            meta = event.get("meta") if isinstance(event.get("meta"), dict) else {}
            data = event.get("data") if isinstance(event.get("data"), dict) else {}
            name = meta.get("event_name") if isinstance(meta.get("event_name"), str) else ""
            rid = str(data.get("id"))
            attrs = data.get("attributes") if isinstance(data.get("attributes"), dict) else {}
            custom = meta.get("custom_data") if isinstance(meta.get("custom_data"), dict) else {}
        except Exception:
            return unverified(self.name)

        def ev(event_type: EventType, **ids) -> NormalizedEvent:
            purchase_type = ids.pop("purchase_type", None)
            update = LicenseUpdate(owner_id=_s(custom.get("owner_id")),
                product_id=_s(custom.get("product_id")), tenant_id=_s(custom.get("tenant_id")),
                tier=_s(custom.get("tier")) or "standard",
                purchase_type=purchase_type or _s(custom.get("purchase_type")) or "one_time",
                provider_customer_id=None if attrs.get("customer_id") is None else str(attrs.get("customer_id")),
                **ids)
            return NormalizedEvent(self.name, f"{name}:{rid}", event_type,
                                   update=update, raw_type=name)

        # Only a checkout Bastionary signed, paid at the variant it signed for,
        # may create a licence.
        owner = _s(custom.get("owner_id")) if (
            _signed_ok(secret, custom)
            and _paid_variant(name, attrs) == _s(custom.get("variant_id"))) else None
        if name == "order_created" and attrs.get("status") == "paid" and owner \
                and custom.get("purchase_type") != "subscription":
            return ev(EventType.PURCHASE, purchase_type="one_time", provider_payment_id=rid)
        if name == "subscription_created" and owner:
            return ev(EventType.SUBSCRIPTION_CREATED, purchase_type="subscription",
                      provider_subscription_id=rid)
        if name == "subscription_expired":
            return ev(EventType.SUBSCRIPTION_CANCELLED, provider_subscription_id=rid,
                      reason="subscription_expired")
        if name == "subscription_payment_success":
            sid = attrs.get("subscription_id")
            return ev(EventType.SUBSCRIPTION_RENEWED,
                      provider_subscription_id=None if sid is None else str(sid))
        if name == "subscription_payment_failed":
            sid = attrs.get("subscription_id")
            return ev(EventType.PAYMENT_FAILED,
                      provider_subscription_id=None if sid is None else str(sid))
        if name == "order_refunded" and attrs.get("status") == "refunded":
            return ev(EventType.REFUND, provider_payment_id=rid, reason="refund")
        return NormalizedEvent(self.name, f"{name}:{rid}", EventType.IGNORED,
                               raw_type=name)
