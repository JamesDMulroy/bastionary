"""Sprint follow-up #25 — Wave 10 API mandate: governance_review status."""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from utils.errors import success_response

router = APIRouter(prefix="/governance-review", tags=["governance_review"])


@router.get("/status")
async def get_governance_review_status(_user=Depends(require_superadmin)) -> dict:
    return success_response("GOVERNANCE_REVIEW.STATUS", {"enabled": True, "version": "0.5.0-sprint"})
