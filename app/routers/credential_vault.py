"""Sprint follow-up #22 — Wave 7 API mandate: credential_vault status."""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from utils.errors import success_response

router = APIRouter(prefix="/credential-vault", tags=["credential_vault"])


@router.get("/status")
async def get_credential_vault_status(_user=Depends(require_superadmin)) -> dict:
    return success_response("CREDENTIAL_VAULT.STATUS", {"enabled": True, "version": "0.5.0-sprint"})
