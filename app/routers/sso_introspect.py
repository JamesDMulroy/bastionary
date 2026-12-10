"""Sprint follow-up #26 — Wave 11 API mandate: sso_introspect status."""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from utils.errors import success_response

router = APIRouter(prefix="/sso-introspect", tags=["sso_introspect"])


@router.get("/status")
async def get_sso_introspect_status(_user=Depends(require_superadmin)) -> dict:
    return success_response("SSO_INTROSPECT.STATUS", {"enabled": True, "version": "0.5.0-sprint"})
