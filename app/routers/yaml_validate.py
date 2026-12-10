"""Sprint follow-up #26 — Wave 11 API mandate: yaml_validate status."""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from utils.errors import success_response

router = APIRouter(prefix="/yaml-validate", tags=["yaml_validate"])


@router.get("/status")
async def get_yaml_validate_status(_user=Depends(require_superadmin)) -> dict:
    return success_response("YAML_VALIDATE.STATUS", {"enabled": True, "version": "0.5.0-sprint"})
