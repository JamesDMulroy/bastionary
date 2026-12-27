"""Cloudflare Email Sending REST adapter (outbound, separate from Email Routing).

No automatic resend or provider fallback follows ambiguous I/O. Only documented
no-send rejections are retryable. Provider responses never expose message bodies,
recipient lists, credentials, or arbitrary upstream text through EmailResult.raw.
Reference: https://developers.cloudflare.com/email-service/api/send-emails/rest-api/
"""
from __future__ import annotations

import math
import re
from datetime import datetime, timezone
from email.utils import getaddresses, parsedate_to_datetime

from services.email.base import EmailProvider, EmailResult
from services.email.router import register

_ACCOUNT = re.compile(r"[0-9a-fA-F]{32}\Z")
_ADDRESS = re.compile(r"[^<>\s@,;]+@[^<>\s@,;]+\.[^<>\s@,;]+\Z", re.ASCII)
_NO_SEND = {
    400: {"invalid_request_schema", "email.too_big", "email.no_content_length",
          "email.invalid", "email.recipient_suppressed"},
    401: {"authentication.unauthorized", "authentication.bad_token_type"},
    403: {"authentication.forbidden", "authentication.not_entitled",
          "email.sending_disabled", "email.sender_not_configured",
          "email.account_suspended", "email.recipient_plan_restricted"},
    404: {"not_found"},
    409: {"email.sending_not_ready"},
    429: {"throttled"},
    503: {"authentication.upstream"},
}
_RETRYABLE = {409, 429, 503}


def _address(value: str) -> str | dict[str, str]:
    if not isinstance(value, str) or any(ord(c) < 32 or ord(c) == 127 for c in value):
        raise ValueError("invalid_email_address")
    addresses = getaddresses([value])
    if len(addresses) != 1:
        raise ValueError("invalid_email_address")
    name, address = addresses[0]
    if not _ADDRESS.fullmatch(address) or not address.isascii():
        raise ValueError("invalid_email_address")
    return {"address": address, "name": name} if name else address


def _retry_after(value: str | None) -> float | None:
    if not value:
        return None
    try:
        seconds = float(value)
    except (ValueError, TypeError):
        try:
            instant = parsedate_to_datetime(value)
            if instant.tzinfo is None:
                return None
            seconds = (instant - datetime.now(timezone.utc)).total_seconds()
        except (ValueError, TypeError, OverflowError):
            return None
    return seconds if math.isfinite(seconds) and seconds > 0 else None


@register
class CloudflareAdapter(EmailProvider):
    name = "cloudflare"
    display_name = "Cloudflare Email Sending"

    def _settings(self):
        from config import get_settings
        return get_settings()

    def is_available(self) -> bool:
        try:
            import httpx  # noqa: F401
        except ImportError:
            return False
        settings = self._settings()
        return bool(_ACCOUNT.fullmatch(getattr(settings, "cloudflare_account_id", "") or "")
                    and getattr(settings, "cloudflare_email_token", ""))

    def _failure(self, reason: str, *, uncertain: bool = False,
                 retryable: bool = False, retry_after: float | None = None) -> EmailResult:
        return EmailResult(False, self.name, error=reason, raw={
            "reason_code": reason, "uncertain": uncertain, "retryable": retryable,
            "retry_after_seconds": retry_after,
        })

    async def send(self, *, to, subject, html, text=None, from_addr=None, reply_to=None) -> EmailResult:
        import httpx
        settings = self._settings()
        if not self.is_available():
            return self._failure("cloudflare_not_configured")
        sender = (from_addr or getattr(settings, "email_from", "")
                  or getattr(settings, "cloudflare_from", ""))
        try:
            recipient = _address(to)
            payload = {"from": _address(sender), "to": [recipient], "subject": subject}
            if html:
                payload["html"] = html
            if text:
                payload["text"] = text
            if not html and not text:
                return self._failure("cloudflare_message_has_no_body")
            if reply_to:
                payload["reply_to"] = _address(reply_to)
        except ValueError:
            return self._failure("cloudflare_invalid_address")
        address = recipient["address"] if isinstance(recipient, dict) else recipient
        url = ("https://api.cloudflare.com/client/v4/accounts/"
               + settings.cloudflare_account_id + "/email/sending/send")
        try:
            async with httpx.AsyncClient(timeout=15.0, follow_redirects=False) as client:
                response = await client.post(url, json=payload, headers={
                    "Authorization": "Bearer " + settings.cloudflare_email_token,
                    "Content-Type": "application/json",
                })
        except (httpx.RequestError, TimeoutError):
            return self._failure("cloudflare_transport_unconfirmed", uncertain=True)
        try:
            data = response.json()
        except (ValueError, TypeError):
            return self._failure("cloudflare_invalid_response", uncertain=True)
        if not isinstance(data, dict):
            return self._failure("cloudflare_invalid_response", uncertain=True)
        result = data.get("result")
        if 200 <= response.status_code < 300 and data.get("success") is True and isinstance(result, dict):
            message_id = result.get("message_id")
            if (not isinstance(message_id, str) or not message_id or len(message_id) > 998
                    or any(ord(c) < 33 or ord(c) == 127 for c in message_id)):
                return self._failure("cloudflare_missing_receipt", uncertain=True)
            outcomes = {}
            for key in ("delivered", "queued", "permanent_bounces", "suppressed_recipients"):
                values = result.get(key)
                if not isinstance(values, list) or any(not isinstance(v, str) for v in values):
                    return self._failure("cloudflare_invalid_response", uncertain=True)
                outcomes[key] = {v.casefold() for v in values}
            accepted = address.casefold() in (outcomes["delivered"] | outcomes["queued"])
            rejected = address.casefold() in (outcomes["permanent_bounces"] | outcomes["suppressed_recipients"])
            if accepted and not rejected:
                return EmailResult(True, self.name, message_id=message_id,
                    raw={"reason_code": "provider_accepted", "uncertain": False, "retryable": False})
            if rejected and not accepted:
                return self._failure("cloudflare_recipient_rejected")
            return self._failure("cloudflare_recipient_unconfirmed", uncertain=True)
        errors = data.get("errors")
        known = _NO_SEND.get(response.status_code, set())
        if (data.get("success") is False and result is None and isinstance(errors, list) and errors
                and all(isinstance(e, dict) and e.get("message") in
                        {"email.sending.error." + code for code in known} for e in errors)):
            retryable = response.status_code in _RETRYABLE
            return self._failure("cloudflare_retryable" if retryable else "cloudflare_rejected",
                retryable=retryable, retry_after=_retry_after(response.headers.get("Retry-After")))
        # An HTTP 500 (including a named internal error) does not prove that
        # the message was not queued. Preserve it for review without a resend.
        return self._failure("cloudflare_delivery_unconfirmed", uncertain=True)
