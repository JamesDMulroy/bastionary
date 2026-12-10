"""AWS SNS SMS adapter — uses boto3 if available."""

from __future__ import annotations

import asyncio

from services.sms.base import SmsProvider, SmsResult
from services.sms.router import register


@register
class AwsSnsAdapter(SmsProvider):
    name = "aws_sns"
    display_name = "AWS SNS"

    def _settings(self):
        from config import get_settings
        return get_settings()

    def is_available(self) -> bool:
        try:
            import boto3  # noqa: F401
        except ImportError:
            return False
        s = self._settings()
        # Allow IAM-role creds (no explicit key) as long as region is set
        return bool(getattr(s, "aws_region", None) or getattr(s, "aws_sns_region", None))

    async def send(self, *, to: str, message: str, sender: str | None = None) -> SmsResult:
        import boto3  # type: ignore
        s = self._settings()
        region = getattr(s, "aws_sns_region", None) or getattr(s, "aws_region", None) or "us-east-1"
        try:
            client = boto3.client(
                "sns",
                region_name=region,
                aws_access_key_id=getattr(s, "aws_access_key_id", None) or None,
                aws_secret_access_key=getattr(s, "aws_secret_access_key", None) or None,
            )
            attrs: dict = {}
            if sender:
                attrs["AWS.SNS.SMS.SenderID"] = {"DataType": "String", "StringValue": sender}
            resp = await asyncio.to_thread(
                client.publish,
                PhoneNumber=to,
                Message=message,
                MessageAttributes=attrs or None,
            )
            return SmsResult(
                success=True,
                provider=self.name,
                message_id=str(resp.get("MessageId", "")),
                raw=resp,
            )
        except Exception as e:
            return SmsResult(success=False, provider=self.name, error=str(e))
