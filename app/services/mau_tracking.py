"""Monthly Active User (MAU) tracking and quota enforcement."""
from datetime import datetime, timezone
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, distinct, and_
from models.audit import AuditLog

QUOTAS: dict[str, int | None] = {
    "starter": 10_000,
    "pro": 100_000,
    "enterprise": None,
}


def _month_start() -> datetime:
    """Return naive UTC datetime for the first second of the current month."""
    now = datetime.now(timezone.utc).replace(tzinfo=None)
    return now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)


async def get_mau(db: AsyncSession, app_id: str | None = None) -> int:
    """Count distinct authenticated users this calendar month."""
    since = _month_start()
    query = (
        select(func.count(distinct(AuditLog.user_id)))
        .where(
            and_(
                AuditLog.created_at >= since,
                AuditLog.user_id.is_not(None),
            )
        )
    )
    result = await db.execute(query)
    return result.scalar() or 0


async def check_mau_quota(db: AsyncSession, plan: str) -> dict:
    """Check whether current MAU is within plan quota."""
    current = await get_mau(db)
    quota = QUOTAS.get(plan)
    over = (current > quota) if quota is not None else False
    return {
        "plan": plan,
        "current_mau": current,
        "quota": quota,
        "over_quota": over,
        "month_start": _month_start().isoformat(),
    }
