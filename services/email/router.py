"""Email provider registry + dispatch."""

from __future__ import annotations

from typing import Type

from services.email.base import EmailProvider, EmailResult
from utils.errors import ValidationError

_REGISTRY: dict[str, Type[EmailProvider]] = {}


def register(cls: Type[EmailProvider]) -> Type[EmailProvider]:
    if not cls.name:
        raise RuntimeError(f"{cls.__name__} must set `name`")
    _REGISTRY[cls.name] = cls
    return cls


def get_provider(name: str | None = None) -> EmailProvider:
    if not name:
        try:
            from config import get_settings
            from services.runtime_config import get_cached
            name = (
                get_cached("email_provider")
                or getattr(get_settings(), "email_provider", None)
                or "smtp"
            )
        except Exception:
            name = "smtp"
    cls = _REGISTRY.get(name)
    if cls is None:
        raise ValidationError(
            f"Unknown email provider '{name}'. Available: {sorted(_REGISTRY.keys())}"
        )
    inst = cls()
    if not inst.is_available():
        raise ValidationError(
            f"Email provider '{name}' not configured. Set BASTION_{name.upper()}_* env vars."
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


async def send_email(
    *,
    to: str,
    subject: str,
    html: str,
    text: str | None = None,
    from_addr: str | None = None,
    reply_to: str | None = None,
    provider: str | None = None,
) -> EmailResult:
    inst = get_provider(provider)
    if not from_addr:
        # Canonical sender override (BASTION_EMAIL_FROM) wins over each provider's
        # own from-address when no per-message from is supplied (NXT-23 enabler).
        from config import get_settings
        from_addr = get_settings().email_from or None
    return await inst.send(
        to=to, subject=subject, html=html, text=text, from_addr=from_addr, reply_to=reply_to
    )
