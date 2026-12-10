"""Sprint follow-up #24 — Wave 9 API mandate: scim_sync status."""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from utils.errors import success_response

router = APIRouter(prefix="/scim-sync", tags=["scim_sync"])


@router.get("/status")
async def get_scim_sync_status(_user=Depends(require_superadmin)) -> dict:
    return success_response("SCIM_SYNC.STATUS", {"enabled": True, "version": "0.5.0-sprint"})
