"""Tenant-scoped outbound webhook subscriptions.

Implements [PLANNED] Tenant-scoped webhooks. Per-tenant subscription registry
for events (login, mfa-pass, mfa-fail, role-change, audit-event), HMAC-SHA256
body signing, retry-with-backoff queue.

This is a deliberately self-contained, in-process implementation. The public
surface (subscribe/unsubscribe/list/dispatch/peek_queue) is shaped so the
storage backend can later be swapped to DB rows without touching callers.

Production hardening (DB persistence, distributed retry queue, Prometheus
counters) is left to a follow-up sprint -- the queue here is tenant-scoped,
HMAC-signed, and exercises the retry/backoff path so the contract is real.
"""

from __future__ import annotations

import asyncio
import hashlib
import hmac
import json
import logging
import secrets
import time
import uuid
from typing import Any


from utils.ssrf import pinned_async_client, validate_outbound_url

logger = logging.getLogger("bastion.webhooks_outbound")

# Whitelisted event types. Callers passing anything else get rejected at
# subscribe time so the registry can never hold a typo'd subscription.
EVENT_TYPES: set[str] = {
    "login",
    "mfa-pass",
    "mfa-fail",
    "role-change",
    "audit-event",
}

# Backoff schedule (seconds). 5 attempts total: initial + 4 retries.
RETRY_DELAYS_S: tuple[float, ...] = (1.0, 5.0, 30.0, 120.0)
MAX_ATTEMPTS: int = 1 + len(RETRY_DELAYS_S)
DELIVERY_TIMEOUT_S: float = 10.0

# tenant_id -> list[subscription dict]
_subs: dict[str, list[dict[str, Any]]] = {}
# delivery_id -> dict (last MAX_DELIVERY_LOG kept)
_deliveries: dict[str, dict[str, Any]] = {}
MAX_DELIVERY_LOG = 500

# Pending retry queue: list of dicts
_retry_queue: list[dict[str, Any]] = []


def _now() -> float:
    return time.time()


def _sign(secret: str, body: bytes, timestamp: int) -> str:
    """Compute the v1 HMAC signature header.

    Format: ``t=<unix>,v1=<hexdigest>`` over ``f"{t}.{body.decode()}"``.
    """
    payload = f"{timestamp}.".encode() + body
    digest = hmac.new(secret.encode(), payload, hashlib.sha256).hexdigest()
    return f"t={timestamp},v1={digest}"


def subscribe(
    tenant_id: str,
    url: str,
    events: list[str],
    *,
    description: str | None = None,
) -> dict[str, Any]:
    """Register a tenant subscription. Returns the row including the secret.

    The secret is shown once on creation -- callers must persist it client-side.
    """
    if not tenant_id:
        raise ValueError("tenant_id required")
    if not url.startswith(("http://", "https://")):
        raise ValueError("url must be http(s)")
    # SSRF guard: reject internal/loopback/link-local/metadata targets at subscribe time.
    try:
        validate_outbound_url(url)
    except ValueError as exc:
        raise ValueError(f"url not allowed: {exc}") from exc
    bad = [e for e in events if e not in EVENT_TYPES]
    if bad:
        raise ValueError(f"unknown event(s): {sorted(bad)}")

    sub = {
        "id": str(uuid.uuid4()),
        "tenant_id": tenant_id,
        "url": url,
        "events": list(dict.fromkeys(events)),  # dedupe, preserve order
        "secret": secrets.token_hex(32),
        "description": description or "",
        "created_at": _now(),
        "active": True,
    }
    _subs.setdefault(tenant_id, []).append(sub)
    return dict(sub)


def unsubscribe(tenant_id: str, sub_id: str) -> bool:
    rows = _subs.get(tenant_id) or []
    before = len(rows)
    _subs[tenant_id] = [s for s in rows if s["id"] != sub_id]
    return len(_subs[tenant_id]) < before


