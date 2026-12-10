"""REST routes for the bot detection service.

Read-only status surface exposing whether scoring is enabled and recent
detection counters. Backed by `services.bot_detection`.
"""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from models.user import User
from routers._service_status import build_service_status_payload
from utils.errors import success_response

router = APIRouter(prefix="/bot-detection", tags=["bot_detection"])


@router.get("/status")
async def get_bot_detection_status(user: User = Depends(require_superadmin)):
    """Return bot detection service health + coarse counters."""
    return success_response(
        "BOT_DETECTION.STATUS",
        await build_service_status_payload("bot_detection"),
    )
