"""Sprint follow-up #32 — Wave 17 API mandate: x509_chain_audit status."""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from utils.errors import success_response

router = APIRouter(prefix="/x509-chain-audit", tags=["x509_chain_audit"])


@router.get("/status")
async def get_x509_chain_audit_status(_user=Depends(require_superadmin)) -> dict:
    return success_response("X509_CHAIN_AUDIT.STATUS", {"enabled": True, "version": "0.5.0-sprint"})
