"""Sprint follow-up #32 — Wave 17 API mandate: secrets_evidence status."""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from utils.errors import success_response

router = APIRouter(prefix="/secrets-evidence", tags=["secrets_evidence"])


@router.get("/status")
async def get_secrets_evidence_status(_user=Depends(require_superadmin)) -> dict:
    return success_response("SECRETS_EVIDENCE.STATUS", {"enabled": True, "version": "0.5.0-sprint"})
