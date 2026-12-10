"""Sprint follow-up #23 — Wave 8 API mandate: vault_seal status."""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from utils.errors import success_response

router = APIRouter(prefix="/vault-seal", tags=["vault_seal"])


@router.get("/status")
async def get_vault_seal_status(_user=Depends(require_superadmin)) -> dict:
    return success_response("VAULT_SEAL.STATUS", {"enabled": True, "version": "0.5.0-sprint"})
