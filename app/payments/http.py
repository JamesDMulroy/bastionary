"""One outbound HTTP call for the payment adapters.

Every adapter talks to its provider's REST API through ``call``: a fixed
timeout, JSON in and out, and every failure turned into a ValidationError that
names the provider but never echoes the provider's response body (it can carry
customer details or key fragments).
"""
from __future__ import annotations

import httpx

from utils.errors import ValidationError

TIMEOUT_SECONDS = 15.0


async def call(provider: str, method: str, url: str, *, headers: dict | None = None,
               json: dict | None = None, data: dict | None = None,
               auth: tuple[str, str] | None = None) -> dict:
    """Send one request; return the decoded JSON object (empty dict for no body)."""
    if not url.startswith("https://"):
        raise ValidationError(f"{provider}: refusing a non-HTTPS API URL")
    try:
        async with httpx.AsyncClient(timeout=TIMEOUT_SECONDS) as client:
            resp = await client.request(method, url, headers=headers, json=json,
                                        data=data, auth=auth)
    except httpx.HTTPError:
        raise ValidationError(f"{provider}: the payment provider could not be reached")
    if resp.status_code >= 400:
        raise ValidationError(f"{provider}: the payment provider refused the request "
                              f"(HTTP {resp.status_code})")
    if not resp.content:
        return {}
    try:
        body = resp.json()
    except ValueError:
        raise ValidationError(f"{provider}: the payment provider sent an unreadable reply")
    return body if isinstance(body, dict) else {"data": body}
