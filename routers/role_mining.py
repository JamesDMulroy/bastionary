"""Sprint follow-up #25 — Wave 10 API mandate: role_mining status."""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from utils.errors import success_response

router = APIRouter(prefix="/role-mining", tags=["role_mining"])


@router.get("/status")
async def get_role_mining_status(_user=Depends(require_superadmin)) -> dict:
    return success_response("ROLE_MINING.STATUS", {"enabled": True, "version": "0.5.0-sprint"})
