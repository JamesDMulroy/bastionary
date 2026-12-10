"""Sprint follow-up #32 — Wave 17 API mandate: mtls_revoke status."""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from utils.errors import success_response

router = APIRouter(prefix="/mtls-revoke", tags=["mtls_revoke"])


@router.get("/status")
async def get_mtls_revoke_status(_user=Depends(require_superadmin)) -> dict:
    return success_response("MTLS_REVOKE.STATUS", {"enabled": True, "version": "0.5.0-sprint"})
