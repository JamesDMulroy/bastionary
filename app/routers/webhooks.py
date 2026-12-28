"""REST webhook management routes — full CRUD, delivery history, test, retry, health check."""

from database import get_db
from fastapi import APIRouter, Depends, Path, Query
from middleware.auth import require_superadmin, require_user
from models.user import User
from models.webhook import WebhookDeadLetter
from pydantic import BaseModel, Field
from services.webhook_service import EVENT_TYPES, WebhookService
from sqlalchemy.ext.asyncio import AsyncSession
from utils.errors import error_response, internal_message, public_message, success_response

router = APIRouter(prefix="/webhooks", tags=["webhooks"])


# -- Schemas ------------------------------------------------------------------

class WebhookCreateRequest(BaseModel):
    url: str = Field(..., min_length=1, max_length=2048)
    secret: str = Field(..., min_length=8, max_length=255)
    events: list[str] = Field(..., min_length=1)
    app_id: str | None = None
    description: str | None = None
    batch_mode: bool = False
    batch_window_seconds: int = Field(5, ge=1, le=60)


class WebhookUpdateRequest(BaseModel):
    url: str | None = None
    secret: str | None = None
    events: list[str] | None = None
    active: bool | None = None
    app_id: str | None = None
    description: str | None = None
    batch_mode: bool | None = None
    batch_window_seconds: int | None = Field(None, ge=1, le=60)


# -- Helpers ------------------------------------------------------------------

def _serialize_endpoint(ep) -> dict:
    return {
        "id": ep.id,
        "app_id": ep.app_id,
        "url": ep.url,
        "events": ep.events,
        "active": ep.active,
        "dead": ep.dead,
        "batch_mode": getattr(ep, "batch_mode", False),
        "batch_window_seconds": getattr(ep, "batch_window_seconds", 5),
        "description": ep.description,
        "created_at": ep.created_at.isoformat() if ep.created_at else None,
        "updated_at": ep.updated_at.isoformat() if ep.updated_at else None,
    }


def _serialize_delivery(d) -> dict:
    return {
        "id": d.id,
        "endpoint_id": d.endpoint_id,
        "event_type": d.event_type,
        "status_code": d.status_code,
        "response_time_ms": d.response_time_ms,
        "attempts": d.attempts,
        "success": d.success,
        "error_message": d.error_message,
        "created_at": d.created_at.isoformat() if d.created_at else None,
    }


def _serialize_dead_letter(d: WebhookDeadLetter) -> dict:
    return {
        "id": d.id,
        "endpoint_id": d.endpoint_id,
        "event_type": d.event_type,
        "payload": d.payload,
        "attempts": d.attempts,
        "last_error": d.last_error,
        "created_at": d.created_at.isoformat() if d.created_at else None,
    }


# -- Endpoints ----------------------------------------------------------------

@router.post("")
async def create_webhook(
    body: WebhookCreateRequest,
    user: User = Depends(require_superadmin),
    db: AsyncSession = Depends(get_db),
):
    """Register a new webhook endpoint."""
    try:
        endpoint = await WebhookService.register(
            db,
            url=body.url,
            secret=body.secret,
            events=body.events,
            app_id=body.app_id,
            description=body.description,
            batch_mode=body.batch_mode,
            batch_window_seconds=body.batch_window_seconds,
        )
        return success_response("WEBHOOKS.CREATE", _serialize_endpoint(endpoint))
    except ValueError as e:
        return error_response("WEBHOOKS.CREATE", "VALIDATION_ERROR", public_message(e))


@router.get("")
async def list_webhooks(
    offset: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=200),
    user: User = Depends(require_superadmin),
    db: AsyncSession = Depends(get_db),
):
    """List all webhook endpoints (paginated)."""
    endpoints, total = await WebhookService.list_endpoints(db, offset=offset, limit=limit)
    return success_response("WEBHOOKS.LIST", {
        "endpoints": [_serialize_endpoint(ep) for ep in endpoints],
        "total": total,
        "offset": offset,
        "limit": limit,
    })


@router.get("/events")
async def list_event_types(user: User = Depends(require_user)):
    """List all valid event types."""
    return success_response("WEBHOOKS.EVENTS", {"events": sorted(EVENT_TYPES)})


