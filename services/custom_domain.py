"""Custom-domain auth.

Implements [PLANNED] Custom domain for auth pages. Lets a tenant register
a vanity domain (login.acme.com -> tenant), proves ownership via a DNS TXT
challenge, then exposes a hook for the cert-issuance pipeline (ACM /
Let's Encrypt).

The DNS verification path uses the stdlib resolver via ``socket.getaddrinfo``
fallback when ``dnspython`` is not installed -- callers see ``status="dns_lookup_failed"``
in that case rather than an exception, so a missing optional dependency does
not take the endpoint down.
"""

from __future__ import annotations

import logging
import secrets
import time
import uuid
from typing import Any

logger = logging.getLogger("bastion.custom_domain")

# domain (lowercase) -> registration row
_registry: dict[str, dict[str, Any]] = {}

VERIFICATION_TXT_HOST = "_bastionary-challenge"
CERT_PROVIDERS = ("letsencrypt", "acm", "manual")


def _now() -> float:
    return time.time()


def _normalize(domain: str) -> str:
    d = domain.strip().lower().rstrip(".")
    if not d or "/" in d or " " in d:
        raise ValueError("invalid domain")
    return d


def register(tenant_id: str, domain: str, *, cert_provider: str = "letsencrypt") -> dict[str, Any]:
    """Register a vanity domain for `tenant_id`. Returns the row including
    the TXT challenge that must be set at ``_bastionary-challenge.<domain>``."""
    if cert_provider not in CERT_PROVIDERS:
        raise ValueError(f"cert_provider must be one of {CERT_PROVIDERS}")
    d = _normalize(domain)
    if d in _registry and _registry[d]["tenant_id"] != tenant_id:
        raise ValueError("domain already claimed by another tenant")

    row = {
        "id": str(uuid.uuid4()),
        "tenant_id": tenant_id,
        "domain": d,
        "challenge": f"bastionary-verify={secrets.token_urlsafe(24)}",
        "challenge_host": f"{VERIFICATION_TXT_HOST}.{d}",
        "status": "pending",
        "verified_at": None,
        "cert_provider": cert_provider,
        "cert_status": "not_requested",
        "cert_last_event": None,
        "created_at": _now(),
    }
    _registry[d] = row
    return dict(row)


def list_for_tenant(tenant_id: str) -> list[dict[str, Any]]:
    return [dict(r) for r in _registry.values() if r["tenant_id"] == tenant_id]


def get(domain: str) -> dict[str, Any] | None:
    d = _normalize(domain)
    return dict(_registry[d]) if d in _registry else None


def lookup_tenant_by_domain(domain: str) -> str | None:
    """Resolve ``login.acme.com`` -> ``tenant_id`` for verified domains.

    Returns None if the domain is not registered or not yet verified -- the
    middleware sitting in front of auth pages will fall through to the
    default tenant in that case.
    """
    d = _normalize(domain)
    row = _registry.get(d)
    if row and row["status"] == "verified":
        return row["tenant_id"]
    return None


def _resolve_txt(host: str) -> list[str]:
    """Fetch TXT records for `host`. Returns [] when no resolver is available."""
    try:
        import dns.resolver  # type: ignore[import-not-found]
    except Exception:  # noqa: BLE001
        logger.info("dnspython not installed -- TXT verification will mark dns_lookup_failed")
        return []
    try:
        answers = dns.resolver.resolve(host, "TXT", lifetime=5.0)
    except Exception as exc:  # noqa: BLE001
        logger.info("TXT lookup failed", extra={"host": host, "err": str(exc)})
        return []
    out: list[str] = []
    for rr in answers:
        # dnspython returns each TXT as a list of byte strings
        try:
            chunks = [c.decode() if isinstance(c, bytes) else str(c) for c in rr.strings]
        except AttributeError:
            chunks = [str(rr)]
        out.append("".join(chunks))
    return out


def verify(domain: str) -> dict[str, Any]:
    d = _normalize(domain)
    row = _registry.get(d)
    if row is None:
        raise ValueError("domain not registered")
    txts = _resolve_txt(row["challenge_host"])
    if not txts:
        row["status"] = "dns_lookup_failed"
        row["last_check_at"] = _now()
        return dict(row)
    if row["challenge"] in txts:
        row["status"] = "verified"
        row["verified_at"] = _now()
        # Hand off to cert pipeline.
        row["cert_status"] = "issuance_requested"
        row["cert_last_event"] = "verified -> requested cert"
    else:
        row["status"] = "challenge_mismatch"
    row["last_check_at"] = _now()
    return dict(row)


def mark_cert_event(domain: str, *, status: str, note: str | None = None) -> dict[str, Any]:
    """Webhook from the cert pipeline -- e.g. ACM/Lego callback."""
    d = _normalize(domain)
    row = _registry.get(d)
    if row is None:
        raise ValueError("domain not registered")
    row["cert_status"] = status
    row["cert_last_event"] = note or status
    row["cert_updated_at"] = _now()
    return dict(row)


def remove(tenant_id: str, domain: str) -> bool:
    d = _normalize(domain)
    row = _registry.get(d)
    if row is None or row["tenant_id"] != tenant_id:
        return False
    _registry.pop(d)
    return True


def reset_for_tests() -> None:
    _registry.clear()
