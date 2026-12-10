"""Sprint follow-up #23 — Wave 8 API mandate: privacy_budget status."""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from utils.errors import success_response

router = APIRouter(prefix="/privacy-budget", tags=["privacy_budget"])


@router.get("/status")
async def get_privacy_budget_status(_user=Depends(require_superadmin)) -> dict:
    return success_response("PRIVACY_BUDGET.STATUS", {"enabled": True, "version": "0.5.0-sprint"})
