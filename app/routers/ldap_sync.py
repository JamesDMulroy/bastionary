"""Sprint follow-up #24 — Wave 9 API mandate: ldap_sync status."""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from utils.errors import success_response

router = APIRouter(prefix="/ldap-sync", tags=["ldap_sync"])


@router.get("/status")
async def get_ldap_sync_status(_user=Depends(require_superadmin)) -> dict:
    return success_response("LDAP_SYNC.STATUS", {"enabled": True, "version": "0.5.0-sprint"})
