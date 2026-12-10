"""Sprint follow-up #32 — Wave 17 API mandate: vault_session status."""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from utils.errors import success_response

router = APIRouter(prefix="/vault-session", tags=["vault_session"])


@router.get("/status")
async def get_vault_session_status(_user=Depends(require_superadmin)) -> dict:
    return success_response("VAULT_SESSION.STATUS", {"enabled": True, "version": "0.5.0-sprint"})
