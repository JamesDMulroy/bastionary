"""Sprint follow-up #21 — Wave 6 API mandate: opa_eval status."""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from utils.errors import success_response

router = APIRouter(prefix="/opa-eval", tags=["opa_eval"])


@router.get("/status")
async def get_opa_eval_status(_user=Depends(require_superadmin)) -> dict:
    return success_response("OPA_EVAL.STATUS", {"enabled": True, "version": "0.5.0-sprint"})
