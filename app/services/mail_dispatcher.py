"""Owned queue consumer and privacy-safe provider delivery for welcome mail."""
# covers: BAS-035
from __future__ import annotations

import asyncio
import html
import logging
import math
import smtplib
import ssl
from email.message import EmailMessage

from config import get_settings
from services.mail_delivery import DeliveryOutcome, PreparedDelivery, process_one
from services.security_alerts import process_denial_event

logger = logging.getLogger(__name__)


async def prepare_delivery(job, user) -> PreparedDelivery:
    """Render the complete provider payload in memory without persisting PII."""
    # covers: BAS-035
    from services.email_service import render_template
    settings = get_settings()
    sender = getattr(settings, "email_from", None) or getattr(settings, job.provider + "_from", None)
    if not sender:
        raise ValueError("sender_not_configured")
    if job.kind == "welcome":
        if user is None:
            raise ValueError("unsupported_mail_kind")
        payload = {"provider": job.provider, "to": user.email, "subject": "Welcome to Bastionary",
                       "html": render_template("welcome"), "text": None, "from_addr": sender, "reply_to": None}
    elif job.kind in {"security_privileged_signin", "security_repeated_denial"}:
        recipient = settings.superadmin_email
        if not _is_configured_recipient(recipient):
            raise ValueError("security_recipient_not_configured")
        safe_id = html.escape(str(job.user_id or job.id), quote=True)
        safe_time = html.escape(str(job.created_at_utc), quote=True)
        if job.kind == "security_privileged_signin":
            title, description = "Privileged access created", "A session or access grant was created for an active platform superadmin."
        else:
            title, description = "Repeated access refusals", "Repeated refusal signals were recorded from one source."
        body = f"<p>{description}</p><p>Correlation: {safe_id}</p><p>Observed (UTC): {safe_time}</p>"
        payload = {"provider": job.provider, "to": recipient.strip(), "subject": f"Bastionary security alert: {title}",
                       "html": body, "text": f"{description}\nCorrelation: {job.user_id or job.id}\nObserved (UTC): {job.created_at_utc}",
                       "from_addr": sender, "reply_to": None}
    else:
        raise ValueError("unsupported_mail_kind")
    if job.provider == "smtp":
        # Routing is part of the fingerprint; credentials remain outside it.
        payload["smtp_host"] = settings.smtp_host
        payload["smtp_port"] = settings.smtp_port
    if job.provider == "cloudflare":
        # Account identity affects routing; the token stays outside the fingerprint.
        payload["cloudflare_account_id"] = settings.cloudflare_account_id
    return PreparedDelivery(payload, job.provider == "resend",
                            86400.0 if job.provider == "resend" else None,
                            15.0 if job.provider == "resend" else 30.0)


async def send_delivery(prepared: PreparedDelivery, key: str) -> DeliveryOutcome:
    """Send through one selected provider, never fall back after ambiguous I/O."""
    # covers: BAS-035
    payload = prepared.payload
    provider = payload["provider"]
    if provider == "resend":
        return await _send_resend(prepared, key)
    if provider == "smtp":
        return await _send_smtp(prepared)
    if provider == "cloudflare":
        return await _send_cloudflare(prepared)
    from services.email.router import get_provider
    adapter = get_provider(provider)
    result = await _await_owned(adapter.send(**{name: payload[name] for name in
        ("to", "subject", "html", "text", "from_addr", "reply_to")}))
    if result.success:
        return DeliveryOutcome(True, "provider_accepted", message_id=result.message_id)
    # Existing generic adapters do not distinguish rejection from ambiguous I/O.
    return DeliveryOutcome(False, "provider_unconfirmed", uncertain=True)


async def _send_cloudflare(prepared: PreparedDelivery) -> DeliveryOutcome:
    """Keep unknown delivery outcomes for review; retry only proven no-send errors."""
    from services.email.cloudflare_adapter import CloudflareAdapter
    settings = get_settings()
    payload = prepared.payload
    if settings.cloudflare_account_id != payload.get("cloudflare_account_id"):
        return DeliveryOutcome(False, "provider_routing_changed")
    result = await _await_owned(CloudflareAdapter().send(**{name: payload[name] for name in
        ("to", "subject", "html", "text", "from_addr", "reply_to")}))
    if result.success:
        return DeliveryOutcome(True, "provider_accepted", message_id=result.message_id)
    return DeliveryOutcome(False, result.raw["reason_code"],
        uncertain=result.raw["uncertain"], retryable=result.raw["retryable"],
        retry_after_seconds=result.raw.get("retry_after_seconds"))


