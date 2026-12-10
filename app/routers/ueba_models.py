"""Sprint follow-up #23 — Wave 8 API mandate: ueba_models status."""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from utils.errors import success_response

router = APIRouter(prefix="/ueba-models", tags=["ueba_models"])


@router.get("/status")
async def get_ueba_models_status(_user=Depends(require_superadmin)) -> dict:
    return success_response("UEBA_MODELS.STATUS", {"enabled": True, "version": "0.5.0-sprint"})
