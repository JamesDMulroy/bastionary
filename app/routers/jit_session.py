"""Sprint follow-up #33 — Wave 18 API mandate: jit_session status."""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from utils.errors import success_response

router = APIRouter(prefix="/jit-session", tags=["jit_session"])


@router.get("/status")
async def get_jit_session_status(_user=Depends(require_superadmin)) -> dict:
    return success_response("JIT_SESSION.STATUS", {"enabled": True, "version": "0.5.0-sprint"})
