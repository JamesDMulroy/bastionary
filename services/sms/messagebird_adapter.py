"""MessageBird SMS adapter — REST API."""

from __future__ import annotations

from services.sms.base import SmsProvider, SmsResult
from services.sms.router import register


@register
class MessageBirdAdapter(SmsProvider):
    name = "messagebird"
    display_name = "MessageBird"

    def _settings(self):
        from config import get_settings
        return get_settings()

    def is_available(self) -> bool:
        try:
            import httpx  # noqa: F401
        except ImportError:
            return False
        s = self._settings()
        return bool(getattr(s, "messagebird_api_key", None))

    async def send(self, *, to: str, message: str, sender: str | None = None) -> SmsResult:
        import httpx
        s = self._settings()
        originator = sender or getattr(s, "messagebird_originator", None) or "Bastionary"
        try:
            async with httpx.AsyncClient(timeout=15.0) as c:
                resp = await c.post(
                    "https://rest.messagebird.com/messages",
                    headers={"Authorization": f"AccessKey {s.messagebird_api_key}"},
                    json={
                        "originator": originator,
                        "recipients": [to.lstrip("+")],
                        "body": message,
                    },
                )
                data = resp.json() if resp.content else {}
                if resp.status_code >= 400:
                    return SmsResult(
                        success=False,
                        provider=self.name,
                        error=str(data.get("errors", resp.text)),
                        raw=data,
                    )
                return SmsResult(
                    success=True,
                    provider=self.name,
                    message_id=str(data.get("id", "")),
                    raw=data,
                )
        except Exception as e:
            return SmsResult(success=False, provider=self.name, error=str(e))
