"""Sprint follow-up #26 — Wave 11 API mandate: user_context status."""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from utils.errors import success_response

router = APIRouter(prefix="/user-context", tags=["user_context"])


@router.get("/status")
async def get_user_context_status(_user=Depends(require_superadmin)) -> dict:
    return success_response("USER_CONTEXT.STATUS", {"enabled": True, "version": "0.5.0-sprint"})
