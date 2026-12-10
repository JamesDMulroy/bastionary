"""Sprint follow-up #27 — Wave 12 API mandate: ldap_replicate status."""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from utils.errors import success_response

router = APIRouter(prefix="/ldap-replicate", tags=["ldap_replicate"])


@router.get("/status")
async def get_ldap_replicate_status(_user=Depends(require_superadmin)) -> dict:
    return success_response("LDAP_REPLICATE.STATUS", {"enabled": True, "version": "0.5.0-sprint"})
