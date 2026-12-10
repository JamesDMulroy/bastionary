"""REST routes for the DPoP tokens service.

Read-only status surface exposing whether DPoP (demonstration of
proof-of-possession) token validation is active. Backed by
`services.dpop_tokens`.
"""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from models.user import User
from routers._service_status import build_service_status_payload
from utils.errors import success_response

router = APIRouter(prefix="/dpop-tokens", tags=["dpop_tokens"])


@router.get("/status")
async def get_dpop_tokens_status(user: User = Depends(require_superadmin)):
    """Return DPoP tokens service health: active flag + counters."""
    return success_response(
        "DPOP_TOKENS.STATUS",
        await build_service_status_payload("dpop_tokens"),
    )
