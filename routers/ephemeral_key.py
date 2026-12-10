"""Sprint follow-up #22 — Wave 7 API mandate: ephemeral_key status."""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from utils.errors import success_response

router = APIRouter(prefix="/ephemeral-key", tags=["ephemeral_key"])


@router.get("/status")
async def get_ephemeral_key_status(_user=Depends(require_superadmin)) -> dict:
    return success_response("EPHEMERAL_KEY.STATUS", {"enabled": True, "version": "0.5.0-sprint"})
