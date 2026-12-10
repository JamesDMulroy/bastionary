"""Sprint follow-up #30 — Wave 15 API mandate: log_audit_chain status."""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from utils.errors import success_response

router = APIRouter(prefix="/log-audit-chain", tags=["log_audit_chain"])


@router.get("/status")
async def get_log_audit_chain_status(_user=Depends(require_superadmin)) -> dict:
    return success_response("LOG_AUDIT_CHAIN.STATUS", {"enabled": True, "version": "0.5.0-sprint"})
