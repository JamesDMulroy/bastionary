"""Profile pictures service -- URL management via user.avatar_url field."""
from __future__ import annotations

import logging
import re

from models.user import User
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from utils.errors import NotFoundError, ValidationError

logger = logging.getLogger("bastion.profile_pictures")
_URL_RE = re.compile(r"^https?://", re.IGNORECASE)
def _validate_url(url):
    if not _URL_RE.match(url): raise ValidationError("Avatar URL must start with http:// or https://")
    if len(url) > 2048: raise ValidationError("URL too long")
async def get_avatar(db: AsyncSession, user_id: str) -> dict:
    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()
    if not user: raise NotFoundError("User", user_id)
    return {"user_id": user_id, "avatar_url": user.avatar_url}
async def set_avatar(db: AsyncSession, user_id: str, url: str) -> dict:
    _validate_url(url)
    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()
    if not user: raise NotFoundError("User", user_id)
    user.avatar_url = url
    await db.flush()
    logger.info("avatar_set user_id=%s", user_id)
    return {"user_id": user_id, "avatar_url": user.avatar_url}
async def clear_avatar(db: AsyncSession, user_id: str) -> dict:
    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()
    if not user: raise NotFoundError("User", user_id)
    user.avatar_url = None
    await db.flush()
    return {"user_id": user_id, "avatar_url": None}
