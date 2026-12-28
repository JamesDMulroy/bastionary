"""REST routes for the cluster_health service.

Real cluster health probe: Postgres replica lag (when on Postgres), disk
usage percent for the application volume, and basic process/uptime metrics.
Redis Sentinel checks are intentionally omitted — no redis client is
present in requirements.txt; that probe is reported as
``unavailable: dependency_missing`` rather than faked.
"""

from __future__ import annotations

import os
import shutil
import time
from typing import Any

from database import async_session
from fastapi import APIRouter, Depends
from middleware.auth import require_superadmin
from models.user import User
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from utils.errors import internal_message, success_response

from config import get_settings

router = APIRouter(prefix="/cluster-health", tags=["cluster_health"])

_BOOT_TS = time.time()


async def _check_postgres_replica_lag() -> dict[str, Any]:
    """Query pg_stat_replication for replica lag. Postgres-only."""
    settings = get_settings()
    url = settings.database_url or ""
    if "postgres" not in url:
        return {"backend": "sqlite", "checked": False, "reason": "not_postgres"}
    try:
        async with async_session() as db:
            # write_lag/flush_lag/replay_lag are intervals; cast to seconds.
            result = await db.execute(
                text(
                    "SELECT client_addr::text AS client, state, "
                    "EXTRACT(EPOCH FROM COALESCE(replay_lag, INTERVAL '0')) AS replay_lag_s "
                    "FROM pg_stat_replication"
                )
            )
            rows = [dict(r._mapping) for r in result]
        return {"backend": "postgres", "checked": True, "replicas": rows}
    except SQLAlchemyError as exc:
        internal_message("CLUSTER_HEALTH.REPLICATION", exc)
        return {"backend": "postgres", "checked": False, "error": "replication query failed"}


def _check_disk_usage(path: str = "/") -> dict[str, Any]:
    """Disk usage percent for the volume holding ``path``."""
    target = path
    if os.name == "nt":
        target = os.environ.get("SystemDrive", "C:") + os.sep
    try:
        usage = shutil.disk_usage(target)
        pct = (usage.used / usage.total) * 100.0 if usage.total else 0.0
        return {
            "path": target,
            "total_bytes": usage.total,
            "used_bytes": usage.used,
            "free_bytes": usage.free,
            "used_pct": round(pct, 2),
        }
    except OSError as exc:
        internal_message("CLUSTER_HEALTH.DISK", exc)
        return {"path": target, "error": "disk usage unavailable"}


def _check_redis_sentinel() -> dict[str, Any]:
    """Placeholder — no redis client in requirements; do NOT fake a value."""
    return {"checked": False, "reason": "dependency_missing", "dependency": "redis"}


@router.get("/status")
async def get_cluster_health_status(user: User = Depends(require_superadmin)):
    """Return concrete cluster health: replica lag, disk %, uptime."""
    pg = await _check_postgres_replica_lag()
    disk = _check_disk_usage()
    redis = _check_redis_sentinel()
    uptime_s = round(time.time() - _BOOT_TS, 1)

    healthy = (
        (pg.get("checked") or pg.get("backend") == "sqlite")
        and "error" not in disk
        and (disk.get("used_pct", 0) < 95.0)
    )

    return success_response(
        "CLUSTER_HEALTH.STATUS",
        {
            "enabled": True,
            "version": "0.5.1-cluster-health",
            "healthy": healthy,
            "uptime_seconds": uptime_s,
            "postgres_replication": pg,
            "disk": disk,
            "redis_sentinel": redis,
        },
    )
