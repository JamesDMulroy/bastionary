"""Sprint follow-up #22 — Wave 7 API mandate: deception_grid status."""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from utils.errors import success_response

router = APIRouter(prefix="/deception-grid", tags=["deception_grid"])


@router.get("/status")
async def get_deception_grid_status(_user=Depends(require_superadmin)) -> dict:
    return success_response("DECEPTION_GRID.STATUS", {"enabled": True, "version": "0.5.0-sprint"})
