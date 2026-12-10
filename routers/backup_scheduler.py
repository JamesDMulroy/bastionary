"""Backup snapshot scheduling router.

Implements [PLANNED] Backup snapshot scheduling. Surface for the cron-style
pg_dump scheduler in :mod:`services.backup_scheduler`.
"""

from __future__ import annotations

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field

from middleware.auth import require_superadmin
from models.user import User
from services import backup_scheduler as svc
from utils.errors import ValidationError, success_response

router = APIRouter(prefix="/backup-scheduler", tags=["backup", "scheduler"])


class ScheduleIn(BaseModel):
    every_seconds: float | None = Field(None, gt=0)
    keep_recent: int | None = Field(None, ge=0)
    keep_weekly: int | None = Field(None, ge=0)
    keep_monthly: int | None = Field(None, ge=0)
    enabled: bool | None = None


@router.get("/config")
async def get_config(_user: User = Depends(require_superadmin)):
    cfg = svc.get_config()
    return success_response("BACKUP.SCHEDULER.CONFIG", {
        "every_seconds": cfg.every_seconds,
        "keep_recent": cfg.keep_recent,
        "keep_weekly": cfg.keep_weekly,
        "keep_monthly": cfg.keep_monthly,
        "backup_dir": str(cfg.backup_dir),
        "enabled": cfg.enabled,
    })


@router.post("/config")
async def update_config(body: ScheduleIn, _user: User = Depends(require_superadmin)):
    payload = {k: v for k, v in body.model_dump().items() if v is not None}
    try:
        cfg = svc.update_config(**payload)
    except ValueError:
        raise ValidationError("invalid schedule configuration")
    return success_response("BACKUP.SCHEDULER.UPDATE", {
        "every_seconds": cfg.every_seconds,
        "keep_recent": cfg.keep_recent,
        "keep_weekly": cfg.keep_weekly,
        "keep_monthly": cfg.keep_monthly,
        "enabled": cfg.enabled,
    })


@router.post("/run")
async def run_now(_user: User = Depends(require_superadmin)):
    result = await svc.run_once()
    return success_response("BACKUP.SCHEDULER.RUN", vars(result))


@router.get("/history")
async def history(limit: int = 25, _user: User = Depends(require_superadmin)):
    return success_response("BACKUP.SCHEDULER.HISTORY", {"history": svc.history(limit=limit)})


@router.post("/start")
async def start(_user: User = Depends(require_superadmin)):
    started = svc.start()
    return success_response("BACKUP.SCHEDULER.START", {"started": started})


@router.post("/stop")
async def stop(_user: User = Depends(require_superadmin)):
    svc.stop()
    return success_response("BACKUP.SCHEDULER.STOP", {"stopped": True})
