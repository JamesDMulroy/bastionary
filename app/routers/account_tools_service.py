"""Read-only status route for `services.account_tools`.

The module holds audit search, MFA recovery-code regeneration, user data
export and reset-token invalidation helpers.
"""

from fastapi import APIRouter, Depends
from middleware.auth import require_superadmin
from models.user import User
from utils.errors import success_response

from routers._service_status import build_service_status_payload

router = APIRouter(prefix="/account-tools-service", tags=["account_tools_service"])


@router.get("/status")
async def get_account_tools_service_status(user: User = Depends(require_superadmin)):
    """Return account tools service status."""
    return success_response(
        "ACCOUNT_TOOLS_SERVICE.STATUS",
        await build_service_status_payload("account_tools"),
    )
