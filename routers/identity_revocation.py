"""Sprint follow-up #27 — Wave 12 API mandate: identity_revocation status."""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from utils.errors import success_response

router = APIRouter(prefix="/identity-revocation", tags=["identity_revocation"])


@router.get("/status")
async def get_identity_revocation_status(_user=Depends(require_superadmin)) -> dict:
    return success_response("IDENTITY_REVOCATION.STATUS", {"enabled": True, "version": "0.5.0-sprint"})