async def _send_resend(prepared: PreparedDelivery, key: str) -> DeliveryOutcome:
    """Use Resend's documented same-payload 24-hour idempotency contract."""
    # covers: BAS-035
    import httpx
    settings = get_settings()
    if not settings.resend_api_key:
        return DeliveryOutcome(False, "provider_not_configured")
    source = prepared.payload
    data = {"from": source["from_addr"], "to": [source["to"]],
            "subject": source["subject"], "html": source["html"]}
    if source["text"]:
        data["text"] = source["text"]
    if source["reply_to"]:
        data["reply_to"] = source["reply_to"]
    try:
        async with asyncio.timeout(prepared.request_timeout_seconds), httpx.AsyncClient(timeout=prepared.request_timeout_seconds) as client:
            response = await client.post("https://api.resend.com/emails", json=data, headers={
                "Authorization": "Bearer " + settings.resend_api_key,
                "Content-Type": "application/json", "Idempotency-Key": key})
    except (httpx.RequestError, TimeoutError):
        return DeliveryOutcome(False, "provider_transport_unconfirmed", uncertain=True)
    try:
        result = response.json()
    except (ValueError, TypeError):
        return DeliveryOutcome(False, "provider_invalid_response", uncertain=True)
    if 200 <= response.status_code < 300:
        message_id = result.get("id") if isinstance(result, dict) else None
        if not isinstance(message_id, str) or not message_id or any(c not in "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789-_" for c in message_id):
            return DeliveryOutcome(False, "provider_missing_receipt", uncertain=True)
        return DeliveryOutcome(True, "provider_accepted", message_id=message_id)
    name = result.get("name") if isinstance(result, dict) else None
    retryable = response.status_code == 429 or response.status_code >= 500 or (
        response.status_code == 409 and name == "concurrent_idempotent_requests")
    retry_after = None
    if retryable and response.headers.get("Retry-After"):
        try:
            retry_after = float(response.headers["Retry-After"])
            if not math.isfinite(retry_after) or retry_after <= 0:
                retry_after = None
        except ValueError:
            pass
    return DeliveryOutcome(False, "provider_retryable" if retryable else "provider_rejected",
                           retryable=retryable, retry_after_seconds=retry_after)


async def _send_smtp(prepared: PreparedDelivery) -> DeliveryOutcome:
    """Preserve configured SMTP delivery without ambiguous provider fallback."""
    # covers: BAS-035
    from services.email_service import _send_via_smtp
    settings = get_settings()
    payload = prepared.payload
    if (settings.smtp_host, settings.smtp_port) != (payload["smtp_host"], payload["smtp_port"]):
        return DeliveryOutcome(False, "provider_routing_changed")
    message = EmailMessage()
    message["From"], message["To"], message["Subject"] = payload["from_addr"], payload["to"], payload["subject"]
    message.set_content("This message requires an HTML-capable email client.")
    message.add_alternative(payload["html"], subtype="html")
    try:
        await _await_owned(asyncio.to_thread(_send_smtp_with_compatibility, _send_via_smtp, settings, message))
    except Exception:
        return DeliveryOutcome(False, "smtp_unconfirmed", uncertain=True)
    return DeliveryOutcome(True, "smtp_accepted")


_PLACEHOLDER_DOMAINS = frozenset({"example.com", "example.net", "example.org", "bastionary.dev"})


def _is_configured_recipient(recipient: object) -> bool:
    """False for empty values and the shipped placeholder domains (RFC 2606 examples)."""
    if not isinstance(recipient, str) or "@" not in recipient.strip():
        return False
    domain = recipient.strip().casefold().rsplit("@", 1)[1]
    return domain not in _PLACEHOLDER_DOMAINS


def _send_smtp_with_compatibility(send_via_smtp, settings, message) -> None:
    """Keep legacy pre-DATA SMTP negotiation fallbacks inside the owned thread."""
    # covers: BAS-035
    local = settings.smtp_host in {"localhost", "127.0.0.1"}
    context = ssl.create_default_context()
    try:
        send_via_smtp(settings, message, context)
    except smtplib.SMTPAuthenticationError:
        if not local:
            raise
        send_via_smtp(settings, message, context, use_auth=False)
    except ssl.SSLCertVerificationError:
        if not local:
            raise
        insecure_context = ssl.create_default_context()
        insecure_context.check_hostname = False
        insecure_context.verify_mode = ssl.CERT_NONE
        try:
            send_via_smtp(settings, message, insecure_context)
        except smtplib.SMTPAuthenticationError:
            send_via_smtp(settings, message, insecure_context, use_auth=False)
    except smtplib.SMTPNotSupportedError:
        # No STARTTLS offered. Off this machine that may be a stripped EHLO:
        # never fall back to sending the password and the mail in clear.
        if not local:
            raise
        try:
            send_via_smtp(settings, message, None)
        except smtplib.SMTPAuthenticationError:
            if not local:
                raise
            send_via_smtp(settings, message, None, use_auth=False)


async def _await_owned(operation):
    """Finish owned provider work before cancellation releases the user lock."""
    # covers: BAS-035
    task = asyncio.create_task(operation)
    try:
        return await asyncio.shield(task)
    except asyncio.CancelledError:
        # A generic provider can own a thread which cannot be cancelled safely.
        while not task.done():
            try:
                await asyncio.shield(task)
            except asyncio.CancelledError:
                continue
            except Exception:
                break
        if not task.cancelled():
            task.exception()  # retrieve a completed provider failure
        raise


async def consume_mail(session_factory) -> None:
    """Continuously drain durable work; cancellation is owned by app lifespan."""
    # covers: BAS-035
    while True:
        scanner_progress = False
        try:
            scanner_progress = await process_denial_event(session_factory)
        except asyncio.CancelledError:
            raise
        except Exception:
            logger.error("security_alert_scanner_transaction_failed")
        try:
            delivery_progress = await process_one(session_factory, prepare_delivery, send_delivery)
        except asyncio.CancelledError:
            raise
        except Exception:
            logger.error("mail_consumer_transaction_failed")
            delivery_progress = False
        if scanner_progress or delivery_progress:
            continue
        # Operational scheduling cadence, not a work/retry/retention limit.
        await asyncio.sleep(1.0)
