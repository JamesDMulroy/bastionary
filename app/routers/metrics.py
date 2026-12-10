from fastapi import APIRouter, Depends, HTTPException
from starlette.responses import PlainTextResponse
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession
from database import get_db
from middleware.auth import require_superadmin
from models.user import User
from utils.errors import success_response
from services.prometheus_metrics import format_prometheus
from sqlalchemy.exc import SQLAlchemyError

router = APIRouter(
    prefix="",
    tags=["monitoring"]
)

@router.get("/metrics", response_class=PlainTextResponse, summary="Prometheus metrics")
async def get_metrics(
    db: AsyncSession = Depends(get_db),
    admin: User = Depends(require_superadmin),
):
    try:
        metrics = format_prometheus()
        return PlainTextResponse(content=metrics)
    except Exception:
        raise HTTPException(status_code=500, detail="metrics collection error")

@router.get("/health/live", summary="Check if the service is alive")
async def health_live():
    return success_response("HEALTH.LIVE", {"status": "alive"})

@router.get("/health/ready", summary="Check if the service is ready")
async def health_ready(db: AsyncSession = Depends(get_db)):
    try:
        # Perform a simple query to check if the database is ready
        await db.execute(text("SELECT 1"))
        return success_response("HEALTH.READY", {"status": "ready"})
    except SQLAlchemyError:
        raise HTTPException(status_code=500, detail="database unavailable")
