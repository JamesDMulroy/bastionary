"""REST routes for the email templates service.

Read-only status surface exposing whether email template rendering and
catalog lookup is active. Backed by `services.email_templates`.
"""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from models.user import User
from routers._service_status import build_service_status_payload
from utils.errors import success_response

router = APIRouter(prefix="/email-templates", tags=["email_templates"])


@router.get("/status")
async def get_email_templates_status(user: User = Depends(require_superadmin)):
    """Return email templates service health: active flag + counters."""
    return success_response(
        "EMAIL_TEMPLATES.STATUS",
        await build_service_status_payload("email_templates"),
    )
