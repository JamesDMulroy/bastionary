"""User metadata — structured per-user custom data storage.

Mirrors Auth0's app_metadata/user_metadata pattern.
Stores arbitrary JSON per user, accessible via API.
"""

import json
import uuid
from datetime import datetime, timezone

from sqlalchemy import Column, String, DateTime, JSON, select
from sqlalchemy.ext.asyncio import AsyncSession

from database import Base


class UserMetadata(Base):
    __tablename__ = "user_metadata"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id = Column(String(36), nullable=False, index=True, unique=True)
    app_metadata = Column(JSON, default=dict)    # admin-writable, read-only for users
    user_metadata = Column(JSON, default=dict)    # user-writable
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc).replace(tzinfo=None))
    updated_at = Column(DateTime, default=lambda: datetime.now(timezone.utc).replace(tzinfo=None))


MAX_METADATA_SIZE = 16384  # 16KB per field


async def get_metadata(db: AsyncSession, user_id: str) -> dict:
    """Get all metadata for a user."""
    result = await db.execute(select(UserMetadata).where(UserMetadata.user_id == user_id))
    row = result.scalar_one_or_none()
    if not row:
        return {"app_metadata": {}, "user_metadata": {}}
    return {
        "app_metadata": row.app_metadata or {},
        "user_metadata": row.user_metadata or {},
    }


async def set_app_metadata(db: AsyncSession, user_id: str, metadata: dict) -> dict:
    """Set app_metadata (admin-only). Replaces entirely."""
    _validate_size(metadata)
    row = await _get_or_create(db, user_id)
    row.app_metadata = metadata
    row.updated_at = datetime.now(timezone.utc).replace(tzinfo=None)
    await db.flush()
    return {"app_metadata": metadata}


async def merge_app_metadata(db: AsyncSession, user_id: str, metadata: dict) -> dict:
    """Merge into existing app_metadata (shallow)."""
    _validate_size(metadata)
    row = await _get_or_create(db, user_id)
    existing = row.app_metadata or {}
    existing.update(metadata)
    _validate_size(existing)
    row.app_metadata = existing
    row.updated_at = datetime.now(timezone.utc).replace(tzinfo=None)
    await db.flush()
    return {"app_metadata": existing}


async def set_user_metadata(db: AsyncSession, user_id: str, metadata: dict) -> dict:
    """Set user_metadata (user-writable). Replaces entirely."""
    _validate_size(metadata)
    row = await _get_or_create(db, user_id)
    row.user_metadata = metadata
    row.updated_at = datetime.now(timezone.utc).replace(tzinfo=None)
    await db.flush()
    return {"user_metadata": metadata}


async def merge_user_metadata(db: AsyncSession, user_id: str, metadata: dict) -> dict:
    """Merge into existing user_metadata (shallow)."""
    _validate_size(metadata)
    row = await _get_or_create(db, user_id)
    existing = row.user_metadata or {}
    existing.update(metadata)
    _validate_size(existing)
    row.user_metadata = existing
    row.updated_at = datetime.now(timezone.utc).replace(tzinfo=None)
    await db.flush()
    return {"user_metadata": existing}


async def delete_metadata(db: AsyncSession, user_id: str) -> bool:
    """Delete all metadata for a user."""
    result = await db.execute(select(UserMetadata).where(UserMetadata.user_id == user_id))
    row = result.scalar_one_or_none()
    if not row:
        return False
    await db.delete(row)
    await db.flush()
    return True


async def _get_or_create(db: AsyncSession, user_id: str) -> UserMetadata:
    result = await db.execute(select(UserMetadata).where(UserMetadata.user_id == user_id))
    row = result.scalar_one_or_none()
    if not row:
        row = UserMetadata(user_id=user_id)
        db.add(row)
        await db.flush()
        await db.refresh(row)
    return row


def _validate_size(metadata: dict) -> None:
    if not isinstance(metadata, dict):
        raise ValueError("Metadata must be a JSON object")
    serialized = json.dumps(metadata, default=str)
    if len(serialized) > MAX_METADATA_SIZE:
        raise ValueError(f"Metadata exceeds max size ({MAX_METADATA_SIZE} bytes)")
