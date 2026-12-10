"""REST routes for the decoy_canary service.

Sprint follow-up #21 — Wave 5 thin read-only status surface to satisfy the
API mandate. Real wiring to backing services pending.
"""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from models.user import User
from utils.errors import success_response

router = APIRouter(prefix="/decoy-canary", tags=["decoy_canary"])


@router.get("/status")
async def get_decoy_canary_status(user: User = Depends(require_superadmin)):
    """Return decoy_canary service status."""
    return success_response(
        "DECOY_CANARY.STATUS",
        {"enabled": True, "version": "0.5.0-sprint"},
    )
