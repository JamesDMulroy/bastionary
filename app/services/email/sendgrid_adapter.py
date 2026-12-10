"""SendGrid email adapter — REST v3."""

from __future__ import annotations

from services.email.base import EmailProvider, EmailResult
from services.email.router import register


@register
class SendGridAdapter(EmailProvider):
    name = "sendgrid"
    display_name = "SendGrid"

    def _settings(self):
        from config import get_settings
        return get_settings()

    def is_available(self) -> bool:
        try:
            import httpx  # noqa: F401
        except ImportError:
            return False
        s = self._settings()
        return bool(getattr(s, "sendgrid_api_key", None))

    async def send(self, *, to, subject, html, text=None, from_addr=None, reply_to=None) -> EmailResult:
        import httpx
        s = self._settings()
        sender = from_addr or getattr(s, "sendgrid_from", None) or getattr(s, "smtp_from", None) or "noreply@bastionary.dev"
        content = [{"type": "text/html", "value": html}]
        if text:
            content.insert(0, {"type": "text/plain", "value": text})
        payload = {
            "personalizations": [{"to": [{"email": to}]}],
            "from": {"email": sender},
            "subject": subject,
            "content": content,
        }
        if reply_to:
            payload["reply_to"] = {"email": reply_to}
        try:
            async with httpx.AsyncClient(timeout=15.0) as c:
                resp = await c.post(
                    "https://api.sendgrid.com/v3/mail/send",
                    headers={
                        "Authorization": f"Bearer {s.sendgrid_api_key}",
                        "Content-Type": "application/json",
                    },
                    json=payload,
                )
                if resp.status_code >= 400:
                    return EmailResult(success=False, provider=self.name, error=resp.text)
                return EmailResult(
                    success=True,
                    provider=self.name,
                    message_id=resp.headers.get("X-Message-Id", ""),
                )
        except Exception as e:
            return EmailResult(success=False, provider=self.name, error=str(e))
