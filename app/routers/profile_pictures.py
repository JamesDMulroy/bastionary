"""REST routes for the profile pictures service.

Read-only status surface exposing whether profile picture URL management
is active and shallow counters for avatar updates. Backed by
`services.profile_pictures`.
"""

from fastapi import APIRouter, Depends
from middleware.auth import require_superadmin
from models.user import User
from utils.errors import success_response

from routers._service_status import build_service_status_payload

router = APIRouter(prefix="/profile-pictures", tags=["profile_pictures"])


@router.get("/status")
async def get_profile_pictures_status(user: User = Depends(require_superadmin)):
    """Return profile pictures service health: active flag + avatar counters."""
    return success_response(
        "PROFILE_PICTURES.STATUS",
        await build_service_status_payload("profile_pictures"),
    )
