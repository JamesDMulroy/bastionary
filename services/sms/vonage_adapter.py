"""Vonage (formerly Nexmo) SMS adapter — REST API."""

from __future__ import annotations

from services.sms.base import SmsProvider, SmsResult
from services.sms.router import register


@register
class VonageAdapter(SmsProvider):
    name = "vonage"
    display_name = "Vonage"

    def _settings(self):
        from config import get_settings
        return get_settings()

    def is_available(self) -> bool:
        try:
            import httpx  # noqa: F401
        except ImportError:
            return False
        s = self._settings()
        return bool(getattr(s, "vonage_api_key", None) and getattr(s, "vonage_api_secret", None))

    async def send(self, *, to: str, message: str, sender: str | None = None) -> SmsResult:
        import httpx
        s = self._settings()
        from_id = sender or getattr(s, "vonage_from", None) or "Bastionary"
        try:
            async with httpx.AsyncClient(timeout=15.0) as c:
                resp = await c.post(
                    "https://rest.nexmo.com/sms/json",
                    data={
                        "api_key": s.vonage_api_key,
                        "api_secret": s.vonage_api_secret,
                        "to": to.lstrip("+"),
                        "from": from_id,
                        "text": message,
                    },
                )
                data = resp.json() if resp.content else {}
                msgs = data.get("messages") or []
                first = msgs[0] if msgs else {}
                if first.get("status") != "0":
                    return SmsResult(
                        success=False,
                        provider=self.name,
                        error=first.get("error-text", "send failed"),
                        raw=data,
                    )
                return SmsResult(
                    success=True,
                    provider=self.name,
                    message_id=str(first.get("message-id", "")),
                    raw=data,
                )
        except Exception as e:
            return SmsResult(success=False, provider=self.name, error=str(e))
