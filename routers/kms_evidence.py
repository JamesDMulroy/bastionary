"""Sprint follow-up #33 — Wave 18 API mandate: kms_evidence status."""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from utils.errors import success_response

router = APIRouter(prefix="/kms-evidence", tags=["kms_evidence"])


@router.get("/status")
async def get_kms_evidence_status(_user=Depends(require_superadmin)) -> dict:
    return success_response("KMS_EVIDENCE.STATUS", {"enabled": True, "version": "0.5.0-sprint"})
