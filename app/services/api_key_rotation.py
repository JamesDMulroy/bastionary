"""API key rotation — generate, rotate with grace period, list, revoke."""

from datetime import datetime, timedelta, timezone

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from models.app import App
from utils.security import generate_api_key
from utils.errors import NotFoundError


GRACE_HOURS = 24


async def create_key(db: AsyncSession, app_id: str) -> dict:
    """Generate a new API key for an app, replacing the stored hash."""
    app = (await db.execute(select(App).where(App.id == app_id))).scalar_one_or_none()
    if not app:
        raise NotFoundError(f"App {app_id} not found")
    full_key, prefix, key_hash = generate_api_key()
    app.api_key_hash = key_hash
    await db.flush()
    return {"key": full_key, "prefix": prefix, "app_id": app_id}


async def rotate_key(db: AsyncSession, app_id: str) -> dict:
    """Create a new key; old key stays valid for GRACE_HOURS then expires.

    Returns the new key and the grace-period deadline for the old key.
    """
    app = (await db.execute(select(App).where(App.id == app_id))).scalar_one_or_none()
    if not app:
        raise NotFoundError(f"App {app_id} not found")

    old_hash = app.api_key_hash
    full_key, prefix, new_hash = generate_api_key()
    grace_deadline = datetime.now(timezone.utc).replace(tzinfo=None) + timedelta(hours=GRACE_HOURS)

    # Store new key as primary; stash old hash + deadline in redirect_urls-adjacent field
    # We piggyback on the JSON column pattern already in the model.
    app.api_key_hash = new_hash
    # Persist grace info so auth middleware can check both keys during transition
    app.description = _append_grace(app.description, old_hash, grace_deadline)
    await db.flush()
    return {
        "key": full_key,
        "prefix": prefix,
        "app_id": app_id,
        "old_key_expires": grace_deadline.isoformat(),
    }


async def list_keys(db: AsyncSession, app_id: str) -> dict:
    """Return current key metadata (prefix of hash) and any grace-period key."""
    app = (await db.execute(select(App).where(App.id == app_id))).scalar_one_or_none()
    if not app:
        raise NotFoundError(f"App {app_id} not found")
    keys = []
    if app.api_key_hash:
        keys.append({"hash_prefix": app.api_key_hash[:8], "status": "active"})
    grace = _parse_grace(app.description)
    if grace:
        expired = datetime.now(timezone.utc).replace(tzinfo=None) > grace["deadline"]
        keys.append({
            "hash_prefix": grace["hash"][:8],
            "status": "expired" if expired else "grace_period",
            "expires": grace["deadline"].isoformat(),
        })
    return {"app_id": app_id, "keys": keys}


async def revoke_key(db: AsyncSession, app_id: str) -> None:
    """Immediately revoke all keys for an app (no grace period)."""
    app = (await db.execute(select(App).where(App.id == app_id))).scalar_one_or_none()
    if not app:
        raise NotFoundError(f"App {app_id} not found")
    app.api_key_hash = None
    app.description = _strip_grace(app.description)
    await db.flush()


# -- internal helpers for grace-period metadata in description field --

_GRACE_TAG = "[GRACE:"


def _append_grace(desc: str | None, old_hash: str, deadline: datetime) -> str:
    base = _strip_grace(desc) or ""
    return f"{base}{_GRACE_TAG}{old_hash}|{deadline.isoformat()}]"


def _strip_grace(desc: str | None) -> str | None:
    if not desc or _GRACE_TAG not in desc:
        return desc
    idx = desc.index(_GRACE_TAG)
    end = desc.index("]", idx) + 1 if "]" in desc[idx:] else len(desc)
    return desc[:idx] + desc[end:] or None


def _parse_grace(desc: str | None) -> dict | None:
    if not desc or _GRACE_TAG not in desc:
        return None
    idx = desc.index(_GRACE_TAG) + len(_GRACE_TAG)
    end = desc.index("]", idx)
    parts = desc[idx:end].split("|")
    if len(parts) != 2:
        return None
    return {"hash": parts[0], "deadline": datetime.fromisoformat(parts[1])}
