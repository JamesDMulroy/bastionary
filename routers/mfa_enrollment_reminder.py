"""REST routes for the MFA enrollment reminder service.

Read-only status surface exposing whether the MFA enrollment reminder
scheduler is active and shallow counters for reminder dispatches.
Backed by `services.mfa_enrollment_reminder`.
"""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from models.user import User
from routers._service_status import build_service_status_payload
from utils.errors import success_response

router = APIRouter(prefix="/mfa-enrollment-reminder", tags=["mfa_enrollment_reminder"])


@router.get("/status")
async def get_mfa_enrollment_reminder_status(user: User = Depends(require_superadmin)):
    """Return MFA enrollment reminder service health: active flag + dispatch counters."""
    return success_response(
        "MFA_ENROLLMENT_REMINDER.STATUS",
        await build_service_status_payload("mfa_enrollment_reminder"),
    )
