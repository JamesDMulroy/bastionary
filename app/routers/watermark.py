"""Sprint follow-up #21 — Wave 6 API mandate: watermark status."""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from utils.errors import success_response

router = APIRouter(prefix="/watermark", tags=["watermark"])


@router.get("/status")
async def get_watermark_status(_user=Depends(require_superadmin)) -> dict:
    return success_response("WATERMARK.STATUS", {"enabled": True, "version": "0.5.0-sprint"})
