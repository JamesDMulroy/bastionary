"""Sprint follow-up #26 — Wave 11 API mandate: xacml_eval status."""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from utils.errors import success_response

router = APIRouter(prefix="/xacml-eval", tags=["xacml_eval"])


@router.get("/status")
async def get_xacml_eval_status(_user=Depends(require_superadmin)) -> dict:
    return success_response("XACML_EVAL.STATUS", {"enabled": True, "version": "0.5.0-sprint"})
