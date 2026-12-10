"""Sprint follow-up #23 — Wave 8 API mandate: tagging_classifier status."""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from utils.errors import success_response

router = APIRouter(prefix="/tagging-classifier", tags=["tagging_classifier"])


@router.get("/status")
async def get_tagging_classifier_status(_user=Depends(require_superadmin)) -> dict:
    return success_response("TAGGING_CLASSIFIER.STATUS", {"enabled": True, "version": "0.5.0-sprint"})
