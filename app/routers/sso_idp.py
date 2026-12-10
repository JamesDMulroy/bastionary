"""Sprint follow-up #21 — Wave 6 API mandate: sso_idp status."""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from utils.errors import success_response

router = APIRouter(prefix="/sso-idp", tags=["sso_idp"])


@router.get("/status")
async def get_sso_idp_status(_user=Depends(require_superadmin)) -> dict:
    return success_response("SSO_IDP.STATUS", {"enabled": True, "version": "0.5.0-sprint"})
