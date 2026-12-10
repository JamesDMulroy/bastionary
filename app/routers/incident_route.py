"""REST routes for the incident_route service.

Sprint follow-up #21 — Wave 5 thin read-only status surface to satisfy the
API mandate. Real wiring to backing services pending.
"""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from models.user import User
from utils.errors import success_response

router = APIRouter(prefix="/incident-route", tags=["incident_route"])


@router.get("/status")
async def get_incident_route_status(user: User = Depends(require_superadmin)):
    """Return incident_route service status."""
    return success_response(
        "INCIDENT_ROUTE.STATUS",
        {"enabled": True, "version": "0.5.0-sprint"},
    )
