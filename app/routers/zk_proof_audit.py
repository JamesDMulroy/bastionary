"""Sprint follow-up #29 — Wave 14 API mandate: zk_proof_audit status."""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from utils.errors import success_response

router = APIRouter(prefix="/zk-proof-audit", tags=["zk_proof_audit"])


@router.get("/status")
async def get_zk_proof_audit_status(_user=Depends(require_superadmin)) -> dict:
    return success_response("ZK_PROOF_AUDIT.STATUS", {"enabled": True, "version": "0.5.0-sprint"})
