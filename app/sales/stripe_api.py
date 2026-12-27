"""The few Stripe calls licence sales needs, over Stripe's REST API.

No Stripe SDK: three endpoints and the webhook signature check are all we use,
and fewer dependencies keep the supply chain small.
"""

from __future__ import annotations

import hashlib
import hmac
import json
import re
import time
from urllib.parse import urlencode

import httpx

from config import get_settings
from sales import SalesError

_API = "https://api.stripe.com/v1"
_TOLERANCE_SECONDS = 300


def _key() -> str:
    key = get_settings().stripe_secret_key
    if not key:
        raise SalesError("SALES_UNAVAILABLE", "Stripe is not configured", 503)
    return key


def _flatten(data: dict, prefix: str = "") -> list[tuple[str, str]]:
    """Encode nested dicts/lists the way Stripe's form API expects."""
    out: list[tuple[str, str]] = []
    for k, v in data.items():
        name = f"{prefix}[{k}]" if prefix else str(k)
        if isinstance(v, dict):
            out.extend(_flatten(v, name))
        elif isinstance(v, list):
            for i, item in enumerate(v):
                if isinstance(item, dict):
                    out.extend(_flatten(item, f"{name}[{i}]"))
                else:
                    out.append((f"{name}[{i}]", str(item)))
        elif isinstance(v, bool):
            out.append((name, "true" if v else "false"))
        elif v is not None:
            out.append((name, str(v)))
    return out


async def _call(method: str, path: str, data: dict | None = None, key: str | None = None) -> dict:
    try:
        async with httpx.AsyncClient(timeout=15.0) as client:
            # Encode the form ourselves: httpx treats a list passed as data= as a
            # sync byte stream, which an AsyncClient refuses.
            body = urlencode(_flatten(data)).encode() if data else None
            headers = {"Content-Type": "application/x-www-form-urlencoded"} if body else None
            resp = await client.request(
                method, f"{_API}{path}", auth=(key or _key(), ""), content=body, headers=headers,
            )
    except httpx.HTTPError:
        raise SalesError("PAYMENT_PROVIDER_UNAVAILABLE", "The payment provider could not be reached", 502)
    if resp.status_code >= 400:
        raise SalesError("PAYMENT_PROVIDER_ERROR", "The payment provider refused the request", 502)
    return resp.json()


async def create_checkout_session(params: dict) -> dict:
    return await _call("POST", "/checkout/sessions", params)


async def retrieve_checkout_session(session_id: str) -> dict:
    if not session_id.startswith("cs_") or not session_id.replace("_", "").isalnum() or len(session_id) > 255:
        raise SalesError("VALIDATION_ERROR", "Invalid checkout session id", 400)
    return await _call("GET", f"/checkout/sessions/{session_id}")


async def checkout_session_ids_for_payment(payment_intent: str) -> list[str]:
    """Ids of the checkout sessions that created one payment intent."""
    if not re.fullmatch(r"pi_[A-Za-z0-9]{1,200}", payment_intent or ""):
        raise SalesError("VALIDATION_ERROR", "Invalid payment intent id", 400)
    page = await _call("GET", f"/checkout/sessions?{urlencode({'payment_intent': payment_intent, 'limit': 100})}")
    return [s["id"] for s in page.get("data") or [] if isinstance(s, dict) and isinstance(s.get("id"), str)]


def verify_webhook(payload: bytes, signature_header: str, now: float | None = None,
                   secret: str | None = None) -> dict:
    """Check a Stripe-Signature header and return the parsed event, or raise."""
    secret = secret or get_settings().stripe_webhook_secret
    if not secret:
        raise SalesError("SALES_UNAVAILABLE", "Stripe webhook is not configured", 503)
    timestamp, signatures = None, []
    for part in (signature_header or "").split(","):
        k, _, v = part.strip().partition("=")
        if k == "t":
            timestamp = v
        elif k == "v1":
            signatures.append(v)
    if not timestamp or not (timestamp.isascii() and timestamp.isdigit()) or not signatures:
        raise SalesError("INVALID_SIGNATURE", "Missing or malformed Stripe signature", 400)
    if abs((now if now is not None else time.time()) - int(timestamp)) > _TOLERANCE_SECONDS:
        raise SalesError("INVALID_SIGNATURE", "Stripe signature is too old", 400)
    expected = hmac.new(secret.encode(), timestamp.encode() + b"." + payload, hashlib.sha256).hexdigest()
    if not any(hmac.compare_digest(expected, s) for s in signatures):
        raise SalesError("INVALID_SIGNATURE", "Stripe signature does not match", 400)
    try:
        event = json.loads(payload)
    except ValueError:
        raise SalesError("VALIDATION_ERROR", "Webhook body is not JSON", 400)
    if not isinstance(event, dict):
        raise SalesError("VALIDATION_ERROR", "Webhook body is not an event", 400)
    return event
