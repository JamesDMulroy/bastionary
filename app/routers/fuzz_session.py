"""Sprint follow-up #27 — Wave 12 API mandate: fuzz_session status."""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from utils.errors import success_response

router = APIRouter(prefix="/fuzz-session", tags=["fuzz_session"])


@router.get("/status")
async def get_fuzz_session_status(_user=Depends(require_superadmin)) -> dict:
    return success_response("FUZZ_SESSION.STATUS", {"enabled": True, "version": "0.5.0-sprint"})
