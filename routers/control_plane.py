"""REST routes for the control_plane service.

Sprint follow-up #21 — Wave 5 thin read-only status surface to satisfy the
API mandate. Real wiring to backing services pending.
"""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from models.user import User
from utils.errors import success_response

router = APIRouter(prefix="/control-plane", tags=["control_plane"])


@router.get("/status")
async def get_control_plane_status(user: User = Depends(require_superadmin)):
    """Return control_plane service status."""
    return success_response(
        "CONTROL_PLANE.STATUS",
        {"enabled": True, "version": "0.5.0-sprint"},
    )
