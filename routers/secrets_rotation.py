"""Sprint follow-up #29 — Wave 14 API mandate: secrets_rotation status."""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from utils.errors import success_response

router = APIRouter(prefix="/secrets-rotation", tags=["secrets_rotation"])


@router.get("/status")
async def get_secrets_rotation_status(_user=Depends(require_superadmin)) -> dict:
    return success_response("SECRETS_ROTATION.STATUS", {"enabled": True, "version": "0.5.0-sprint"})
