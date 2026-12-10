"""Resend email adapter — REST API."""

from __future__ import annotations

from services.email.base import EmailProvider, EmailResult
from services.email.router import register


@register
class ResendAdapter(EmailProvider):
    name = "resend"
    display_name = "Resend"

    def _settings(self):
        from config import get_settings
        return get_settings()

    def is_available(self) -> bool:
        try:
            import httpx  # noqa: F401
        except ImportError:
            return False
        s = self._settings()
        return bool(getattr(s, "resend_api_key", None))

    async def send(self, *, to, subject, html, text=None, from_addr=None, reply_to=None) -> EmailResult:
        import httpx
        s = self._settings()
        sender = from_addr or getattr(s, "resend_from", None) or "noreply@bastionary.dev"
        payload: dict = {"from": sender, "to": [to], "subject": subject, "html": html}
        if text:
            payload["text"] = text
        if reply_to:
            payload["reply_to"] = reply_to
        try:
            async with httpx.AsyncClient(timeout=15.0) as c:
                resp = await c.post(
                    "https://api.resend.com/emails",
                    headers={
                        "Authorization": f"Bearer {s.resend_api_key}",
                        "Content-Type": "application/json",
                    },
                    json=payload,
                )
                data = resp.json() if resp.content else {}
                if resp.status_code >= 400:
                    return EmailResult(
                        success=False, provider=self.name,
                        error=str(data.get("message", resp.text)), raw=data,
                    )
                return EmailResult(
                    success=True, provider=self.name,
                    message_id=str(data.get("id", "")), raw=data,
                )
        except Exception as e:
            return EmailResult(success=False, provider=self.name, error=str(e))
