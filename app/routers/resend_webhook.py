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

Security: Resend signs each delivery the Svix way: HMAC-SHA256, keyed with
the base64 part of the endpoint's "whsec_..." signing secret, over
"<svix-id>.<svix-timestamp>.<raw body>", sent base64-encoded in the
svix-signature header as space-separated "v1,<sig>" entries. Set
BASTION_RESEND_WEBHOOK_SECRET; with no secret every POST is refused. A
timestamp more than five minutes from now is refused, so a captured delivery
cannot be replayed later. Inside that window, an inbound message is stored
under an id derived from its svix-id, so a replayed or retried delivery is
stored once.

Bounces and complaints are logged with the recipient. Bastionary keeps no
suppression list yet: if ``services.email_suppressions`` is installed, its
``suppress`` is called for each recipient.
"""
from __future__ import annotations

import base64
import hashlib
import hmac
import logging
import time
import uuid
from datetime import UTC, datetime

import database
from fastapi import APIRouter, Request
from models.contact import ContactMessageDB
from sqlalchemy import select
from utils.errors import AuthError, ValidationError, success_response

from config import get_settings

logger = logging.getLogger("bastion.resend_webhook")
router = APIRouter(prefix="/resend", tags=["resend-webhooks"])


SIGNATURE_TOLERANCE_SECONDS = 300


def _verify_signature(
    raw_body: bytes,
    msg_id: str | None,
    timestamp: str | None,
    signature_header: str | None,
    now: float | None = None,
) -> bool:
    """Return True only for a fresh delivery signed with the configured secret."""
    secret = get_settings().resend_webhook_secret
    if not secret:
        logger.warning("resend_webhook_no_secret_configured — rejecting")
        return False
    if not (msg_id and timestamp and signature_header):
        return False
    try:
        sent_at = int(timestamp)
        key = base64.b64decode(secret.removeprefix("whsec_"), validate=True)
    except ValueError:
        return False
    if abs((time.time() if now is None else now) - sent_at) > SIGNATURE_TOLERANCE_SECONDS:
        return False
    signed = msg_id.encode() + b"." + timestamp.encode() + b"." + raw_body
    expected = base64.b64encode(hmac.new(key, signed, hashlib.sha256).digest()).decode()
    for part in signature_header.split():
        version, _, sig = part.partition(",")
        if version == "v1" and hmac.compare_digest(sig, expected):
            return True
    return False


def inbound_row_id(svix_id: str) -> str:
    """The stored row id for one delivery: the same svix-id gives the same row."""
    return str(uuid.uuid5(uuid.NAMESPACE_URL, "resend-inbound:" + svix_id))


async def _signed_json(request: Request) -> dict:
    raw = await request.body()
    h = request.headers
    if not _verify_signature(raw, h.get("svix-id"), h.get("svix-timestamp"), h.get("svix-signature")):
        raise AuthError("invalid webhook signature")
    try:
        payload = await request.json()
    except Exception:
        raise ValidationError("invalid JSON body")
    if not isinstance(payload, dict):
        raise ValidationError("invalid JSON body")
    return payload


@router.post("/events")
async def resend_events(request: Request):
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
    payload = await _signed_json(request)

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
            logger.warning("email_bounce_not_suppressed (no suppression list) addrs=%s reason=%s",
                           recipients, event_type)
        except Exception:
            logger.exception("email_suppress_failed")

    return success_response("RESEND.EVENT", {"received": True, "type": event_type, "email_id": email_id})


@router.post("/inbound")
async def resend_inbound(request: Request):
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
    your sending domain. This route returns 200 OK as a no-op so any test
    POSTs from the dashboard succeed; real routing happens after upgrade.
    """
    payload = await _signed_json(request)
    row_id = inbound_row_id(request.headers["svix-id"])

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
        async with database.async_session() as db:
            seen = await db.execute(select(ContactMessageDB.id).where(ContactMessageDB.id == row_id))
            if seen.first() is not None:
                logger.info("resend_inbound_duplicate id=%s", row_id)
                return success_response("RESEND.INBOUND", {"received": True, "duplicate": True})
            db.add(ContactMessageDB(
                id=row_id,
                name=(sender or "(unknown sender)")[:128],
                email=(sender or "noreply@example.com")[:255],
                subject=(subject or "(inbound email)")[:255],
                message=text_body[:4000] or "(empty body)",
                created_at=datetime.now(UTC).replace(tzinfo=None),
            ))
            await db.commit()
        logger.info("resend_inbound_stored from=%s subject=%r", sender, subject)
    except Exception:
        logger.exception("resend_inbound_store_failed")
        # Don't return 500 — Resend will retry. We've logged it; admin can
        # recover from logs if needed.

    return success_response("RESEND.INBOUND", {"received": True})
