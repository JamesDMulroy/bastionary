"""Sprint follow-up #24 — Wave 9 API mandate: dlp_classifier status."""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from utils.errors import success_response

router = APIRouter(prefix="/dlp-classifier", tags=["dlp_classifier"])


@router.get("/status")
async def get_dlp_classifier_status(_user=Depends(require_superadmin)) -> dict:
    return success_response("DLP_CLASSIFIER.STATUS", {"enabled": True, "version": "0.5.0-sprint"})
