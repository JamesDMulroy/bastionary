"""REST routes for the policy engine service.

Sprint follow-up #10 — thin read-only status surface backed by
`services.policy_engine` (OPA-style JSON rule evaluation with
allow/deny effects and priority-based conflict resolution).
"""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from models.user import User
from routers._service_status import build_service_status_payload
from utils.errors import success_response

router = APIRouter(prefix="/policy-engine", tags=["policy_engine"])


@router.get("/status")
async def get_policy_engine_status(user: User = Depends(require_superadmin)):
    """Return policy engine service status."""
    return success_response(
        "POLICY_ENGINE.STATUS",
        await build_service_status_payload("policy_engine"),
    )
