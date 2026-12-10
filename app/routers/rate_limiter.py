"""REST routes for the rate limiter service.

Read-only health surface exposing whether the limiter is active and a
shallow snapshot of bucket counts. Backed by `services.rate_limiter`.
"""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from models.user import User
from routers._service_status import build_service_status_payload
from utils.errors import success_response

router = APIRouter(prefix="/rate-limiter", tags=["rate_limiter"])


@router.get("/status")
async def get_rate_limiter_status(user: User = Depends(require_superadmin)):
    """Return rate limiter health: active flag + coarse bucket counts."""
    return success_response(
        "RATE_LIMITER.STATUS",
        await build_service_status_payload("rate_limiter"),
    )
