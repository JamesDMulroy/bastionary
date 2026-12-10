"""REST routes for the structured (JSON) logging subsystem.

Read-only status surface reporting whether the JSON formatter has been
installed on the root logger and the configured log level. Backed by
`services.structured_logging`.
"""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from models.user import User
from routers._service_status import build_service_status_payload
from utils.errors import success_response

router = APIRouter(prefix="/structured-logging", tags=["structured_logging"])


@router.get("/status")
async def get_structured_logging_status(user: User = Depends(require_superadmin)):
    """Return structured logging health: configured flag + level."""
    return success_response(
        "STRUCTURED_LOGGING.STATUS",
        await build_service_status_payload("structured_logging"),
    )
