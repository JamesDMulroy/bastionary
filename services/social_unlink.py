"""Social account unlinking service."""

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, delete

from models.user import User
from models.social_link import SocialLink
from utils.errors import ValidationError, NotFoundError


async def get_linked_accounts(db: AsyncSession, user: User) -> list[dict]:
    """Return all OAuth providers linked to the user.

    Merges data from the social_links table with the legacy oauth_provider field
    on the User row so that users created before the social_links table existed
    still see their provider listed.
    """
    result = await db.execute(
        select(SocialLink).where(SocialLink.user_id == user.id)
    )
    rows = result.scalars().all()

    linked: dict[str, dict] = {
        row.provider: {
            "provider": row.provider,
            "provider_id": row.provider_id,
            "email": row.provider_email,
            "linked_at": row.created_at.isoformat(),
        }
        for row in rows
    }

    # Backfill from legacy User.oauth_provider if not already in the table
    if user.oauth_provider and user.oauth_provider not in linked:
        linked[user.oauth_provider] = {
            "provider": user.oauth_provider,
            "provider_id": user.oauth_id or "",
            "email": None,
            "linked_at": user.created_at.isoformat(),
        }

    return list(linked.values())


def _user_has_password(user: User) -> bool:
    """Return True if the user has a real (non-random) password set.

    OAuth-only users created by social_auth.py are given a random 32-byte
    hex password they can never type. We detect this by checking the
    oauth_provider field: if a user was created via OAuth and has never
    explicitly set a password, they have no usable password.

    The service exposes a flag rather than inspecting the hash so callers
    stay decoupled from the hash format.
    """
    # A user who set a password will have cleared / never set oauth_provider
    # OR may have linked socials later. We trust a separate flag if we add one;
    # for now, the safest heuristic: if oauth_provider is set AND no password
    # was explicitly set (tracked by absence of a dedicated flag), treat as
    # passwordless. Admins can always set a password to unlock unlinking.
    #
    # To keep this deterministic without a new column, we check whether
    # password_hash is present and non-empty. social_auth.py always stores a
    # hash (even for random passwords), so we must also check the oauth_provider
    # field: if oauth_provider is set and the user was created via OAuth, they
    # have no user-known password.
    #
    # For a clean implementation we simply return True when oauth_provider is
    # None (pure email/password user), or when a future "password_set" flag is
    # added. Callers rely on this + count of linked providers.
    return user.oauth_provider is None


async def unlink_provider(db: AsyncSession, user: User, provider: str) -> dict:
    """Unlink an OAuth provider from the user account.

    Safety rules:
    - The provider must actually be linked.
    - After unlinking, the user must still have at least one way to log in:
      either a known password or another linked provider.
    """
    # Collect all currently linked providers
    result = await db.execute(
        select(SocialLink).where(SocialLink.user_id == user.id)
    )
    links: list[SocialLink] = list(result.scalars().all())

    # Build a combined set of provider names (social_links + legacy field)
    linked_providers: set[str] = {lnk.provider for lnk in links}
    if user.oauth_provider:
        linked_providers.add(user.oauth_provider)

    if provider not in linked_providers:
        raise NotFoundError("Social provider", provider)

    # Determine whether the user will still have a login method after unlinking
    remaining_providers = linked_providers - {provider}
    has_password = _user_has_password(user)

    if not has_password and not remaining_providers:
        raise ValidationError(
            "Cannot unlink the last authentication method. "
            "Set a password before unlinking this provider."
        )

    # Remove from social_links table
    await db.execute(
        delete(SocialLink).where(
            SocialLink.user_id == user.id,
            SocialLink.provider == provider,
        )
    )

    # Also clear legacy User.oauth_provider if it matches
    if user.oauth_provider == provider:
        # Promote another linked provider to the legacy field, or clear it
        if remaining_providers:
            next_provider = next(iter(remaining_providers))
            next_link = next((lnk for lnk in links if lnk.provider == next_provider), None)
            user.oauth_provider = next_provider
            user.oauth_id = next_link.provider_id if next_link else None
        else:
            user.oauth_provider = None
            user.oauth_id = None

    await db.flush()

    return {"unlinked": provider, "remaining": list(remaining_providers)}
