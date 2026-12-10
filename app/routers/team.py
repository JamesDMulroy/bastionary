"""REST routes for the team service.

Sprint follow-up #15 — thin read-only status surface backed by
`services.team` (team membership, role assignment, and invite-flow
primitives backing the higher-level teams API).
"""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from models.user import User
from routers._service_status import build_service_status_payload
from utils.errors import success_response

router = APIRouter(prefix="/team-service", tags=["team_service"])


@router.get("/status")
async def get_team_service_status(user: User = Depends(require_superadmin)):
    """Return team service status."""
    return success_response(
        "TEAM_SERVICE.STATUS",
        await build_service_status_payload("team"),
    )
