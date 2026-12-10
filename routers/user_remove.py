"""Sprint follow-up #27 — Wave 12 API mandate: user_remove status."""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from utils.errors import success_response

router = APIRouter(prefix="/user-remove", tags=["user_remove"])


@router.get("/status")
async def get_user_remove_status(_user=Depends(require_superadmin)) -> dict:
    return success_response("USER_REMOVE.STATUS", {"enabled": True, "version": "0.5.0-sprint"})
