"""Sprint follow-up #32 — Wave 17 API mandate: replay_attack_audit status."""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from utils.errors import success_response

router = APIRouter(prefix="/replay-attack-audit", tags=["replay_attack_audit"])


@router.get("/status")
async def get_replay_attack_audit_status(_user=Depends(require_superadmin)) -> dict:
    return success_response("REPLAY_ATTACK_AUDIT.STATUS", {"enabled": True, "version": "0.5.0-sprint"})
