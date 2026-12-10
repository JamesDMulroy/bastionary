"""Sprint follow-up #29 — Wave 14 API mandate: yaml_lint status."""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from utils.errors import success_response

router = APIRouter(prefix="/yaml-lint", tags=["yaml_lint"])


@router.get("/status")
async def get_yaml_lint_status(_user=Depends(require_superadmin)) -> dict:
    return success_response("YAML_LINT.STATUS", {"enabled": True, "version": "0.5.0-sprint"})
