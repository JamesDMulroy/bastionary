"""Social account unlinking routes."""

import services.social_unlink as unlink_svc
from database import get_db
from fastapi import APIRouter, Depends
from middleware.auth import require_user
from models.user import User
from sqlalchemy.ext.asyncio import AsyncSession
from utils.errors import BastionError, error_response, success_response

router = APIRouter(prefix="/auth/social", tags=["auth", "social"])


@router.get("/linked")
async def list_linked_accounts(
    user: User = Depends(require_user),
    db: AsyncSession = Depends(get_db),
):
    """List all OAuth providers linked to the current user's account."""
    try:
        accounts = await unlink_svc.get_linked_accounts(db, user)
        return success_response("AUTH.SOCIAL_LINKED", {"accounts": accounts})
    except BastionError as e:
        return error_response("AUTH.SOCIAL_LINKED", e.code, e.message)


@router.delete("/linked/{provider}")
async def unlink_provider(
    provider: str,
    user: User = Depends(require_user),
    db: AsyncSession = Depends(get_db),
):
    """Unlink an OAuth provider from the current user's account.

    Fails with 422 if this would leave the user with no remaining login method.
    The user must either have a password set or have at least one other provider
    linked before this one can be removed.
    """
    try:
        result = await unlink_svc.unlink_provider(db, user, provider)
        return success_response("AUTH.SOCIAL_UNLINK", result)
    except BastionError as e:
        return error_response("AUTH.SOCIAL_UNLINK", e.code, e.message)
