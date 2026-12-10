"""REST routes for the breach_drill service.

Sprint follow-up #21 — Wave 5 thin read-only status surface to satisfy the
API mandate. Real wiring to backing services pending.
"""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from models.user import User
from utils.errors import success_response

router = APIRouter(prefix="/breach-drill", tags=["breach_drill"])


@router.get("/status")
async def get_breach_drill_status(user: User = Depends(require_superadmin)):
    """Return breach_drill service status."""
    return success_response(
        "BREACH_DRILL.STATUS",
        {"enabled": True, "version": "0.5.0-sprint"},
    )
