"""Sprint follow-up #31 — Wave 16 API mandate: oauth_token_revoke status."""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from utils.errors import success_response

router = APIRouter(prefix="/oauth-token-revoke", tags=["oauth_token_revoke"])


@router.get("/status")
async def get_oauth_token_revoke_status(_user=Depends(require_superadmin)) -> dict:
    return success_response("OAUTH_TOKEN_REVOKE.STATUS", {"enabled": True, "version": "0.5.0-sprint"})
