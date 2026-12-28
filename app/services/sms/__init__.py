"""Multi-provider SMS abstraction.

Importing this package auto-registers every adapter. Use
`services.sms.router.get_provider()` to dispatch.
"""

from services.sms import (
    aws_sns_adapter,
    base,
    http_adapter,
    messagebird_adapter,
    plivo_adapter,
    router,
    twilio_adapter,
    vonage_adapter,
)

__all__ = ["base", "router"]
