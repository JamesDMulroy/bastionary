"""Coinbase Commerce adapter for one-time seller checkouts."""
from __future__ import annotations

import decimal
import hashlib
import hmac
import json

from config import Settings
from payments import http
from payments.base import (CheckoutResult, EventType, LicenseUpdate,
                           NormalizedEvent, PaymentProvider, unverified)
from payments.registry import register
from utils.errors import ValidationError


@register
class CoinbaseProvider(PaymentProvider):
    name = "coinbase"
    display_name = "Coinbase Commerce"
    supports_checkout = True
    supports_portal = False
    supports_refund = False
    supports_subscriptions = False

    def is_available(self, settings: Settings) -> bool:
        creds = self.creds(settings)
        return bool(creds.get("api_key") and creds.get("webhook_secret"))

    def _headers(self, settings: Settings) -> dict:
        return {"X-CC-Api-Key": self.creds(settings).get("api_key", ""),
                "X-CC-Version": "2018-03-22", "Content-Type": "application/json"}

    async def create_checkout(self, settings, *, product, owner_id, success_url,
                              cancel_url, tenant_id=None, tier="standard") -> CheckoutResult:
        price = self.price_for(settings, product.slug)
        if not price:
            raise ValidationError("This product has no Coinbase price configured")
        try:
            amount = decimal.Decimal(str(price["amount"]))
            if amount <= 0:
                raise ValueError
        except (KeyError, TypeError, ValueError, decimal.InvalidOperation):
            raise ValidationError("Coinbase price amount is invalid") from None
        currency = price.get("currency")
        if not isinstance(currency, str) or len(currency) != 3 or not currency.isalpha():
            raise ValidationError("Coinbase price currency is invalid")
        name = price.get("name") or product.slug
        body = {"name": name, "description": name, "pricing_type": "fixed_price",
                "local_price": {"amount": f"{amount:.2f}", "currency": currency.upper()},
                "redirect_url": success_url, "cancel_url": cancel_url,
                "metadata": {"owner_id": owner_id, "product_id": product.app_id,
                             "tenant_id": tenant_id or "", "tier": tier}}
        out = await http.call("coinbase", "POST", "https://api.commerce.coinbase.com/charges",
                              headers=self._headers(settings), json=body)
        data = out.get("data") if isinstance(out.get("data"), dict) else {}
        url, charge_id = data.get("hosted_url"), data.get("id")
        if not isinstance(url, str) or not url.startswith("https://") or charge_id is None:
            raise ValidationError("Coinbase checkout could not be started")
        return CheckoutResult(url, str(charge_id), self.name)

    def parse_webhook(self, settings, payload: bytes, headers: dict) -> NormalizedEvent:
        try:
            secret = self.creds(settings).get("webhook_secret")
            signature = headers.get("x-cc-webhook-signature")
            if not isinstance(secret, str) or not secret or not isinstance(signature, str):
                return unverified(self.name)
            expected = hmac.new(secret.encode(), payload, hashlib.sha256).hexdigest()
            if not hmac.compare_digest(signature, expected):
                return unverified(self.name)
            body = json.loads(payload)
            event, data = body["event"], body["event"]["data"]
            meta = data["metadata"]
            if not isinstance(body, dict) or not isinstance(event, dict) or not isinstance(data, dict) \
                    or not isinstance(meta, dict):
                return unverified(self.name)
            event_id, raw_type = str(event["id"]), event["type"]
            if not isinstance(raw_type, str):
                return unverified(self.name)
            if raw_type in {"charge:confirmed", "charge:resolved"} and meta.get("owner_id"):
                update = LicenseUpdate(owner_id=meta["owner_id"], product_id=meta.get("product_id"),
                                       tenant_id=meta.get("tenant_id") or None,
                                       tier=meta.get("tier") or "standard", purchase_type="one_time",
                                       provider_payment_id=str(data["id"]))
                return NormalizedEvent(self.name, event_id, EventType.PURCHASE,
                                       update=update, raw_type=raw_type)
            return NormalizedEvent(self.name, event_id, EventType.IGNORED, raw_type=raw_type)
        except Exception:
            return unverified(self.name)
