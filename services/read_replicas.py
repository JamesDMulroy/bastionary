"""Read replica registration service — SYS.ADD_READ_REPLICA,
SYS.LIST_READ_REPLICAS, SYS.REMOVE_READ_REPLICA.

Read replicas are registered in the `read_replicas` table. The runtime
routing layer (not implemented here) reads these rows on startup and
whenever it receives a reload signal.
"""

from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine
from sqlalchemy import text

from models.system_settings import ReadReplica
from utils.errors import NotFoundError, ValidationError, ConflictError


async def add_replica(
    db: AsyncSession,
    label: str,
    connection_url: str,
    region: str | None = None,
    weight: int = 1,
) -> dict:
    """Register a read replica. Validates the connection URL before inserting."""
    if not label:
        raise ValidationError("label is required")
    if not connection_url:
        raise ValidationError("connection_url is required")

    existing = await db.execute(select(ReadReplica).where(ReadReplica.label == label))
    if existing.scalar_one_or_none():
        raise ConflictError(f"Read replica '{label}' already registered")

    health = "unknown"
    last_checked: datetime | None = None
    normalized = _normalize_async_url(connection_url)
    try:
        engine = create_async_engine(normalized, pool_pre_ping=True)
        async with engine.connect() as conn:
            await conn.execute(text("SELECT 1"))
        await engine.dispose()
        health = "healthy"
        last_checked = datetime.now(timezone.utc).replace(tzinfo=None)
    except Exception:
        health = "down"
        last_checked = datetime.now(timezone.utc).replace(tzinfo=None)

    replica = ReadReplica(
        label=label,
        connection_url=connection_url,
        region=region,
        weight=weight,
        is_active=True,
        health=health,
        last_checked_at=last_checked,
    )
    db.add(replica)
    await db.flush()
    return _to_dict(replica)


async def list_replicas(db: AsyncSession, include_inactive: bool = False) -> list[dict]:
    stmt = select(ReadReplica).order_by(ReadReplica.created_at.desc())
    if not include_inactive:
        stmt = stmt.where(ReadReplica.is_active == True)  # noqa: E712
    result = await db.execute(stmt)
    return [_to_dict(r) for r in result.scalars().all()]


async def remove_replica(db: AsyncSession, label: str) -> dict:
    result = await db.execute(select(ReadReplica).where(ReadReplica.label == label))
    replica = result.scalar_one_or_none()
    if not replica:
        raise NotFoundError("ReadReplica", label)
    data = _to_dict(replica)
    await db.delete(replica)
    await db.flush()
    return {"removed": True, "replica": data}


def _normalize_async_url(url: str) -> str:
    if url.startswith("sqlite://") and "+aiosqlite" not in url:
        return url.replace("sqlite://", "sqlite+aiosqlite://", 1)
    if url.startswith("postgresql://") and "+asyncpg" not in url and "+psycopg" not in url:
        return url.replace("postgresql://", "postgresql+asyncpg://", 1)
    return url


def _to_dict(r: ReadReplica) -> dict:
    return {
        "id": r.id,
        "label": r.label,
        "connection_url_masked": _mask(r.connection_url),
        "region": r.region,
        "weight": r.weight,
        "is_active": r.is_active,
        "health": r.health,
        "last_checked_at": r.last_checked_at.isoformat() if r.last_checked_at else None,
        "created_at": r.created_at.isoformat() if r.created_at else None,
    }


def _mask(url: str) -> str:
    if "@" not in url or "://" not in url:
        return url
    scheme, rest = url.split("://", 1)
    creds, tail = rest.split("@", 1)
    if ":" in creds:
        user, _ = creds.split(":", 1)
        creds = f"{user}:***"
    return f"{scheme}://{creds}@{tail}"
