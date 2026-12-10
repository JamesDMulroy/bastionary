"""Twilio SMS adapter — REST API, no SDK required."""

from __future__ import annotations

import base64
from typing import Any

from services.sms.base import SmsProvider, SmsResult
from services.sms.router import register


@register
class TwilioAdapter(SmsProvider):
    name = "twilio"
    display_name = "Twilio"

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
            getattr(s, "twilio_account_sid", None)
            and getattr(s, "twilio_auth_token", None)
            and getattr(s, "twilio_from_number", None)
        )

    async def send(self, *, to: str, message: str, sender: str | None = None) -> SmsResult:
        import httpx
        s = self._settings()
        sid = s.twilio_account_sid
        token = s.twilio_auth_token
        from_num = sender or s.twilio_from_number
        url = f"https://api.twilio.com/2010-04-01/Accounts/{sid}/Messages.json"
        auth = base64.b64encode(f"{sid}:{token}".encode()).decode()
        try:
            async with httpx.AsyncClient(timeout=15.0) as c:
                resp = await c.post(
                    url,
                    headers={
                        "Authorization": f"Basic {auth}",
                        "Content-Type": "application/x-www-form-urlencoded",
                    },
                    data={"From": from_num, "To": to, "Body": message},
                )
                data: dict[str, Any] = resp.json() if resp.content else {}
                if resp.status_code >= 400:
                    return SmsResult(
                        success=False,
                        provider=self.name,
                        error=str(data.get("message", resp.text)),
                        raw=data,
                    )
                return SmsResult(
                    success=True,
                    provider=self.name,
                    message_id=str(data.get("sid", "")),
                    raw=data,
                )
        except Exception as e:
            return SmsResult(success=False, provider=self.name, error=str(e))
