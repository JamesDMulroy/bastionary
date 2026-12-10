"""Sprint follow-up #27 — Wave 12 API mandate: blocklist_sync status."""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from utils.errors import success_response

router = APIRouter(prefix="/blocklist-sync", tags=["blocklist_sync"])


@router.get("/status")
async def get_blocklist_sync_status(_user=Depends(require_superadmin)) -> dict:
    return success_response("BLOCKLIST_SYNC.STATUS", {"enabled": True, "version": "0.5.0-sprint"})
