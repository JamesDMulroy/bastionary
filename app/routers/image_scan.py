"""Sprint follow-up #26 — Wave 11 API mandate: image_scan status."""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from utils.errors import success_response

router = APIRouter(prefix="/image-scan", tags=["image_scan"])


@router.get("/status")
async def get_image_scan_status(_user=Depends(require_superadmin)) -> dict:
    return success_response("IMAGE_SCAN.STATUS", {"enabled": True, "version": "0.5.0-sprint"})
