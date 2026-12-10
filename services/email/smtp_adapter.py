"""SMTP email adapter — wraps the legacy services/email_sender.py for backwards compat.

Always available (falls back to dev-log when BASTION_SMTP_ENABLED=false).
"""

from __future__ import annotations

import asyncio

from services.email.base import EmailProvider, EmailResult
from services.email.router import register


@register
class SmtpAdapter(EmailProvider):
    name = "smtp"
    display_name = "SMTP"

    def is_available(self) -> bool:
        return True  # dev-fallback logs when SMTP not configured

    async def send(self, *, to, subject, html, text=None, from_addr=None, reply_to=None) -> EmailResult:
        try:
            from services.email_sender import send_raw
            ok = await asyncio.to_thread(send_raw, to, subject, html)
            return EmailResult(success=bool(ok), provider=self.name)
        except Exception as e:
            return EmailResult(success=False, provider=self.name, error=str(e))
