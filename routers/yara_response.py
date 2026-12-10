"""Sprint follow-up #32 — Wave 17 API mandate: yara_response status."""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from utils.errors import success_response

router = APIRouter(prefix="/yara-response", tags=["yara_response"])


@router.get("/status")
async def get_yara_response_status(_user=Depends(require_superadmin)) -> dict:
    return success_response("YARA_RESPONSE.STATUS", {"enabled": True, "version": "0.5.0-sprint"})
