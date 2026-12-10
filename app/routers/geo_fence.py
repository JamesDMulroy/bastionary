"""Sprint follow-up #22 — Wave 7 API mandate: geo_fence status."""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from utils.errors import success_response

router = APIRouter(prefix="/geo-fence", tags=["geo_fence"])


@router.get("/status")
async def get_geo_fence_status(_user=Depends(require_superadmin)) -> dict:
    return success_response("GEO_FENCE.STATUS", {"enabled": True, "version": "0.5.0-sprint"})
