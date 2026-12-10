"""Plivo SMS adapter — REST API."""

from __future__ import annotations

import base64

from services.sms.base import SmsProvider, SmsResult
from services.sms.router import register


@register
class PlivoAdapter(SmsProvider):
    name = "plivo"
    display_name = "Plivo"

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
            getattr(s, "plivo_auth_id", None)
            and getattr(s, "plivo_auth_token", None)
            and getattr(s, "plivo_from_number", None)
        )

    async def send(self, *, to: str, message: str, sender: str | None = None) -> SmsResult:
        import httpx
        s = self._settings()
        auth_id = s.plivo_auth_id
        token = s.plivo_auth_token
        from_num = sender or s.plivo_from_number
        auth = base64.b64encode(f"{auth_id}:{token}".encode()).decode()
        try:
            async with httpx.AsyncClient(timeout=15.0) as c:
                resp = await c.post(
                    f"https://api.plivo.com/v1/Account/{auth_id}/Message/",
                    headers={
                        "Authorization": f"Basic {auth}",
                        "Content-Type": "application/json",
                    },
                    json={"src": from_num, "dst": to, "text": message},
                )
                data = resp.json() if resp.content else {}
                if resp.status_code >= 400:
                    return SmsResult(
                        success=False,
                        provider=self.name,
                        error=str(data.get("error", resp.text)),
                        raw=data,
                    )
                msg_uuids = data.get("message_uuid") or []
                return SmsResult(
                    success=True,
                    provider=self.name,
                    message_id=str(msg_uuids[0] if msg_uuids else ""),
                    raw=data,
                )
        except Exception as e:
            return SmsResult(success=False, provider=self.name, error=str(e))
