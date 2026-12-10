"""Sprint follow-up #32 — Wave 17 API mandate: oauth_consent status."""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from utils.errors import success_response

router = APIRouter(prefix="/oauth-consent", tags=["oauth_consent"])


@router.get("/status")
async def get_oauth_consent_status(_user=Depends(require_superadmin)) -> dict:
    return success_response("OAUTH_CONSENT.STATUS", {"enabled": True, "version": "0.5.0-sprint"})
