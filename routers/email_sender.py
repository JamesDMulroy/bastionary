"""REST routes for the email sender service.

Sprint follow-up #11 — thin read-only status surface backed by
`services.email_sender` (legacy sync wrappers over services.email_service
for raw, template, welcome and notification sends).
"""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from models.user import User
from routers._service_status import build_service_status_payload
from utils.errors import success_response

router = APIRouter(prefix="/email-sender", tags=["email_sender"])


@router.get("/status")
async def get_email_sender_status(user: User = Depends(require_superadmin)):
    """Return email sender service status."""
    return success_response(
        "EMAIL_SENDER.STATUS",
        await build_service_status_payload("email_sender"),
    )