def list_subscriptions(tenant_id: str, *, redact_secret: bool = True) -> list[dict[str, Any]]:
    rows = list(_subs.get(tenant_id) or [])
    if redact_secret:
        out: list[dict[str, Any]] = []
        for s in rows:
            r = dict(s)
            r["secret"] = "***"
            out.append(r)
        return out
    return rows


async def _deliver_once(sub: dict[str, Any], event: str, payload: dict[str, Any]) -> dict[str, Any]:
    body = json.dumps({"event": event, "tenant_id": sub["tenant_id"], "data": payload}).encode()
    ts = int(_now())
    headers = {
        "Content-Type": "application/json",
        "X-Bastionary-Event": event,
        "X-Bastionary-Tenant": sub["tenant_id"],
        "X-Bastionary-Signature": _sign(sub["secret"], body, ts),
    }
    delivery_id = str(uuid.uuid4())
    record = {
        "id": delivery_id,
        "subscription_id": sub["id"],
        "tenant_id": sub["tenant_id"],
        "event": event,
        "url": sub["url"],
        "started_at": _now(),
        "status": "pending",
        "attempts": 0,
        "last_error": None,
    }
    _deliveries[delivery_id] = record

    # SSRF guard: re-validate at delivery (defends against post-subscribe DNS rebinding).
    try:
        validate_outbound_url(sub["url"])
    except ValueError as exc:
        record["status"] = "failed"
        record["last_error"] = f"blocked: {exc}"
        record["finished_at"] = _now()
        _trim_log()
        return dict(record)

    for attempt in range(MAX_ATTEMPTS):
        record["attempts"] = attempt + 1
        try:
            async with pinned_async_client(sub["url"], timeout=DELIVERY_TIMEOUT_S, follow_redirects=False) as client:
                resp = await client.post(sub["url"], headers=headers, content=body)
            if 200 <= resp.status_code < 300:
                record["status"] = "delivered"
                record["last_error"] = None
                record["finished_at"] = _now()
                _trim_log()
                return dict(record)
            record["last_error"] = f"HTTP {resp.status_code}"
        except Exception as exc:  # noqa: BLE001 — boundary
            record["last_error"] = f"{type(exc).__name__}: {exc}"
            logger.warning("webhook delivery error", extra={"sub": sub["id"], "err": str(exc)})

        if attempt < MAX_ATTEMPTS - 1:
            await asyncio.sleep(RETRY_DELAYS_S[attempt])

    record["status"] = "failed"
    record["finished_at"] = _now()
    # Park failed delivery on the retry queue for the next sweeper pass.
    _retry_queue.append({"sub_id": sub["id"], "tenant_id": sub["tenant_id"], "event": event, "payload": payload, "queued_at": _now()})
    _trim_log()
    return dict(record)


def _trim_log() -> None:
    if len(_deliveries) <= MAX_DELIVERY_LOG:
        return
    # drop oldest (by started_at)
    keep = sorted(_deliveries.values(), key=lambda r: r["started_at"], reverse=True)[:MAX_DELIVERY_LOG]
    _deliveries.clear()
    for r in keep:
        _deliveries[r["id"]] = r


async def dispatch(tenant_id: str, event: str, payload: dict[str, Any]) -> list[dict[str, Any]]:
    """Fan out an event to every active subscription for `tenant_id`."""
    if event not in EVENT_TYPES:
        raise ValueError(f"unknown event: {event}")
    rows = [s for s in (_subs.get(tenant_id) or []) if s.get("active") and event in s["events"]]
    if not rows:
        return []
    results = await asyncio.gather(*(_deliver_once(s, event, payload) for s in rows), return_exceptions=False)
    return list(results)


def peek_queue() -> list[dict[str, Any]]:
    return list(_retry_queue)


def list_deliveries(tenant_id: str, *, limit: int = 50) -> list[dict[str, Any]]:
    rows = [r for r in _deliveries.values() if r["tenant_id"] == tenant_id]
    rows.sort(key=lambda r: r["started_at"], reverse=True)
    return rows[:limit]


def reset_for_tests() -> None:
    _subs.clear()
    _deliveries.clear()
    _retry_queue.clear()
