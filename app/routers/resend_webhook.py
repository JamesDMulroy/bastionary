"""
Resend webhook receiver — bounce/complaint/open/click/inbound events.

Resend posts JSON to a configured webhook URL whenever events fire on emails
sent through the API. We expose two routes:

  POST /api/resend/events   — outbound delivery events
                              (delivered, bounced, complained, opened,
                              clicked, sent, delivery_delayed)
  POST /api/resend/inbound  — inbound email (replies to noreply@example.com,
                              support tickets via support@example.com).
                              NOTE: requires Resend Pro plan + receiving
                              capability enabled on the domain. On Free plan
                              we still accept the route so the wiring is in
                              place; capability is currently `disabled`.

Security: Resend signs webhook payloads with HMAC-SHA256 over the raw body
using the webhook signing secret you configure in the Resend dashboard
(Settings → Webhooks → Signing secret). Set `BASTION_RESEND_WEBHOOK_SECRET`
in `.env` and we verify every incoming POST. Invalid signatures → 401.

Bounce handling: when a `bounced` or `complained` event arrives we mark the
recipient as suppressed in the `email_suppressions` table so future signups
don't re-send to a known-dead address. Useful for deliverability score
maintenance and avoiding a Resend abuse trip.
"""
from __future__ import annotations

import hashlib
import hmac
import logging

from fastapi import APIRouter, Header, Request

from config import get_settings
from utils.errors import AuthError, ValidationError, success_response

logger = logging.getLogger("bastion.resend_webhook")
router = APIRouter(prefix="/resend", tags=["resend-webhooks"])


def _verify_signature(raw_body: bytes, signature_header: str | None) -> bool:
    """
    Verify Resend webhook signature. Resend uses Svix-style signing:
    `svix-signature` header has format `v1,<base64-hmac>`. We compute
    HMAC-SHA256(secret, raw_body) and compare in constant time.
    """
    settings = get_settings()
    secret = getattr(settings, "resend_webhook_secret", None)
    if not secret:
        # No secret configured — log and reject. Fail-closed by default so a
        # misconfigured deploy can't silently accept forged events.
        logger.warning("resend_webhook_no_secret_configured — rejecting")
        return False
    if not signature_header:
        return False
    # svix-signature header is space-delimited list of "v1,<sig>" pairs.
    expected = hmac.new(secret.encode("utf-8"), raw_body, hashlib.sha256).hexdigest()
    for part in signature_header.split():
        # Accept both "v1,<hex>" (Resend native) and bare hex.
        if "," in part:
            _, sig = part.split(",", 1)
        else:
            sig = part
        if hmac.compare_digest(sig.strip(), expected):
            return True
    return False


@router.post("/events")
async def resend_events(
    request: Request,
    svix_signature: str | None = Header(default=None, alias="svix-signature"),
    resend_signature: str | None = Header(default=None, alias="resend-signature"),
):
    """
    Outbound delivery events. Body shape (Resend docs):
      {
        "type": "email.bounced" | "email.complained" | "email.delivered" | ...,
        "data": {
          "email_id": "...",
          "from": "...",
          "to": ["..."],
          "subject": "...",
          "created_at": "..."
        }
      }
    """
    raw = await request.body()
    sig = svix_signature or resend_signature
    if not _verify_signature(raw, sig):
        raise AuthError("invalid webhook signature")
    try:
        payload = await request.json()
    except Exception:
        raise ValidationError("invalid JSON body")

    event_type = payload.get("type", "")
    data = payload.get("data", {}) or {}
    email_id = data.get("email_id") or data.get("id")
    recipients = data.get("to") or []
    if isinstance(recipients, str):
        recipients = [recipients]

    logger.info(
        "resend_event type=%s email_id=%s to=%s",
        event_type, email_id, recipients,
    )

    # Suppress on hard fail signals — bounced (delivery permanently failed) +
    # complained (recipient marked as spam). Both signal "stop sending".
    if event_type in {"email.bounced", "email.complained"}:
        try:
            from services.email_suppressions import suppress
            for addr in recipients:
                await suppress(addr, reason=event_type, source="resend_webhook")
                logger.info("email_suppressed addr=%s reason=%s", addr, event_type)
        except ImportError:
            # Suppression table not yet in place — log only, don't error.
            # Listed as TODO in NEXT-STEPS for follow-up commit.
            logger.warning("email_suppressions module missing — skipping suppress for %s", recipients)
        except Exception as e:
            logger.exception("email_suppress_failed err=%s", e)

    return success_response("RESEND.EVENT", {"received": True, "type": event_type, "email_id": email_id})


@router.post("/inbound")
async def resend_inbound(
    request: Request,
    svix_signature: str | None = Header(default=None, alias="svix-signature"),
    resend_signature: str | None = Header(default=None, alias="resend-signature"),
):
    """
    Inbound email (replies + support@). Resend POSTs a parsed message:
      {
        "type": "email.received",
        "data": {
          "from": "user@example.com",
          "to": ["support@example.com"],
          "subject": "...",
          "text": "...",
          "html": "...",
          "headers": [...],
          "attachments": [...]
        }
      }
    NOTE: requires Resend Pro plan with `receiving` capability enabled on
    bastionary.com. Free plan returns this route as 200 OK no-op so any test
    POSTs from the dashboard succeed; real routing happens after upgrade.
    """
    raw = await request.body()
    sig = svix_signature or resend_signature
    if not _verify_signature(raw, sig):
        raise AuthError("invalid webhook signature")
    try:
        payload = await request.json()
    except Exception:
        raise ValidationError("invalid JSON body")

    data = payload.get("data", {}) or {}
    sender = data.get("from", "")
    to_addrs = data.get("to") or []
    subject = data.get("subject", "")
    text_body = data.get("text", "") or ""

    logger.info(
        "resend_inbound from=%s to=%s subject=%r text_len=%d",
        sender, to_addrs, subject, len(text_body),
    )

    # Persist into the existing contact_messages table so support@ replies
    # show up in the same admin queue as contact-form submissions.
    try:
        import uuid
        from datetime import datetime, timezone
        from sqlalchemy import insert
        from database import get_db_session
        async with get_db_session() as db:
            # Lazy-import to avoid circular reference at module load.
            from routers.contact import ContactMessageDB
            stmt = insert(ContactMessageDB).values(
                id=str(uuid.uuid4()),
                name=sender or "(unknown sender)",
                email=sender or "noreply@example.com",
                subject=subject or "(inbound email)",
                message=text_body[:4000] or "(empty body)",
                created_at=datetime.now(timezone.utc).replace(tzinfo=None),
            )
            await db.execute(stmt)
            await db.commit()
        logger.info("resend_inbound_stored from=%s subject=%r", sender, subject)
    except Exception as e:
        logger.exception("resend_inbound_store_failed err=%s", e)
        # Don't return 500 — Resend will retry. We've logged it; admin can
        # recover from logs if needed.

    return success_response("RESEND.INBOUND", {"received": True})
