"""Sprint follow-up #22 — Wave 7 API mandate: bot_classifier status."""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from utils.errors import success_response

router = APIRouter(prefix="/bot-classifier", tags=["bot_classifier"])


@router.get("/status")
async def get_bot_classifier_status(_user=Depends(require_superadmin)) -> dict:
    return success_response("BOT_CLASSIFIER.STATUS", {"enabled": True, "version": "0.5.0-sprint"})
