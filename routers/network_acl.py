"""Sprint follow-up #26 — Wave 11 API mandate: network_acl status."""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from utils.errors import success_response

router = APIRouter(prefix="/network-acl", tags=["network_acl"])


@router.get("/status")
async def get_network_acl_status(_user=Depends(require_superadmin)) -> dict:
    return success_response("NETWORK_ACL.STATUS", {"enabled": True, "version": "0.5.0-sprint"})
