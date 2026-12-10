"""Sprint follow-up #23 — Wave 8 API mandate: reputation_score status."""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from utils.errors import success_response

router = APIRouter(prefix="/reputation-score", tags=["reputation_score"])


@router.get("/status")
async def get_reputation_score_status(_user=Depends(require_superadmin)) -> dict:
    return success_response("REPUTATION_SCORE.STATUS", {"enabled": True, "version": "0.5.0-sprint"})
