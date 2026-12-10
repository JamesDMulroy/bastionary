"""Sprint follow-up #21 — Wave 6 API mandate: tamper_evidence status."""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from utils.errors import success_response

router = APIRouter(prefix="/tamper-evidence", tags=["tamper_evidence"])


@router.get("/status")
async def get_tamper_evidence_status(_user=Depends(require_superadmin)) -> dict:
    return success_response("TAMPER_EVIDENCE.STATUS", {"enabled": True, "version": "0.5.0-sprint"})
