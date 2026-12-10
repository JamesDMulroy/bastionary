from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.exc import IntegrityError

# UsedResetToken now lives in the models package so `import models` + create_all
# builds the table at startup. Importing it here (rather than redefining it)
# keeps a single Base.metadata registration. (Audit B5)
from models.used_reset_token import UsedResetToken

async def mark_reset_token_used(db: AsyncSession, jti: str, expires_epoch: float) -> bool:
    result = await db.execute(select(UsedResetToken).where(UsedResetToken.jti == jti))
    if result.scalar_one_or_none() is not None:
        return False
    try:
        async with db.begin_nested():
            db.add(UsedResetToken(jti=jti, expires_epoch=expires_epoch))
            await db.flush()
        return True
    except IntegrityError:
        return False

async def prune_expired_reset_tokens(db: AsyncSession, now_epoch: float) -> int:
    result = await db.execute(delete(UsedResetToken).where(UsedResetToken.expires_epoch < now_epoch))
    await db.flush()
    return result.rowcount or 0
