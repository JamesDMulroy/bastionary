"""Session creation guard shared by authentication entry points."""

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from models.user import User
from utils.errors import AuthError


# covers: BAS-032
async def lock_active_user(db: AsyncSession, user_id: str) -> None:
    """Lock the user row and reject session creation for a disabled account."""
    result = await db.execute(
        select(User.is_active).where(User.id == user_id).with_for_update()
    )
    if result.scalar_one_or_none() is not True:
        raise AuthError("Account disabled")
