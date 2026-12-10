"""Sprint follow-up #29 — Wave 14 API mandate: vault_versioning status."""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from utils.errors import success_response

router = APIRouter(prefix="/vault-versioning", tags=["vault_versioning"])


@router.get("/status")
async def get_vault_versioning_status(_user=Depends(require_superadmin)) -> dict:
    return success_response("VAULT_VERSIONING.STATUS", {"enabled": True, "version": "0.5.0-sprint"})
