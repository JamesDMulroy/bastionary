"""REST routes for the no-code auth flow engine.

Read-only status surface for the flow DAG evaluator. Reports whether
the engine is loaded and which node types are recognised in this
build. Backed by `services.flow_engine`.
"""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from models.user import User
from routers._service_status import build_service_status_payload
from utils.errors import success_response

router = APIRouter(prefix="/flow-engine", tags=["flow_engine"])


@router.get("/status")
async def get_flow_engine_status(user: User = Depends(require_superadmin)):
    """Return flow engine health: loaded flag + supported node types."""
    return success_response(
        "FLOW_ENGINE.STATUS",
        await build_service_status_payload("flow_engine"),
    )
