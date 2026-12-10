"""REST routes for the account recovery service.

Sprint follow-up #18 — thin read-only status surface backed by
`services.account_recovery` (alternate-channel account recovery flows).
"""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from models.user import User
from routers._service_status import build_service_status_payload
from utils.errors import success_response

router = APIRouter(prefix="/account-recovery-service", tags=["account_recovery_service"])


@router.get("/status")
async def get_account_recovery_status(user: User = Depends(require_superadmin)):
    """Return account recovery service status."""
    return success_response(
        "ACCOUNT_RECOVERY_SERVICE.STATUS",
        await build_service_status_payload("account_recovery"),
    )
