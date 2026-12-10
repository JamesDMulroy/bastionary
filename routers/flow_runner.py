"""REST routes for the flow runner service.

Read-only status surface exposing whether the flow execution runner
(distinct from the flow engine definition layer) is active. Backed by
`services.flow_runner`.
"""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from models.user import User
from routers._service_status import build_service_status_payload
from utils.errors import success_response

router = APIRouter(prefix="/flow-runner", tags=["flow_runner"])


@router.get("/status")
async def get_flow_runner_status(user: User = Depends(require_superadmin)):
    """Return flow runner service health: active flag + counters."""
    return success_response(
        "FLOW_RUNNER.STATUS",
        await build_service_status_payload("flow_runner"),
    )
