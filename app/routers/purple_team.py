"""Sprint follow-up #23 — Wave 8 API mandate: purple_team status."""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from utils.errors import success_response

router = APIRouter(prefix="/purple-team", tags=["purple_team"])


@router.get("/status")
async def get_purple_team_status(_user=Depends(require_superadmin)) -> dict:
    return success_response("PURPLE_TEAM.STATUS", {"enabled": True, "version": "0.5.0-sprint"})
