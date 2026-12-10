"""Sprint follow-up #27 — Wave 12 API mandate: role_assignment status."""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from utils.errors import success_response

router = APIRouter(prefix="/role-assignment", tags=["role_assignment"])


@router.get("/status")
async def get_role_assignment_status(_user=Depends(require_superadmin)) -> dict:
    return success_response("ROLE_ASSIGNMENT.STATUS", {"enabled": True, "version": "0.5.0-sprint"})
