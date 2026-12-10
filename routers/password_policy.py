"""REST routes for the password policy service.

Read-only status surface exposing the active policy summary (min length,
required classes, etc.). Backed by `services.password_policy`.
"""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from models.user import User
from routers._service_status import build_service_status_payload
from utils.errors import success_response

router = APIRouter(prefix="/password-policy", tags=["password_policy"])


@router.get("/status")
async def get_password_policy_status(user: User = Depends(require_superadmin)):
    """Return active password policy summary."""
    return success_response(
        "PASSWORD_POLICY.STATUS",
        await build_service_status_payload("password_policy"),
    )
