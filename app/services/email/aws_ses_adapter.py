"""AWS SES email adapter — uses boto3."""

from __future__ import annotations

import asyncio

from services.email.base import EmailProvider, EmailResult
from services.email.router import register


@register
class AwsSesAdapter(EmailProvider):
    name = "aws_ses"
    display_name = "AWS SES"

    def _settings(self):
        from config import get_settings
        return get_settings()

    def is_available(self) -> bool:
        try:
            import boto3  # noqa: F401
        except ImportError:
            return False
        s = self._settings()
        return bool(getattr(s, "aws_region", None) or getattr(s, "aws_ses_region", None))

    async def send(self, *, to, subject, html, text=None, from_addr=None, reply_to=None) -> EmailResult:
        import boto3  # type: ignore
        s = self._settings()
        region = getattr(s, "aws_ses_region", None) or getattr(s, "aws_region", None) or "us-east-1"
        sender = from_addr or getattr(s, "aws_ses_from", None) or "noreply@bastionary.dev"
        try:
            client = boto3.client(
                "ses",
                region_name=region,
                aws_access_key_id=getattr(s, "aws_access_key_id", None) or None,
                aws_secret_access_key=getattr(s, "aws_secret_access_key", None) or None,
            )
            body: dict = {"Html": {"Data": html, "Charset": "UTF-8"}}
            if text:
                body["Text"] = {"Data": text, "Charset": "UTF-8"}
            kwargs = {
                "Source": sender,
                "Destination": {"ToAddresses": [to]},
                "Message": {
                    "Subject": {"Data": subject, "Charset": "UTF-8"},
                    "Body": body,
                },
            }
            if reply_to:
                kwargs["ReplyToAddresses"] = [reply_to]
            resp = await asyncio.to_thread(client.send_email, **kwargs)
            return EmailResult(
                success=True, provider=self.name,
                message_id=str(resp.get("MessageId", "")), raw=resp,
            )
        except Exception as e:
            return EmailResult(success=False, provider=self.name, error=str(e))
