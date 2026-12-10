"""Sprint follow-up #22 — Wave 7 API mandate: claim_verifier status."""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from utils.errors import success_response

router = APIRouter(prefix="/claim-verifier", tags=["claim_verifier"])


@router.get("/status")
async def get_claim_verifier_status(_user=Depends(require_superadmin)) -> dict:
    return success_response("CLAIM_VERIFIER.STATUS", {"enabled": True, "version": "0.5.0-sprint"})
