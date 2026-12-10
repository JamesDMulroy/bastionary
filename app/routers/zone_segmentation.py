"""Sprint follow-up #30 — Wave 15 API mandate: zone_segmentation status."""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from utils.errors import success_response

router = APIRouter(prefix="/zone-segmentation", tags=["zone_segmentation"])


@router.get("/status")
async def get_zone_segmentation_status(_user=Depends(require_superadmin)) -> dict:
    return success_response("ZONE_SEGMENTATION.STATUS", {"enabled": True, "version": "0.5.0-sprint"})
