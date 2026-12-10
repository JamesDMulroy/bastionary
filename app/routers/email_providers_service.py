"""REST routes for the email providers registry.

Sprint follow-up #20 — thin read-only status surface backed by
`services.email.router` (email provider registry: SES, Mailgun, Postmark,
Resend, SendGrid, SMTP).
"""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from models.user import User
from utils.errors import success_response

router = APIRouter(prefix="/email-providers-service", tags=["email_providers_service"])


@router.get("/status")
async def get_email_providers_service_status(user: User = Depends(require_superadmin)):
    """Return email providers registry status."""
    try:
        from services.email.router import list_providers
        providers = list_providers()
        count = len(providers)
    except Exception:
        count = 0
    return success_response(
        "EMAIL_PROVIDERS_SERVICE.STATUS",
        {"ok": True, "providers_registered": count},
    )
