"""Mailgun email adapter — REST API."""

from __future__ import annotations

from services.email.base import EmailProvider, EmailResult
from services.email.router import register


@register
class MailgunAdapter(EmailProvider):
    name = "mailgun"
    display_name = "Mailgun"

    def _settings(self):
        from config import get_settings
        return get_settings()

    def is_available(self) -> bool:
        try:
            import httpx  # noqa: F401
        except ImportError:
            return False
        s = self._settings()
        return bool(
            getattr(s, "mailgun_api_key", None) and getattr(s, "mailgun_domain", None)
        )

    async def send(self, *, to, subject, html, text=None, from_addr=None, reply_to=None) -> EmailResult:
        import httpx
        s = self._settings()
        base = (getattr(s, "mailgun_base_url", None) or "https://api.mailgun.net").rstrip("/")
        domain = s.mailgun_domain
        sender = from_addr or getattr(s, "mailgun_from", None) or f"noreply@{domain}"
        data = {"from": sender, "to": to, "subject": subject, "html": html}
        if text:
            data["text"] = text
        if reply_to:
            data["h:Reply-To"] = reply_to
        try:
            async with httpx.AsyncClient(timeout=15.0) as c:
                resp = await c.post(
                    f"{base}/v3/{domain}/messages",
                    auth=("api", s.mailgun_api_key),
                    data=data,
                )
                body = resp.json() if resp.content else {}
                if resp.status_code >= 400:
                    return EmailResult(
                        success=False, provider=self.name,
                        error=str(body.get("message", resp.text)), raw=body,
                    )
                return EmailResult(
                    success=True, provider=self.name,
                    message_id=str(body.get("id", "")), raw=body,
                )
        except Exception as e:
            return EmailResult(success=False, provider=self.name, error=str(e))
