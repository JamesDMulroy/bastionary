"""Sprint follow-up #23 — Wave 8 API mandate: ssh_proxy status."""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from utils.errors import success_response

router = APIRouter(prefix="/ssh-proxy", tags=["ssh_proxy"])


@router.get("/status")
async def get_ssh_proxy_status(_user=Depends(require_superadmin)) -> dict:
    return success_response("SSH_PROXY.STATUS", {"enabled": True, "version": "0.5.0-sprint"})
