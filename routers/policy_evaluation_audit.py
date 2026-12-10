"""Sprint follow-up #30 — Wave 15 API mandate: policy_evaluation_audit status."""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from utils.errors import success_response

router = APIRouter(prefix="/policy-evaluation-audit", tags=["policy_evaluation_audit"])


@router.get("/status")
async def get_policy_evaluation_audit_status(_user=Depends(require_superadmin)) -> dict:
    return success_response("POLICY_EVALUATION_AUDIT.STATUS", {"enabled": True, "version": "0.5.0-sprint"})
