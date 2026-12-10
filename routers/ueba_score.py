"""Sprint follow-up #31 — Wave 16 API mandate: ueba_score status."""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from utils.errors import success_response

router = APIRouter(prefix="/ueba-score", tags=["ueba_score"])


@router.get("/status")
async def get_ueba_score_status(_user=Depends(require_superadmin)) -> dict:
    return success_response("UEBA_SCORE.STATUS", {"enabled": True, "version": "0.5.0-sprint"})
