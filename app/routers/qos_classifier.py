"""Sprint follow-up #30 — Wave 15 API mandate: qos_classifier status."""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from utils.errors import success_response

router = APIRouter(prefix="/qos-classifier", tags=["qos_classifier"])


@router.get("/status")
async def get_qos_classifier_status(_user=Depends(require_superadmin)) -> dict:
    return success_response("QOS_CLASSIFIER.STATUS", {"enabled": True, "version": "0.5.0-sprint"})
