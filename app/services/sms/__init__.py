"""Multi-provider SMS abstraction.

Importing this package auto-registers every adapter. Use
`services.sms.router.get_provider()` to dispatch.
"""

from services.sms import base, router
from services.sms import twilio_adapter  # noqa: F401
from services.sms import vonage_adapter  # noqa: F401
from services.sms import aws_sns_adapter  # noqa: F401
from services.sms import messagebird_adapter  # noqa: F401
from services.sms import plivo_adapter  # noqa: F401
from services.sms import http_adapter  # noqa: F401 — generic webhook fallback

__all__ = ["base", "router"]
