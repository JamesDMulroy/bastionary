"""REST routes for the risk-scoring engine.

Read-only status surface exposing the composite risk-score band
configuration (low / medium / high / critical) used by risk_auth.
Backed by `services.risk_engine`.
"""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from models.user import User
from routers._service_status import build_service_status_payload
from utils.errors import success_response

router = APIRouter(prefix="/risk-engine", tags=["risk_engine"])


@router.get("/status")
async def get_risk_engine_status(user: User = Depends(require_superadmin)):
    """Return risk engine health: scorer ready + band thresholds."""
    return success_response(
        "RISK_ENGINE.STATUS",
        await build_service_status_payload("risk_engine"),
    )
