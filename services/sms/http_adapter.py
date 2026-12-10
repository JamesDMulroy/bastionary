"""Generic HTTP webhook SMS adapter — backwards-compat with sms_auth.py.

Posts {"to": ..., "message": ...} to BASTION_SMS_PROVIDER_URL with optional
X-API-Key header from BASTION_SMS_API_KEY. Falls back to logging when no URL
is configured (dev mode).
"""

from __future__ import annotations

import logging

from services.sms.base import SmsProvider, SmsResult
from services.sms.router import register

logger = logging.getLogger("bastion.sms")


@register
class HttpAdapter(SmsProvider):
    name = "http"
    display_name = "Generic HTTP webhook"

    def _settings(self):
        from config import get_settings
        return get_settings()

    def is_available(self) -> bool:
        # The HTTP adapter is always "available" — it logs in dev mode if no URL set.
        return True

    async def send(self, *, to: str, message: str, sender: str | None = None) -> SmsResult:
        s = self._settings()
        url = (getattr(s, "sms_provider_url", None) or "").strip()
        api_key = (getattr(s, "sms_api_key", None) or "").strip()
        if not url:
            logger.info("sms_dev_fallback to=***%s (message not logged)", (to or "")[-2:])
            return SmsResult(success=True, provider=self.name, message_id="dev-fallback")
        try:
            import httpx
            async with httpx.AsyncClient(timeout=10.0) as c:
                resp = await c.post(
                    url,
                    json={"to": to, "message": message},
                    headers={"X-API-Key": api_key} if api_key else {},
                )
                resp.raise_for_status()
                return SmsResult(success=True, provider=self.name, raw={"status": resp.status_code})
        except Exception as e:
            logger.exception("sms_http_dispatch_failed")
            return SmsResult(success=False, provider=self.name, error=str(e))
