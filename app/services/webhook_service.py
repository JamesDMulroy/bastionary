"""Webhook delivery engine — DB-backed registration, HMAC signing, async delivery with retries."""

import asyncio
import hashlib
import hmac
import json
import logging
import os
import time
from collections import defaultdict
from datetime import UTC, datetime

import httpx
from models.webhook import WebhookDeadLetter, WebhookDelivery, WebhookEndpoint, WebhookQueueItem
from sqlalchemy import and_, func, select
from sqlalchemy.ext.asyncio import AsyncSession
from utils.ssrf import pinned_async_client, validate_outbound_url

from services.webhooks_outbound import sign_timestamped

logger = logging.getLogger("bastion.webhooks")

# Valid event types
EVENT_TYPES = {
    "user.created", "user.updated",
    "license.activated", "license.deactivated",
    "team.created", "member.added",
    "app.installed", "key.rotated",
    "system.alert",
}

# Fields to strip from payloads before delivery
SENSITIVE_FIELDS = {
    "password", "password_hash", "secret", "token", "refresh_token",
    "access_token", "api_key", "api_key_hash", "mfa_secret",
    "credit_card", "ssn", "private_key",
}

# Rate limit: max deliveries per minute per endpoint
RATE_LIMIT_PER_MINUTE = 100

# Retry backoff schedule (seconds)
RETRY_DELAYS = [1.0, 5.0, 30.0]

# In-memory rate limit tracker (endpoint_id -> list of timestamps)
_rate_buckets: dict[str, list[float]] = defaultdict(list)

# In-memory batching buffers keyed by endpoint_id
_batch_buffers: dict[str, list[dict]] = defaultdict(list)
_batch_tasks: dict[str, asyncio.Task] = {}


def _queue_backend() -> str:
    return os.getenv("BASTION_WEBHOOK_BACKEND", "direct").strip().lower()


def _sanitize_payload(data: dict) -> dict:
    """Recursively strip sensitive fields from payload."""
    cleaned = {}
    for key, value in data.items():
        if key.lower() in SENSITIVE_FIELDS:
            cleaned[key] = "***REDACTED***"
        elif isinstance(value, dict):
            cleaned[key] = _sanitize_payload(value)
        elif isinstance(value, list):
            cleaned[key] = [
                _sanitize_payload(item) if isinstance(item, dict) else item
                for item in value
            ]
        else:
            cleaned[key] = value
    return cleaned


def _compute_signature(payload_bytes: bytes, secret: str) -> str:
    """HMAC-SHA256 signature for webhook payload verification."""
    sig = hmac.new(secret.encode("utf-8"), payload_bytes, hashlib.sha256).hexdigest()
    return f"sha256={sig}"


def verify_signature(payload_bytes: bytes, secret: str, provided: str | None) -> bool:
    """Verify an incoming webhook signature header against the computed HMAC.

    Expects header in format: 'sha256=<hex>'. Returns True on match.
    """
    if not provided or not isinstance(provided, str):
        return False
    try:
        scheme, hexsig = provided.split("=", 1)
    except ValueError:
        return False
    if scheme.lower() != "sha256" or not hexsig:
        return False
    expected = hmac.new(secret.encode("utf-8"), payload_bytes, hashlib.sha256).hexdigest()
    # Use hmac.compare_digest to mitigate timing attacks
    return hmac.compare_digest(hexsig, expected)


def _check_rate_limit(endpoint_id: str) -> bool:
    """Return True if endpoint is within rate limit, False if exceeded."""
    now = time.monotonic()
    cutoff = now - 60.0
    bucket = _rate_buckets[endpoint_id]
    # Prune old entries
    _rate_buckets[endpoint_id] = [t for t in bucket if t > cutoff]
    if len(_rate_buckets[endpoint_id]) >= RATE_LIMIT_PER_MINUTE:
        return False
    _rate_buckets[endpoint_id].append(now)
    return True


