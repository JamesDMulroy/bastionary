"""Which payment providers exist, and which are configured here."""
from __future__ import annotations

from utils.errors import NotFoundError, ValidationError

from config import Settings
from payments.base import PaymentProvider

_PROVIDERS: dict[str, type[PaymentProvider]] = {}


def register(cls: type[PaymentProvider]) -> type[PaymentProvider]:
    if not cls.name:
        raise ValueError("a payment provider needs a name")
    _PROVIDERS[cls.name] = cls
    return cls


def all_providers() -> dict[str, type[PaymentProvider]]:
    return dict(_PROVIDERS)


def list_providers(settings: Settings) -> list[dict]:
    out = []
    for name, cls in sorted(_PROVIDERS.items()):
        p = cls()
        out.append({
            "name": name,
            "display_name": p.display_name,
            "available": p.is_available(settings),
            "supports": {
                "checkout": p.supports_checkout,
                "portal": p.supports_portal,
                "refund": p.supports_refund,
                "subscriptions": p.supports_subscriptions,
            },
        })
    return out


def get_provider(name: str, settings: Settings, *, require_available: bool = True) -> PaymentProvider:
    cls = _PROVIDERS.get(name)
    if cls is None:
        raise NotFoundError("Payment provider", name)
    p = cls()
    if require_available and not p.is_available(settings):
        raise ValidationError(f"Payment provider {name} is not configured")
    return p
