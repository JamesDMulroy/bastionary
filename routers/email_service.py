"""REST routes for the email service.

Sprint follow-up #14 - thin read-only status surface backed by
`services.email_service` (async email send/template/welcome operations).
"""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from models.user import User
from routers._service_status import build_service_status_payload
from utils.errors import success_response

router = APIRouter(prefix="/email-service", tags=["email_service"])


@router.get("/status")
async def get_email_service_status(user: User = Depends(require_superadmin)):
    """Return email service status."""
    return success_response(
        "EMAIL_SERVICE.STATUS",
        await build_service_status_payload("email_service"),
    )
