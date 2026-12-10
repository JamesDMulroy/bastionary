"""REST routes for the webauthn challenges service.

Read-only status surface exposing whether the WebAuthn challenge store is
active and shallow counters for issued/consumed challenges. Backed by
`services.webauthn_challenges`.
"""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from models.user import User
from routers._service_status import build_service_status_payload
from utils.errors import success_response

router = APIRouter(prefix="/webauthn-challenges", tags=["webauthn_challenges"])


@router.get("/status")
async def get_webauthn_challenges_status(user: User = Depends(require_superadmin)):
    """Return webauthn challenge store health: active flag + challenge counters."""
    return success_response(
        "WEBAUTHN_CHALLENGES.STATUS",
        await build_service_status_payload("webauthn_challenges"),
    )
