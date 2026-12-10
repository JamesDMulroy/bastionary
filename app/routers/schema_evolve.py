"""Sprint follow-up #21 — Wave 6 API mandate: schema_evolve status."""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from utils.errors import success_response

router = APIRouter(prefix="/schema-evolve", tags=["schema_evolve"])


@router.get("/status")
async def get_schema_evolve_status(_user=Depends(require_superadmin)) -> dict:
    return success_response("SCHEMA_EVOLVE.STATUS", {"enabled": True, "version": "0.5.0-sprint"})