class WebhookService:
    """Webhook registration, delivery, and lifecycle management."""

    # -- Registration ---------------------------------------------------------

    @staticmethod
    async def register(
        db: AsyncSession,
        url: str,
        secret: str,
        events: list[str],
        app_id: str | None = None,
        description: str | None = None,
        batch_mode: bool = False,
        batch_window_seconds: int = 5,
    ) -> WebhookEndpoint:
        """Register a new webhook endpoint."""
        invalid = set(events) - EVENT_TYPES
        if invalid:
            raise ValueError(f"Invalid event types: {', '.join(sorted(invalid))}")
        if not url.startswith(("http://", "https://")):
            raise ValueError("URL must start with http:// or https://")
        # SSRF guard at registration: reject internal/metadata targets up front.
        validate_outbound_url(url)

        endpoint = WebhookEndpoint(
            url=url,
            secret=secret,
            events=events,
            app_id=app_id,
            description=description,
            batch_mode=bool(batch_mode),
            batch_window_seconds=int(batch_window_seconds or 5),
        )
        db.add(endpoint)
        await db.flush()
        return endpoint

    @staticmethod
    async def get(db: AsyncSession, endpoint_id: str) -> WebhookEndpoint | None:
        result = await db.execute(
            select(WebhookEndpoint).where(WebhookEndpoint.id == endpoint_id)
        )
        return result.scalar_one_or_none()

    @staticmethod
    async def list_endpoints(
        db: AsyncSession, offset: int = 0, limit: int = 50
    ) -> tuple[list[WebhookEndpoint], int]:
        """Return paginated endpoints and total count."""
        total_q = await db.execute(select(func.count(WebhookEndpoint.id)))
        total = total_q.scalar() or 0
        result = await db.execute(
            select(WebhookEndpoint)
            .order_by(WebhookEndpoint.created_at.desc())
            .offset(offset).limit(limit)
        )
        return list(result.scalars().all()), total

    @staticmethod
    async def update(
        db: AsyncSession, endpoint_id: str, **fields
    ) -> WebhookEndpoint | None:
        endpoint = await WebhookService.get(db, endpoint_id)
        if not endpoint:
            return None
        allowed = {"url", "secret", "events", "active", "description", "app_id", "batch_mode", "batch_window_seconds"}
        for key, value in fields.items():
            if key in allowed and value is not None:
                if key == "events":
                    invalid = set(value) - EVENT_TYPES
                    if invalid:
                        raise ValueError(f"Invalid event types: {', '.join(sorted(invalid))}")
                if key == "url":
                    # SSRF guard: a URL update must not repoint at an internal target.
                    validate_outbound_url(value)
                setattr(endpoint, key, value)
        await db.flush()
        return endpoint

    @staticmethod
    async def delete(db: AsyncSession, endpoint_id: str) -> bool:
        endpoint = await WebhookService.get(db, endpoint_id)
        if not endpoint:
            return False
        await db.delete(endpoint)
        await db.flush()
        return True

    # -- Delivery -------------------------------------------------------------

    @staticmethod
    def _reject_internal_redirect(resp) -> None:
        """Raise if a redirect response points at an internal/metadata host.

        We never follow redirects automatically, but a 3xx Location pointing at
        169.254.169.254 / loopback / RFC1918 is an SSRF attempt and must fail
        the delivery rather than be silently treated as a non-2xx response.
        """
        if 300 <= resp.status_code < 400:
            location = resp.headers.get("location") or resp.headers.get("Location")
            if location:
                # Resolve relative redirects against the original request URL.
                target = str(httpx.URL(resp.request.url).join(location)) if resp.request else location
                validate_outbound_url(target)

    @staticmethod
    async def _deliver_single(
        endpoint: WebhookEndpoint, event_type: str, payload: dict
    ) -> WebhookDelivery:
        """Send payload to a single endpoint (no retries). Returns a delivery record."""
        sanitized = _sanitize_payload(payload)
        payload_bytes = json.dumps({
            "event": event_type,
            "timestamp": datetime.now(UTC).replace(tzinfo=None).isoformat(),
            "data": sanitized,
        }, default=str).encode("utf-8")

        signature = _compute_signature(payload_bytes, endpoint.secret)
        headers = {
            "Content-Type": "application/json",
            "X-Webhook-Signature": signature,
            # Timestamped form (t=<unix>,v1=<hex> over "<t>.<body>"): receivers that
            # check it and the age of t are safe from replayed deliveries.
            "X-Bastionary-Signature": sign_timestamped(endpoint.secret, payload_bytes, int(time.time())),
            "X-Webhook-Event": event_type,
            "User-Agent": "Bastionary-Webhooks/1.0",
        }

        delivery = WebhookDelivery(
            endpoint_id=endpoint.id,
            event_type=event_type,
            payload=sanitized,
        )

        start = time.monotonic()
        try:
            # SSRF guard: refuse delivery to internal/loopback/link-local/metadata
            # targets, resolving the hostname so DNS-based bypasses are caught.
            # pinned_async_client also closes the DNS-rebinding/TOCTOU window by
            # connecting only to the validated public IP (TLS verification kept).
            # follow_redirects stays False so a 3xx is never auto-fetched; any
            # redirect to an internal host is rejected below.
            async with pinned_async_client(endpoint.url, timeout=10.0, follow_redirects=False) as client:
                resp = await client.post(endpoint.url, headers=headers, content=payload_bytes)
                WebhookService._reject_internal_redirect(resp)
                elapsed = (time.monotonic() - start) * 1000
                delivery.status_code = resp.status_code
                delivery.response_time_ms = round(elapsed, 2)
                delivery.success = 200 <= resp.status_code < 300
                delivery.attempts = 1
        except Exception as exc:
            elapsed = (time.monotonic() - start) * 1000
            delivery.status_code = 0
            delivery.response_time_ms = round(elapsed, 2)
            delivery.success = False
            delivery.attempts = 1
            delivery.error_message = str(exc)[:2000]

        return delivery

    @staticmethod
    async def deliver_with_retry(
        db: AsyncSession,
        endpoint: WebhookEndpoint,
        event_type: str,
        payload: dict,
    ) -> WebhookDelivery:
        """Deliver to one endpoint with exponential backoff retries (1s, 5s, 25s)."""
        if not _check_rate_limit(endpoint.id):
            delivery = WebhookDelivery(
                endpoint_id=endpoint.id,
                event_type=event_type,
                payload=_sanitize_payload(payload),
                status_code=429,
                success=False,
                attempts=0,
                error_message="Rate limit exceeded (100/min)",
            )
            db.add(delivery)
            await db.flush()
            return delivery

        delivery = await WebhookService._deliver_single(endpoint, event_type, payload)

        for attempt_idx, delay in enumerate(RETRY_DELAYS):
            if delivery.success:
                break
            await asyncio.sleep(delay)
            retry = await WebhookService._deliver_single(endpoint, event_type, payload)
            delivery.status_code = retry.status_code
            delivery.response_time_ms = retry.response_time_ms
            delivery.success = retry.success
            delivery.error_message = retry.error_message
            delivery.attempts = attempt_idx + 2  # 1-indexed, +1 for initial

        # Dead letter: enqueue after all retries exhausted
        if not delivery.success:
            delivery.attempts = len(RETRY_DELAYS) + 1
            dlq = WebhookDeadLetter(
                endpoint_id=endpoint.id,
                event_type=event_type,
                payload=delivery.payload,
                attempts=delivery.attempts,
                last_error=delivery.error_message,
            )
            db.add(dlq)
            failed_count_q = await db.execute(
                select(func.count(WebhookDeadLetter.id)).where(WebhookDeadLetter.endpoint_id == endpoint.id)
            )
            failed_count = failed_count_q.scalar() or 0
            if failed_count >= 3:
                endpoint.dead = True
                logger.warning("Endpoint %s marked dead after multiple failures (DLQ=%d)", endpoint.id, failed_count)

        db.add(delivery)
        await db.flush()
        return delivery

    @staticmethod
    async def enqueue_delivery(
        db: AsyncSession,
        endpoint: WebhookEndpoint,
        event_type: str,
        payload: dict,
    ) -> WebhookQueueItem:
        item = WebhookQueueItem(
            endpoint_id=endpoint.id,
            event_type=event_type,
            payload=_sanitize_payload(payload),
        )
        db.add(item)
        await db.flush()
        return item

    @staticmethod
    async def process_queue(
        db: AsyncSession,
        *,
        limit: int = 100,
    ) -> dict:
        now = datetime.now(UTC).replace(tzinfo=None)
        items = (
            await db.execute(
                select(WebhookQueueItem)
                .where(
                    WebhookQueueItem.status == "pending",
                    WebhookQueueItem.available_at <= now,
                )
                .order_by(WebhookQueueItem.created_at.asc())
                .limit(limit)
            )
        ).scalars().all()

        processed = 0
        delivered = 0
        failed = 0
        for item in items:
            item.status = "processing"
            endpoint = await WebhookService.get(db, item.endpoint_id)
            if not endpoint or not endpoint.active or endpoint.dead:
                item.status = "failed"
                item.last_error = "Endpoint unavailable"
                failed += 1
                processed += 1
                continue
            delivery = await WebhookService.deliver_with_retry(db, endpoint, item.event_type, item.payload)
            processed += 1
            if delivery.success:
                item.status = "delivered"
                delivered += 1
            else:
                item.status = "failed"
                item.last_error = delivery.error_message
                failed += 1
            item.attempts = (item.attempts or 0) + 1
        await db.flush()
        return {
            "backend": _queue_backend(),
            "processed": processed,
            "delivered": delivered,
            "failed": failed,
        }

    @staticmethod
    async def queue_stats(db: AsyncSession) -> dict:
        rows = (
            await db.execute(
                select(WebhookQueueItem.status, func.count(WebhookQueueItem.id))
                .group_by(WebhookQueueItem.status)
            )
        ).all()
        counts = {status: count for status, count in rows}
        return {
            "backend": _queue_backend(),
            "counts": counts,
            "total": sum(counts.values()),
        }

    @staticmethod
    async def dispatch_event(
        db: AsyncSession, event_type: str, payload: dict
    ) -> list[WebhookDelivery]:
        """Dispatch an event to all matching active (non-dead) endpoints.\n\n        Supports per-endpoint batch mode: when enabled, events for that endpoint\n        are accumulated for the configured window (default 5s) and sent as a\n        single batched payload.\n        """
        result = await db.execute(
            select(WebhookEndpoint).where(
                and_(
                    WebhookEndpoint.active == True,
                    WebhookEndpoint.dead == False,
                )
            )
        )
        endpoints = result.scalars().all()

        deliveries: list[WebhookDelivery] = []
        # NOTE: AsyncSession is NOT safe for concurrent use across asyncio tasks.
        # Deliveries that share `db` must run sequentially. Batched deliveries
        # spin up their own session in _flush_batch_after.
        for ep in endpoints:
            if event_type not in (ep.events or []):
                continue
            if getattr(ep, "batch_mode", False):
                WebhookService._enqueue_batch(ep, event_type, payload)
                continue
            if _queue_backend() in {"queue", "db_queue", "kafka"}:
                await WebhookService.enqueue_delivery(db, ep, event_type, payload)
                continue
            try:
                delivery = await WebhookService.deliver_with_retry(db, ep, event_type, payload)
                deliveries.append(delivery)
            except Exception as exc:
                logger.error("Webhook delivery error for %s: %s", ep.id, exc)

        return deliveries

    # -- Delivery History -----------------------------------------------------

    @staticmethod
    async def get_deliveries(
        db: AsyncSession,
        endpoint_id: str,
        offset: int = 0,
        limit: int = 50,
    ) -> tuple[list[WebhookDelivery], int]:
        total_q = await db.execute(
            select(func.count(WebhookDelivery.id)).where(
                WebhookDelivery.endpoint_id == endpoint_id
            )
        )
        total = total_q.scalar() or 0
        result = await db.execute(
            select(WebhookDelivery)
            .where(WebhookDelivery.endpoint_id == endpoint_id)
            .order_by(WebhookDelivery.created_at.desc())
            .offset(offset).limit(limit)
        )
        return list(result.scalars().all()), total

    # -- Retry Failed ---------------------------------------------------------

    @staticmethod
    async def retry_failed(db: AsyncSession, endpoint_id: str) -> list[WebhookDelivery]:
        """Retry all failed deliveries for an endpoint. Also reactivates dead endpoints."""
        endpoint = await WebhookService.get(db, endpoint_id)
        if not endpoint:
            return []

        # Reactivate if dead
        if endpoint.dead:
            endpoint.dead = False

        # Pull from DLQ
        result = await db.execute(
            select(WebhookDeadLetter)
            .where(WebhookDeadLetter.endpoint_id == endpoint_id)
            .order_by(WebhookDeadLetter.created_at.desc())
            .limit(100)
        )
        failed = list(result.scalars().all())

        new_deliveries: list[WebhookDelivery] = []
        for dlq in failed:
            delivery = await WebhookService.deliver_with_retry(db, endpoint, dlq.event_type, dlq.payload)
            new_deliveries.append(delivery)
            if delivery.success:
                await db.delete(dlq)
        await db.flush()

        return new_deliveries

    # -- Health Check ---------------------------------------------------------

    @staticmethod
    async def health_check(db: AsyncSession, endpoint_id: str) -> dict:
        """Ping an endpoint to verify it's alive."""
        endpoint = await WebhookService.get(db, endpoint_id)
        if not endpoint:
            return {"alive": False, "error": "Endpoint not found"}

        start = time.monotonic()
        try:
            # pinned_async_client validates + pins to the validated public IP,
            # closing the DNS-rebinding window in the health-check path too.
            async with pinned_async_client(endpoint.url, timeout=5.0, follow_redirects=False) as client:
                resp = await client.post(
                    endpoint.url,
                    headers={
                        "Content-Type": "application/json",
                        "X-Webhook-Event": "ping",
                        "User-Agent": "Bastionary-Webhooks/1.0",
                    },
                    content=json.dumps({"event": "ping", "timestamp": datetime.now(UTC).replace(tzinfo=None).isoformat()}).encode(),
                )
                WebhookService._reject_internal_redirect(resp)
                elapsed = round((time.monotonic() - start) * 1000, 2)
                alive = 200 <= resp.status_code < 300
                if alive and endpoint.dead:
                    endpoint.dead = False
                    await db.flush()
                return {
                    "alive": alive,
                    "status_code": resp.status_code,
                    "response_time_ms": elapsed,
                }
        except Exception as exc:
            elapsed = round((time.monotonic() - start) * 1000, 2)
            return {"alive": False, "error": str(exc)[:500], "response_time_ms": elapsed}

    # -- Test Event -----------------------------------------------------------

    @staticmethod
    async def send_test(db: AsyncSession, endpoint_id: str) -> WebhookDelivery | None:
        """Send a test event to a specific endpoint."""
        endpoint = await WebhookService.get(db, endpoint_id)
        if not endpoint:
            return None
        payload = {
            "event": "system.alert",
            "message": "This is a test webhook delivery from Bastionary.",
        }
        delivery = await WebhookService.deliver_with_retry(db, endpoint, "system.alert", payload)
        return delivery







    # -- Batching -------------------------------------------------------------

    @staticmethod
    def _enqueue_batch(endpoint: WebhookEndpoint, event_type: str, payload: dict) -> None:
        """Add an event to the in-memory buffer and schedule a flush if needed."""
        buf = _batch_buffers[endpoint.id]
        buf.append({
            "event": event_type,
            "timestamp": datetime.now(UTC).replace(tzinfo=None).isoformat(),
            "data": _sanitize_payload(payload),
        })
        task = _batch_tasks.get(endpoint.id)
        if task is None or task.done():
            window = max(1, int(getattr(endpoint, "batch_window_seconds", 5) or 5))
            # Keep a hard reference so the task isn't garbage-collected mid-flight.
            new_task = asyncio.create_task(
                WebhookService._flush_batch_after(endpoint.id, window)
            )
            _batch_tasks[endpoint.id] = new_task

    @staticmethod
    async def _flush_batch_after(endpoint_id: str, window_seconds: int) -> None:
        """Flush the batch buffer after a delay using a fresh DB session.

        The originating request's session will almost certainly be closed by the
        time this fires, so we open our own session from the module-level factory.
        """
        await asyncio.sleep(window_seconds)
        events = _batch_buffers.pop(endpoint_id, [])
        if not events:
            return
        batch_payload = {"batch": True, "events": events}
        try:
            # Import here to avoid a circular import at module load.
            from database import async_session
            async with async_session() as session:
                endpoint = await WebhookService.get(session, endpoint_id)
                if not endpoint:
                    logger.warning("Batch flush: endpoint %s no longer exists", endpoint_id)
                    return
                await WebhookService.deliver_with_retry(session, endpoint, "batch", batch_payload)
                await session.commit()
        except Exception as exc:
            logger.error("Batch delivery failed for %s: %s", endpoint_id, exc)

    # -- DLQ Listing ----------------------------------------------------------

    @staticmethod
    async def pause_endpoint(db: AsyncSession, endpoint_id: str) -> WebhookEndpoint | None:
        """Pause a webhook endpoint — stops delivery without marking it dead.

        Sets active=False. Use resume_endpoint to re-enable.
        Dead endpoints cannot be paused (they need manual review first).
        """
        endpoint = await WebhookService.get(db, endpoint_id)
        if not endpoint:
            return None
        if endpoint.dead:
            raise ValueError("Cannot pause a dead endpoint; fix delivery errors first")
        endpoint.active = False
        await db.flush()
        logger.info("webhook_paused endpoint=%s", endpoint_id)
        return endpoint

    @staticmethod
    async def resume_endpoint(db: AsyncSession, endpoint_id: str) -> WebhookEndpoint | None:
        """Resume a paused webhook endpoint — re-enables delivery.

        Sets active=True. Only valid for endpoints that are not dead.
        """
        endpoint = await WebhookService.get(db, endpoint_id)
        if not endpoint:
            return None
        if endpoint.dead:
            raise ValueError("Cannot resume a dead endpoint; revive it via the DLQ retry flow first")
        endpoint.active = True
        await db.flush()
        logger.info("webhook_resumed endpoint=%s", endpoint_id)
        return endpoint

    # -- DLQ Listing ----------------------------------------------------------

    @staticmethod
    async def get_dead_letters(db: AsyncSession, endpoint_id: str, offset: int = 0, limit: int = 50) -> tuple[list[WebhookDeadLetter], int]:
        total_q = await db.execute(select(func.count(WebhookDeadLetter.id)).where(WebhookDeadLetter.endpoint_id == endpoint_id))
        total = total_q.scalar() or 0
        result = await db.execute(
            select(WebhookDeadLetter)
            .where(WebhookDeadLetter.endpoint_id == endpoint_id)
            .order_by(WebhookDeadLetter.created_at.desc())
            .offset(offset).limit(limit)
        )
        return list(result.scalars().all()), total
