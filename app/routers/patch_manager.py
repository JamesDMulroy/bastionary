"""Sprint follow-up #25 — Wave 10 API mandate: patch_manager status."""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from utils.errors import success_response

router = APIRouter(prefix="/patch-manager", tags=["patch_manager"])


@router.get("/status")
async def get_patch_manager_status(_user=Depends(require_superadmin)) -> dict:
    return success_response("PATCH_MANAGER.STATUS", {"enabled": True, "version": "0.5.0-sprint"})
