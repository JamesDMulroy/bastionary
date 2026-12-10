"""REST routes for the SMS providers registry.

Sprint follow-up #20 — thin read-only status surface backed by
`services.sms.router` (SMS provider registry: Twilio, Vonage, Plivo,
MessageBird, AWS SNS, generic HTTP).
"""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from models.user import User
from utils.errors import success_response

router = APIRouter(prefix="/sms-providers-service", tags=["sms_providers_service"])


@router.get("/status")
async def get_sms_providers_service_status(user: User = Depends(require_superadmin)):
    """Return SMS providers registry status."""
    try:
        from services.sms.router import list_providers
        providers = list_providers()
        count = len(providers)
    except Exception:
        count = 0
    return success_response(
        "SMS_PROVIDERS_SERVICE.STATUS",
        {"ok": True, "providers_registered": count},
    )
