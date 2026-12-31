"""Outbound webhook dispatch — sends POST notifications for platform events."""

import asyncio
import hashlib
import hmac
import json
import time
import uuid
from dataclasses import dataclass, field
from datetime import UTC, datetime

from utils.ssrf import pinned_async_client, validate_outbound_url

from services.webhooks_outbound import sign_timestamped


@dataclass
class WebhookEndpoint:
    url: str
    secret: str
    events: list[str]
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    active: bool = True
    created_at: str = field(default_factory=lambda: datetime.now(UTC).replace(tzinfo=None).isoformat())


@dataclass
class WebhookDelivery:
    endpoint_id: str
    event: str
    payload: dict
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    status_code: int | None = None
    response_body: str | None = None
    success: bool = False
    attempts: int = 0
    created_at: str = field(default_factory=lambda: datetime.now(UTC).replace(tzinfo=None).isoformat())


_endpoints: dict[str, WebhookEndpoint] = {}
_deliveries: list[WebhookDelivery] = []


def register_endpoint(url: str, secret: str, events: list[str]) -> WebhookEndpoint:
    # SSRF guard: reject internal/loopback/link-local/metadata targets.
    validate_outbound_url(url)
    endpoint = WebhookEndpoint(url=url, secret=secret, events=events)
    _endpoints[endpoint.id] = endpoint
    return endpoint


def remove_endpoint(endpoint_id: str) -> bool:
    if endpoint_id in _endpoints:
        del _endpoints[endpoint_id]
        return True
    return False


def list_endpoints() -> list[WebhookEndpoint]:
    return list(_endpoints.values())


def _compute_signature(payload_bytes: bytes, secret: str) -> str:
    sig = hmac.new(secret.encode("utf-8"), payload_bytes, hashlib.sha256).hexdigest()
    return f"sha256={sig}"


async def _deliver_single(
    endpoint: WebhookEndpoint, event: str, payload: dict
) -> WebhookDelivery:
    """Send a single webhook delivery to one endpoint."""
    delivery = WebhookDelivery(
        endpoint_id=endpoint.id,
        event=event,
        payload=payload,
    )
    payload_bytes = json.dumps(payload).encode("utf-8")
    signature = _compute_signature(payload_bytes, endpoint.secret)
    headers = {
        "Content-Type": "application/json",
        "X-Webhook-Signature": signature,
        # Timestamped form (t=<unix>,v1=<hex> over "<t>.<body>"): receivers that
        # check it and the age of t are safe from replayed deliveries.
        "X-Bastionary-Signature": sign_timestamped(endpoint.secret, payload_bytes, int(time.time())),
        "X-Webhook-Event": event,
        "X-Webhook-Delivery": delivery.id,
    }
    try:
        validate_outbound_url(endpoint.url)
        async with pinned_async_client(endpoint.url, timeout=10.0, follow_redirects=False) as client:
            resp = await client.post(endpoint.url, headers=headers, content=payload_bytes)
        delivery.status_code = resp.status_code
        delivery.response_body = resp.text
        delivery.success = 200 <= resp.status_code < 300
        delivery.attempts = 1
    except Exception as exc:
        delivery.status_code = 0
        delivery.response_body = str(exc)
        delivery.success = False
        delivery.attempts = 1

    _deliveries.append(delivery)
    return delivery


async def dispatch_event(event: str, payload: dict) -> list[WebhookDelivery]:
    """Dispatch event to all matching endpoints in parallel."""
    targets = [ep for ep in _endpoints.values() if ep.active and event in ep.events]
    if not targets:
        return []
    tasks = [_deliver_single(ep, event, payload) for ep in targets]
    return await asyncio.gather(*tasks)


async def dispatch_with_retry(
    event: str, payload: dict, max_retries: int = 3, delay: float = 1.0
) -> list[WebhookDelivery]:
    """Dispatch with exponential backoff retry for failed deliveries."""
    deliveries = await dispatch_event(event, payload)
    for attempt in range(1, max_retries):
        failed = [d for d in deliveries if not d.success]
        if not failed:
            break
        await asyncio.sleep(delay * (2 ** (attempt - 1)))
        # Retry only failed endpoints
        for d in failed:
            ep = _endpoints.get(d.endpoint_id)
            if ep:
                retry = await _deliver_single(ep, event, payload)
                retry.attempts = attempt + 1
                # Replace the failed delivery with the retry result
                idx = deliveries.index(d)
                deliveries[idx] = retry
    return deliveries


def get_deliveries(endpoint_id: str | None = None, limit: int = 100) -> list[WebhookDelivery]:
    if endpoint_id:
        return [d for d in _deliveries if d.endpoint_id == endpoint_id][-limit:]
    return _deliveries[-limit:]


def clear_deliveries() -> int:
    count = len(_deliveries)
    _deliveries.clear()
    return count
