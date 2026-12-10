"""Sprint follow-up #21 — Wave 6 API mandate: vault_proxy status."""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from utils.errors import success_response

router = APIRouter(prefix="/vault-proxy", tags=["vault_proxy"])


@router.get("/status")
async def get_vault_proxy_status(_user=Depends(require_superadmin)) -> dict:
    return success_response("VAULT_PROXY.STATUS", {"enabled": True, "version": "0.5.0-sprint"})
