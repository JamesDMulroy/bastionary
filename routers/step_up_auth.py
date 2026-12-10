"""REST routes for the step-up authentication service.

Read-only status surface exposing whether the step-up auth engine is
active and a shallow count of pending challenges. Backed by
`services.step_up_auth`.
"""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from models.user import User
from routers._service_status import build_service_status_payload
from utils.errors import success_response

router = APIRouter(prefix="/step-up-auth", tags=["step_up_auth"])


@router.get("/status")
async def get_step_up_auth_status(user: User = Depends(require_superadmin)):
    """Return step-up auth service health: active flag + pending challenge count."""
    return success_response(
        "STEP_UP_AUTH.STATUS",
        await build_service_status_payload("step_up_auth"),
    )
