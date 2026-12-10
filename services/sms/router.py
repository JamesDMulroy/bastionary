"""SMS provider registry + dispatch."""

from __future__ import annotations

from typing import Type

from services.sms.base import SmsProvider, SmsResult
from utils.errors import ValidationError

_REGISTRY: dict[str, Type[SmsProvider]] = {}


def register(cls: Type[SmsProvider]) -> Type[SmsProvider]:
    if not cls.name:
        raise RuntimeError(f"{cls.__name__} must set `name`")
    _REGISTRY[cls.name] = cls
    return cls


def get_provider(name: str | None = None) -> SmsProvider:
    if not name:
        try:
            from config import get_settings
            from services.runtime_config import get_cached
            name = (
                get_cached("sms_provider")
                or getattr(get_settings(), "sms_provider", None)
                or "http"
            )
        except Exception:
            name = "http"
    cls = _REGISTRY.get(name)
    if cls is None:
        available = sorted(_REGISTRY.keys())
        raise ValidationError(f"Unknown SMS provider '{name}'. Available: {available}")
    inst = cls()
    if not inst.is_available():
        raise ValidationError(
            f"SMS provider '{name}' not configured. Set BASTION_{name.upper()}_* env vars."
        )
    return inst


def list_providers() -> list[dict]:
    out: list[dict] = []
    for name in sorted(_REGISTRY.keys()):
        cls = _REGISTRY[name]
        try:
            available = cls().is_available()
        except Exception:
            available = False
        out.append(
            {"name": cls.name, "display_name": cls.display_name, "available": available}
        )
    return out


def registered_names() -> list[str]:
    return sorted(_REGISTRY.keys())


async def send_sms(*, to: str, message: str, provider: str | None = None) -> SmsResult:
    """Convenience helper used by sms_auth.py and other callers."""
    inst = get_provider(provider)
    return await inst.send(to=to, message=message)
