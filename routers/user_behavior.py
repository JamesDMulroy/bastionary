"""Sprint follow-up #25 — Wave 10 API mandate: user_behavior status."""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from utils.errors import success_response

router = APIRouter(prefix="/user-behavior", tags=["user_behavior"])


@router.get("/status")
async def get_user_behavior_status(_user=Depends(require_superadmin)) -> dict:
    return success_response("USER_BEHAVIOR.STATUS", {"enabled": True, "version": "0.5.0-sprint"})