@router.get("/{endpoint_id}")
async def get_webhook(
    endpoint_id: str = Path(...),
    user: User = Depends(require_superadmin),
    db: AsyncSession = Depends(get_db),
):
    """Get webhook details with recent deliveries."""
    endpoint = await WebhookService.get(db, endpoint_id)
    if not endpoint:
        return error_response("WEBHOOKS.GET", "NOT_FOUND", "Webhook endpoint not found")
    deliveries, _ = await WebhookService.get_deliveries(db, endpoint_id, limit=10)
    data = _serialize_endpoint(endpoint)
    data["recent_deliveries"] = [_serialize_delivery(d) for d in deliveries]
    return success_response("WEBHOOKS.GET", data)


@router.put("/{endpoint_id}")
async def update_webhook(
    body: WebhookUpdateRequest,
    endpoint_id: str = Path(...),
    user: User = Depends(require_superadmin),
    db: AsyncSession = Depends(get_db),
):
    """Update a webhook endpoint."""
    try:
        endpoint = await WebhookService.update(db, endpoint_id, **body.model_dump(exclude_none=True))
        if not endpoint:
            return error_response("WEBHOOKS.UPDATE", "NOT_FOUND", "Webhook endpoint not found")
        return success_response("WEBHOOKS.UPDATE", _serialize_endpoint(endpoint))
    except ValueError as e:
        return error_response("WEBHOOKS.UPDATE", "VALIDATION_ERROR", public_message(e))


@router.delete("/{endpoint_id}")
async def delete_webhook(
    endpoint_id: str = Path(...),
    user: User = Depends(require_superadmin),
    db: AsyncSession = Depends(get_db),
):
    """Delete a webhook endpoint and all its deliveries."""
    deleted = await WebhookService.delete(db, endpoint_id)
    if not deleted:
        return error_response("WEBHOOKS.DELETE", "NOT_FOUND", "Webhook endpoint not found")
    return success_response("WEBHOOKS.DELETE", {"deleted": True, "endpoint_id": endpoint_id})


@router.post("/{endpoint_id}/test")
async def test_webhook(
    endpoint_id: str = Path(...),
    user: User = Depends(require_superadmin),
    db: AsyncSession = Depends(get_db),
):
    """Send a test event to a specific endpoint."""
    delivery = await WebhookService.send_test(db, endpoint_id)
    if not delivery:
        return error_response("WEBHOOKS.TEST", "NOT_FOUND", "Webhook endpoint not found")
    return success_response("WEBHOOKS.TEST", _serialize_delivery(delivery))


@router.get("/{endpoint_id}/deliveries")
async def get_deliveries(
    endpoint_id: str = Path(...),
    offset: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=200),
    user: User = Depends(require_superadmin),
    db: AsyncSession = Depends(get_db),
):
    """Get delivery history for an endpoint (paginated)."""
    endpoint = await WebhookService.get(db, endpoint_id)
    if not endpoint:
        return error_response("WEBHOOKS.DELIVERIES", "NOT_FOUND", "Webhook endpoint not found")
    deliveries, total = await WebhookService.get_deliveries(db, endpoint_id, offset=offset, limit=limit)
    return success_response("WEBHOOKS.DELIVERIES", {
        "deliveries": [_serialize_delivery(d) for d in deliveries],
        "total": total,
        "offset": offset,
        "limit": limit,
    })


@router.get("/{endpoint_id}/dlq")
async def get_dead_letters(
    endpoint_id: str = Path(...),
    offset: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=200),
    user: User = Depends(require_superadmin),
    db: AsyncSession = Depends(get_db),
):
    """Get dead-lettered webhook deliveries for an endpoint (paginated)."""
    endpoint = await WebhookService.get(db, endpoint_id)
    if not endpoint:
        return error_response("WEBHOOKS.DLQ", "NOT_FOUND", "Webhook endpoint not found")
    letters, total = await WebhookService.get_dead_letters(db, endpoint_id, offset=offset, limit=limit)
    return success_response("WEBHOOKS.DLQ", {
        "dead_letters": [_serialize_dead_letter(d) for d in letters],
        "total": total,
        "offset": offset,
        "limit": limit,
    })


@router.post("/{endpoint_id}/retry")
async def retry_failed(
    endpoint_id: str = Path(...),
    user: User = Depends(require_superadmin),
    db: AsyncSession = Depends(get_db),
):
    """Retry all failed deliveries for an endpoint (also reactivates dead endpoints)."""
    endpoint = await WebhookService.get(db, endpoint_id)
    if not endpoint:
        return error_response("WEBHOOKS.RETRY", "NOT_FOUND", "Webhook endpoint not found")
    deliveries = await WebhookService.retry_failed(db, endpoint_id)
    succeeded = sum(1 for d in deliveries if d.success)
    return success_response("WEBHOOKS.RETRY", {
        "retried": len(deliveries),
        "succeeded": succeeded,
        "failed": len(deliveries) - succeeded,
        "deliveries": [_serialize_delivery(d) for d in deliveries],
    })


