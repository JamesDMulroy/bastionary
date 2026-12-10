"""Sprint follow-up #21 — Wave 6 API mandate: waf_rule status."""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from utils.errors import success_response

router = APIRouter(prefix="/waf-rule", tags=["waf_rule"])


@router.get("/status")
async def get_waf_rule_status(_user=Depends(require_superadmin)) -> dict:
    return success_response("WAF_RULE.STATUS", {"enabled": True, "version": "0.5.0-sprint"})
