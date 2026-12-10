"""Sprint follow-up #23 — Wave 8 API mandate: sandbox_eval status."""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from utils.errors import success_response

router = APIRouter(prefix="/sandbox-eval", tags=["sandbox_eval"])


@router.get("/status")
async def get_sandbox_eval_status(_user=Depends(require_superadmin)) -> dict:
    return success_response("SANDBOX_EVAL.STATUS", {"enabled": True, "version": "0.5.0-sprint"})
