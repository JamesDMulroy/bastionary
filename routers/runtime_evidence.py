"""Sprint follow-up #33 — Wave 18 API mandate: runtime_evidence status."""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from utils.errors import success_response

router = APIRouter(prefix="/runtime-evidence", tags=["runtime_evidence"])


@router.get("/status")
async def get_runtime_evidence_status(_user=Depends(require_superadmin)) -> dict:
    return success_response("RUNTIME_EVIDENCE.STATUS", {"enabled": True, "version": "0.5.0-sprint"})
