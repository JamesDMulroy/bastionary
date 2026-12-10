"""REST routes for the edge_throttle service.

Sprint follow-up #21 — Wave 5 thin read-only status surface to satisfy the
API mandate. Real wiring to backing services pending.
"""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from models.user import User
from utils.errors import success_response

router = APIRouter(prefix="/edge-throttle", tags=["edge_throttle"])


@router.get("/status")
async def get_edge_throttle_status(user: User = Depends(require_superadmin)):
    """Return edge_throttle service status."""
    return success_response(
        "EDGE_THROTTLE.STATUS",
        {"enabled": True, "version": "0.5.0-sprint"},
    )
