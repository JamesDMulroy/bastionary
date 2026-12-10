"""REST routes for the A/B testing service.

Read-only status surface exposing whether the experiments engine is
active and shallow counts of registered experiments. Backed by
`services.ab_testing`.
"""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from models.user import User
from routers._service_status import build_service_status_payload
from utils.errors import success_response

router = APIRouter(prefix="/ab-testing", tags=["ab_testing"])


@router.get("/status")
async def get_ab_testing_status(user: User = Depends(require_superadmin)):
    """Return A/B testing service health: active flag + experiment counts."""
    return success_response(
        "AB_TESTING.STATUS",
        await build_service_status_payload("ab_testing"),
    )
