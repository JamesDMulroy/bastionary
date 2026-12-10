"""REST routes for the adaptive MFA service.

Read-only status surface exposing whether the adaptive MFA engine is
active and shallow counters for risk-driven step-up decisions. Backed by
`services.adaptive_mfa`.
"""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from models.user import User
from routers._service_status import build_service_status_payload
from utils.errors import success_response

router = APIRouter(prefix="/adaptive-mfa", tags=["adaptive_mfa"])


@router.get("/status")
async def get_adaptive_mfa_status(user: User = Depends(require_superadmin)):
    """Return adaptive MFA service health: active flag + decision counters."""
    return success_response(
        "ADAPTIVE_MFA.STATUS",
        await build_service_status_payload("adaptive_mfa"),
    )
