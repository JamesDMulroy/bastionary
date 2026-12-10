"""Webhook testing/ping routes."""

import uuid
from datetime import datetime, timezone
from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from database import get_db
from middleware.auth import require_user
from models.user import User
from utils.errors import BastionError, error_response, success_response
from utils.ssrf import pinned_async_client

import httpx

router = APIRouter(prefix="/webhooks", tags=["webhooks"])


class WebhookPingRequest(BaseModel):
    url: str
    secret: str | None = None


@router.post("/ping")
async def ping_webhook(
    body: WebhookPingRequest,
    user: User = Depends(require_user),
    db: AsyncSession = Depends(get_db),
):
    """Send a test ping to a webhook URL to verify it's reachable."""
    try:
        test_payload = {
            "event": "webhook.test",
            "id": str(uuid.uuid4()),
            "timestamp": datetime.now(timezone.utc).replace(tzinfo=None).isoformat(),
            "data": {"message": "This is a test webhook from Bastionary"},
        }

        headers = {"Content-Type": "application/json", "User-Agent": "Bastionary-Webhook/1.0"}
        if body.secret:
            import hmac
            import hashlib
            import json
            payload_bytes = json.dumps(test_payload, separators=(",", ":")).encode()
            sig = hmac.new(body.secret.encode(), payload_bytes, hashlib.sha256).hexdigest()
            headers["X-Bastion-Signature"] = f"sha256={sig}"

        # The URL comes from the caller: refuse internal, loopback, link-local
        # and metadata targets, pin the connection to the validated address and
        # never follow a redirect.
        try:
            client_cm = pinned_async_client(body.url, timeout=10.0, follow_redirects=False)
        except ValueError:
            return error_response("WEBHOOK.PING", "VALIDATION_ERROR", "Webhook URL is not allowed")
        try:
            async with client_cm as client:
                resp = await client.post(body.url, json=test_payload, headers=headers)
        except ValueError:
            return error_response("WEBHOOK.PING", "VALIDATION_ERROR", "Webhook URL is not allowed")

        return success_response("WEBHOOK.PING", {
            "url": body.url,
            "status_code": resp.status_code,
            "success": 200 <= resp.status_code < 300,
            "response_time_ms": int(resp.elapsed.total_seconds() * 1000),
        })
    except httpx.TimeoutException:
        return success_response("WEBHOOK.PING", {
            "url": body.url,
            "success": False,
            "error": "timeout",
        })
    except httpx.ConnectError:
        return success_response("WEBHOOK.PING", {
            "url": body.url,
            "success": False,
            "error": "connection_failed",
        })
    except BastionError as e:
        return error_response("WEBHOOK.PING", e.code, e.message)
