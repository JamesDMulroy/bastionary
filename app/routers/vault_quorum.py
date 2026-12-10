"""Sprint follow-up #31 — Wave 16 API mandate: vault_quorum status."""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from utils.errors import success_response

router = APIRouter(prefix="/vault-quorum", tags=["vault_quorum"])


@router.get("/status")
async def get_vault_quorum_status(_user=Depends(require_superadmin)) -> dict:
    return success_response("VAULT_QUORUM.STATUS", {"enabled": True, "version": "0.5.0-sprint"})
