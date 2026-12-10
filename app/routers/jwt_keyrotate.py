"""Sprint follow-up #28 — Wave 13 API mandate: jwt_keyrotate status."""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from utils.errors import success_response

router = APIRouter(prefix="/jwt-keyrotate", tags=["jwt_keyrotate"])


@router.get("/status")
async def get_jwt_keyrotate_status(_user=Depends(require_superadmin)) -> dict:
    return success_response("JWT_KEYROTATE.STATUS", {"enabled": True, "version": "0.5.0-sprint"})
