"""DB-backed, in-process-cached runtime configuration overrides.

Values live in the ``runtime_config`` table so they persist across restarts and
are shared by every gunicorn worker (each worker warms its own ``_cache`` at
startup via :func:`warm_cache`). ``get_cached`` is a synchronous fast-path used
by hot code (e.g. provider routers) that must not perform a DB round-trip.
"""

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from models.runtime_config import RuntimeConfig

_cache: dict[str, str | None] = {}


async def set_config_value(db: AsyncSession, key: str, value: str | None) -> None:
    result = await db.execute(select(RuntimeConfig).where(RuntimeConfig.key == key))
    row = result.scalar_one_or_none()
    if row:
        row.value = value
    else:
        row = RuntimeConfig(key=key, value=value)
        db.add(row)
    await db.flush()
    _cache[key] = value


async def get_config_value(db: AsyncSession, key: str, default: str | None = None) -> str | None:
    result = await db.execute(select(RuntimeConfig).where(RuntimeConfig.key == key))
    row = result.scalar_one_or_none()
    if row:
        _cache[key] = row.value
        return row.value
    return default


def get_cached(key: str, default: str | None = None) -> str | None:
    return _cache.get(key, default)


async def warm_cache(db: AsyncSession) -> None:
    result = await db.execute(select(RuntimeConfig))
    for row in result.scalars().all():
        _cache[row.key] = row.value
