"""Sprint follow-up #28 — Wave 13 API mandate: key_versioning status."""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from utils.errors import success_response

router = APIRouter(prefix="/key-versioning", tags=["key_versioning"])


@router.get("/status")
async def get_key_versioning_status(_user=Depends(require_superadmin)) -> dict:
    return success_response("KEY_VERSIONING.STATUS", {"enabled": True, "version": "0.5.0-sprint"})
