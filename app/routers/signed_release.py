"""Sprint follow-up #21 — Wave 6 API mandate: signed_release status."""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from utils.errors import success_response

router = APIRouter(prefix="/signed-release", tags=["signed_release"])


@router.get("/status")
async def get_signed_release_status(_user=Depends(require_superadmin)) -> dict:
    return success_response("SIGNED_RELEASE.STATUS", {"enabled": True, "version": "0.5.0-sprint"})
