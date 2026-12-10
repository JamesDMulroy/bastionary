import time
from fastapi import APIRouter
from sqlalchemy import text
from database import async_session

router = APIRouter(tags=["health"])
_start_time = time.time()


@router.get("/health")
async def health_check():
    db_connected = False
    try:
        async with async_session() as db:
            await db.execute(text("SELECT 1"))
            db_connected = True
    except Exception:
        pass
    uptime = round(time.time() - _start_time, 1)
    return {
        "status": "ok" if db_connected else "degraded",
        "uptime_seconds": uptime,
        "db_connected": db_connected,
    }
