"""Sprint follow-up #26 — Wave 11 API mandate: vault_audit status."""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from utils.errors import success_response

router = APIRouter(prefix="/vault-audit", tags=["vault_audit"])


@router.get("/status")
async def get_vault_audit_status(_user=Depends(require_superadmin)) -> dict:
    return success_response("VAULT_AUDIT.STATUS", {"enabled": True, "version": "0.5.0-sprint"})
