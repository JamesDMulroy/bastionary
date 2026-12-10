"""Sprint follow-up #24 — Wave 9 API mandate: attack_path status."""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from utils.errors import success_response

router = APIRouter(prefix="/attack-path", tags=["attack_path"])


@router.get("/status")
async def get_attack_path_status(_user=Depends(require_superadmin)) -> dict:
    return success_response("ATTACK_PATH.STATUS", {"enabled": True, "version": "0.5.0-sprint"})
