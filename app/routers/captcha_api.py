"""REST routes for the CAPTCHA service.

Sprint follow-up #18 — thin read-only status surface backed by
`services.captcha` (login/signup CAPTCHA challenge issuance + verify).
"""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from models.user import User
from routers._service_status import build_service_status_payload
from utils.errors import success_response

router = APIRouter(prefix="/captcha-service", tags=["captcha_service"])


@router.get("/status")
async def get_captcha_status(user: User = Depends(require_superadmin)):
    """Return CAPTCHA service status."""
    return success_response(
        "CAPTCHA_SERVICE.STATUS",
        await build_service_status_payload("captcha"),
    )
