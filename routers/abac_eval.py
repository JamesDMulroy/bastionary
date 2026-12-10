"""Sprint follow-up #28 — Wave 13 API mandate: abac_eval status."""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from utils.errors import success_response

router = APIRouter(prefix="/abac-eval", tags=["abac_eval"])


@router.get("/status")
async def get_abac_eval_status(_user=Depends(require_superadmin)) -> dict:
    return success_response("ABAC_EVAL.STATUS", {"enabled": True, "version": "0.5.0-sprint"})
