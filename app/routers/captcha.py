"""REST routes for the CAPTCHA service.

Read-only surface that exposes which provider is enabled and the public
site key (NEVER the secret key). Backed by `services.captcha`.
"""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from models.user import User
from services import captcha as _captcha
from utils.errors import success_response

router = APIRouter(prefix="/captcha", tags=["captcha"])


@router.get("/config")
async def get_captcha_config(user: User = Depends(require_superadmin)):
    """Return enabled provider + site key. Secrets are never returned."""
    return success_response(
        "CAPTCHA.CONFIG.GET",
        {
            "enabled": _captcha.is_captcha_enabled(),
            "provider": _captcha.CAPTCHA_PROVIDER or "none",
            "site_key": _captcha.CAPTCHA_SITE_KEY or None,
            "min_score": _captcha.CAPTCHA_MIN_SCORE,
        },
    )
