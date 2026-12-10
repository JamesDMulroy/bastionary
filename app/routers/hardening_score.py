"""REST routes for the hardening_score service.

Sprint follow-up #21 — Wave 5 thin read-only status surface to satisfy the
API mandate. Real wiring to backing services pending.
"""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from models.user import User
from utils.errors import success_response

router = APIRouter(prefix="/hardening-score", tags=["hardening_score"])


@router.get("/status")
async def get_hardening_score_status(user: User = Depends(require_superadmin)):
    """Return hardening_score service status."""
    return success_response(
        "HARDENING_SCORE.STATUS",
        {"enabled": True, "version": "0.5.0-sprint"},
    )
