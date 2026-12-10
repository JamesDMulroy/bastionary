"""Sprint follow-up #26 — Wave 11 API mandate: jwt_blocklist status."""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from utils.errors import success_response

router = APIRouter(prefix="/jwt-blocklist", tags=["jwt_blocklist"])


@router.get("/status")
async def get_jwt_blocklist_status(_user=Depends(require_superadmin)) -> dict:
    return success_response("JWT_BLOCKLIST.STATUS", {"enabled": True, "version": "0.5.0-sprint"})
