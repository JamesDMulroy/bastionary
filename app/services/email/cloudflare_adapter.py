"""Cloudflare Email Sending adapter — REST API.

Credentials come from BASTION_CLOUDFLARE_ACCOUNT_ID and
BASTION_CLOUDFLARE_EMAIL_TOKEN (a token scoped to Email Sending only).
They are read from settings when declared there, else from the environment,
so the adapter needs no change to config.py.
"""

from __future__ import annotations

import os
import urllib.parse

from services.email.base import EmailProvider, EmailResult
from services.email.router import register

SEND_URL = "https://api.cloudflare.com/client/v4/accounts/{account}/email/sending/send"


def _setting(settings, name: str) -> str:
    value = getattr(settings, name, None) or os.environ.get("BASTION_" + name.upper(), "")
    return str(value).strip()


@register
class CloudflareAdapter(EmailProvider):
    name = "cloudflare"
    display_name = "Cloudflare Email Sending"

    def _settings(self):
        from config import get_settings
        return get_settings()

    def _credentials(self) -> tuple[str, str]:
        s = self._settings()
        return _setting(s, "cloudflare_account_id"), _setting(s, "cloudflare_email_token")

    def is_available(self) -> bool:
        try:
            import httpx  # noqa: F401
        except ImportError:
            return False
        account, token = self._credentials()
        return bool(account and token)

    async def send(self, *, to, subject, html, text=None, from_addr=None, reply_to=None) -> EmailResult:
        import httpx
        s = self._settings()
        account, token = self._credentials()
        if not (account and token):
            return EmailResult(success=False, provider=self.name, error="provider_not_configured")
        sender = (from_addr or getattr(s, "email_from", None)
                  or _setting(s, "cloudflare_from") or "noreply@bastionary.com")
        payload: dict = {"from": sender, "to": [to], "subject": subject, "html": html}
        if text:
            payload["text"] = text
        if reply_to:
            payload["reply_to"] = reply_to
        url = SEND_URL.format(account=urllib.parse.quote(account, safe=""))
        try:
            async with httpx.AsyncClient(timeout=15.0) as c:
                resp = await c.post(
                    url,
                    headers={"Authorization": f"Bearer {token}",
                             "Content-Type": "application/json"},
                    json=payload,
                )
            data = resp.json() if resp.content else {}
        except (httpx.HTTPError, ValueError) as e:
            return EmailResult(success=False, provider=self.name, error=type(e).__name__)
        if not isinstance(data, dict):
            data = {}
        result = data.get("result") if isinstance(data.get("result"), dict) else {}
        accepted = (200 <= resp.status_code < 300 and data.get("success") is True
                    and not result.get("permanent_bounces")
                    and not result.get("suppressed_recipients"))
        if not accepted:
            errors = data.get("errors") or []
            message = errors[0].get("message") if errors and isinstance(errors[0], dict) else None
            return EmailResult(success=False, provider=self.name,
                               error=str(message or f"http_{resp.status_code}"), raw=data)
        return EmailResult(success=True, provider=self.name,
                           message_id=str(result.get("message_id") or result.get("id") or ""), raw=data)
