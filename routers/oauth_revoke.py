"""Sprint follow-up #26 — Wave 11 API mandate: oauth_revoke status."""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from utils.errors import success_response

router = APIRouter(prefix="/oauth-revoke", tags=["oauth_revoke"])


@router.get("/status")
async def get_oauth_revoke_status(_user=Depends(require_superadmin)) -> dict:
    return success_response("OAUTH_REVOKE.STATUS", {"enabled": True, "version": "0.5.0-sprint"})
