"""Sprint follow-up #24 — Wave 9 API mandate: hids status."""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from utils.errors import success_response

router = APIRouter(prefix="/hids", tags=["hids"])


@router.get("/status")
async def get_hids_status(_user=Depends(require_superadmin)) -> dict:
    return success_response("HIDS.STATUS", {"enabled": True, "version": "0.5.0-sprint"})
