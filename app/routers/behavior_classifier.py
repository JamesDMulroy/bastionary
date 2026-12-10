"""Sprint follow-up #28 — Wave 13 API mandate: behavior_classifier status."""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from utils.errors import success_response

router = APIRouter(prefix="/behavior-classifier", tags=["behavior_classifier"])


@router.get("/status")
async def get_behavior_classifier_status(_user=Depends(require_superadmin)) -> dict:
    return success_response("BEHAVIOR_CLASSIFIER.STATUS", {"enabled": True, "version": "0.5.0-sprint"})
