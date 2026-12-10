"""Sprint follow-up #33 — Wave 18 API mandate: identity_session status."""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from utils.errors import success_response

router = APIRouter(prefix="/identity-session", tags=["identity_session"])


@router.get("/status")
async def get_identity_session_status(_user=Depends(require_superadmin)) -> dict:
    return success_response("IDENTITY_SESSION.STATUS", {"enabled": True, "version": "0.5.0-sprint"})
