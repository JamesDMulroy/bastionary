"""Payment-provider contract.

An adapter turns one payment service's API into the same small set of calls:
start a checkout, open a billing portal, refund, cancel a subscription, and
turn a signed webhook into a :class:`NormalizedEvent`. The processor
(``payments.processor``) applies that event to licence state exactly once.

Credentials and prices come from ``settings.payment_providers[<name>]``
(env ``BASTION_PAYMENT_PROVIDERS``, JSON). Nothing about any seller or product
is written in code.
"""
from __future__ import annotations

import hashlib
import hmac
import json
import string
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from enum import Enum

from config import Settings


def seal(secret: str, domain: str, values) -> str:
    """HMAC-SHA256 (hex) over ``values`` under ``secret``, bound to ``domain``.

    Checkout details travel through the provider and come back in webhooks,
    where a buyer may also have set them. Sealing what Bastionary set lets a
    webhook grant only what Bastionary offered.
    """
    canonical = json.dumps(["" if v is None else str(v) for v in values], separators=(",", ":"))
    return hmac.new(secret.encode(), domain.encode() + b"|" + canonical.encode(),
                    hashlib.sha256).hexdigest()


def seal_ok(secret: str | None, domain: str, values, tag, length: int = 64) -> bool:
    """True when ``tag`` is the first ``length`` hex digits of ``seal(...)``."""
    if (not secret or not isinstance(tag, str) or len(tag) != length
            or any(c not in string.hexdigits for c in tag)):
        return False
    return hmac.compare_digest(seal(secret, domain, values)[:length], tag.lower())


class EventType(str, Enum):
    PURCHASE = "purchase"
    SUBSCRIPTION_CREATED = "subscription_created"
    SUBSCRIPTION_RENEWED = "subscription_renewed"
    SUBSCRIPTION_CANCELLED = "subscription_cancelled"
    REFUND = "refund"
    PAYMENT_FAILED = "payment_failed"
    IGNORED = "ignored"


@dataclass
class LicenseUpdate:
    """What a payment means for a licence. ``product_id`` is the App id."""
    owner_id: str | None = None
    product_id: str | None = None
    tenant_id: str | None = None
    tier: str = "standard"
    purchase_type: str = "one_time"
    provider_customer_id: str | None = None
    provider_subscription_id: str | None = None
    provider_payment_id: str | None = None
    reason: str | None = None
    metadata: dict = field(default_factory=dict)


@dataclass
class NormalizedEvent:
    provider: str
    event_id: str
    event_type: EventType
    handled: bool = True  # False: signature or parse failure; never changes state
    update: LicenseUpdate | None = None
    raw_type: str = ""


@dataclass
class CheckoutResult:
    checkout_url: str
    session_id: str
    provider: str


@dataclass
class PortalResult:
    portal_url: str
    provider: str


def unverified(provider: str, raw_type: str = "") -> NormalizedEvent:
    """The event an adapter returns when a webhook fails its signature or parse."""
    return NormalizedEvent(provider=provider, event_id="", event_type=EventType.IGNORED,
                           handled=False, raw_type=raw_type)


class PaymentProvider(ABC):
    name: str = ""
    display_name: str = ""
    supports_checkout = False
    supports_portal = False
    supports_refund = False
    supports_subscriptions = False

    def creds(self, settings: Settings) -> dict:
        block = (settings.payment_providers or {}).get(self.name)
        return block if isinstance(block, dict) else {}

    def price_for(self, settings: Settings, product_slug: str) -> dict:
        """This provider's price settings for one product, or {} when it is not sold."""
        prices = self.creds(settings).get("products") or {}
        price = prices.get(product_slug) if isinstance(prices, dict) else None
        return price if isinstance(price, dict) else {}

    @abstractmethod
    def is_available(self, settings: Settings) -> bool:
        """True when the provider is configured well enough to take payments."""

    @abstractmethod
    async def create_checkout(self, settings: Settings, *, product, owner_id: str,
                              success_url: str, cancel_url: str,
                              tenant_id: str | None = None, tier: str = "standard") -> CheckoutResult:
        """Start a hosted checkout whose webhook names owner_id, product.app_id and tenant_id."""

    async def create_portal(self, settings: Settings, *, provider_customer_id: str,
                            return_url: str) -> PortalResult:
        raise NotImplementedError(f"{self.name} has no billing portal")

    async def refund(self, settings: Settings, *, provider_payment_id: str) -> dict:
        raise NotImplementedError(f"{self.name} refunds are not supported")

    async def cancel_subscription(self, settings: Settings, *, provider_subscription_id: str) -> dict:
        raise NotImplementedError(f"{self.name} subscriptions are not supported")

    @abstractmethod
    def parse_webhook(self, settings: Settings, payload: bytes, headers: dict) -> NormalizedEvent:
        """Verify the signature FIRST; on any failure return ``unverified(self.name)``.

        ``headers`` has lower-case keys. Must never raise on bad input.
        """