@router.post("/{endpoint_id}/health")
async def health_check(
    endpoint_id: str = Path(...),
    user: User = Depends(require_superadmin),
    db: AsyncSession = Depends(get_db),
):
    """Ping endpoint to verify it's alive."""
    result = await WebhookService.health_check(db, endpoint_id)
    return success_response("WEBHOOKS.HEALTH", result)


@router.post("/{endpoint_id}/pause")
async def pause_webhook(
    endpoint_id: str = Path(...),
    user: User = Depends(require_user),
    db: AsyncSession = Depends(get_db),
):
    """Pause delivery for a webhook endpoint without deleting it.

    Sets active=False. The endpoint record is preserved; delivery resumes
    when resumed. Dead endpoints cannot be paused.
    """
    try:
        ep = await WebhookService.pause_endpoint(db, endpoint_id)
        if not ep:
            return error_response("WEBHOOKS.PAUSE", "NOT_FOUND", f"Endpoint {endpoint_id} not found")
        return success_response("WEBHOOKS.PAUSE", {**_serialize_endpoint(ep), "paused": True})
    except ValueError as e:
        return error_response("WEBHOOKS.PAUSE", "VALIDATION_ERROR", public_message(e))
    except Exception as e:
        return error_response("WEBHOOKS.PAUSE", "INTERNAL_ERROR", internal_message("WEBHOOKS.PAUSE", e))


@router.post("/{endpoint_id}/resume")
async def resume_webhook(
    endpoint_id: str = Path(...),
    user: User = Depends(require_user),
    db: AsyncSession = Depends(get_db),
):
    """Resume delivery for a paused webhook endpoint.

    Sets active=True. Dead endpoints cannot be resumed via this endpoint.
    """
    try:
        ep = await WebhookService.resume_endpoint(db, endpoint_id)
        if not ep:
            return error_response("WEBHOOKS.RESUME", "NOT_FOUND", f"Endpoint {endpoint_id} not found")
        return success_response("WEBHOOKS.RESUME", {**_serialize_endpoint(ep), "paused": False})
    except ValueError as e:
        return error_response("WEBHOOKS.RESUME", "VALIDATION_ERROR", public_message(e))
    except Exception as e:
        return error_response("WEBHOOKS.RESUME", "INTERNAL_ERROR", internal_message("WEBHOOKS.RESUME", e))


@router.post("/queue/process")
async def process_webhook_queue(
    limit: int = Query(100, ge=1, le=1000),
    user: User = Depends(require_superadmin),
    db: AsyncSession = Depends(get_db),
):
    result = await WebhookService.process_queue(db, limit=limit)
    return success_response("WEBHOOKS.QUEUE.PROCESS", result)


@router.get("/queue/stats")
async def webhook_queue_stats(
    user: User = Depends(require_superadmin),
    db: AsyncSession = Depends(get_db),
):
    result = await WebhookService.queue_stats(db)
    return success_response("WEBHOOKS.QUEUE.STATS", result)


# ── Signature verification ─────────────────────────────────────────────────────

class VerifySignatureRequest(BaseModel):
    payload: str
    signature: str
    secret: str


@router.post("/verify-signature")
async def verify_signature(body: VerifySignatureRequest):
    """Verify a webhook HMAC-SHA256 signature.

    Accepts {payload, signature, secret} and returns {valid: bool}.
    The expected signature format is 'sha256=<hex_digest>' (same as GitHub style).
    """
    import hashlib
    import hmac as _hmac

    try:
        expected = _hmac.new(
            body.secret.encode(),
            body.payload.encode(),
            hashlib.sha256,
        ).hexdigest()
        # Accept both raw hex and 'sha256=hex' formats
        provided = body.signature.removeprefix("sha256=")
        valid = _hmac.compare_digest(expected, provided)
        return success_response("WEBHOOK.SIGNATURE.VERIFY", {"valid": valid})
    except Exception as e:
        return error_response("WEBHOOK.SIGNATURE.VERIFY", "INTERNAL_ERROR", internal_message("WEBHOOK.SIGNATURE.VERIFY", e))
