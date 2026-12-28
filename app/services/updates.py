"""App version / auto-update service with staged rollout and rollback support."""

import hashlib

from models.app import App
from models.app_version import AppVersion
from packaging.version import InvalidVersion, Version
from sqlalchemy import desc, select
from sqlalchemy.ext.asyncio import AsyncSession
from utils.errors import ConflictError, NotFoundError, ValidationError


def _parse_version(v: str) -> Version:
    """Parse a semver string. Raises ValidationError on invalid format."""
    try:
        return Version(v)
    except InvalidVersion:
        raise ValidationError(f"Invalid version format: '{v}'. Use semver (e.g., 1.2.3)")


def _user_in_rollout(user_id: str, version_id: str, percentage: int) -> bool:
    """Deterministic check whether a user is included in a staged rollout.

    Uses consistent hashing so the same user always gets the same result
    for a given version.
    """
    if percentage >= 100:
        return True
    if percentage <= 0:
        return False
    hash_input = f"{user_id}:{version_id}".encode()
    bucket = int(hashlib.sha256(hash_input).hexdigest(), 16) % 100
    return bucket < percentage


async def check_update(db: AsyncSession, app_identifier: str,
                        current_version: str, platform: str = "windows",
                        user_id: str | None = None) -> dict:
    """Check if a newer version is available for an app.

    Respects staged rollouts: if a version has rollout_percentage < 100,
    only users whose hash bucket falls within the percentage will see it.
    Rolled-back versions are excluded.
    """
    result = await db.execute(select(App).where(App.identifier == app_identifier))
    app = result.scalar_one_or_none()
    if not app:
        raise NotFoundError("App", app_identifier)

    current = _parse_version(current_version)

    result = await db.execute(
        select(AppVersion)
        .where(
            AppVersion.app_id == app.id,
            AppVersion.platform == platform,
            AppVersion.is_prerelease == False,
            AppVersion.is_rolled_back == False,
        )
        .order_by(desc(AppVersion.created_at))
    )
    versions = result.scalars().all()

    latest = None
    latest_ver = current
    for v in versions:
        try:
            parsed = Version(v.version)
            if parsed > latest_ver:
                # Check rollout percentage.
                # If rollout_percentage < 100, anonymous callers (no user_id) are
                # excluded — they only see fully-rolled-out versions.
                if v.rollout_percentage < 100 and (
                    not user_id or not _user_in_rollout(user_id, v.id, v.rollout_percentage)
                ):
                    continue
                latest_ver = parsed
                latest = v
        except InvalidVersion:
            continue

    if latest:
        return {
            "update_available": True,
            "current_version": current_version,
            "latest_version": latest.version,
            "download_url": latest.download_url,
            "changelog": latest.changelog,
            "release_notes": latest.release_notes,
            "file_size": latest.file_size,
            "sha256": latest.sha256,
            "is_prerelease": latest.is_prerelease,
            "rollout_percentage": latest.rollout_percentage,
        }

    return {
        "update_available": False,
        "current_version": current_version,
        "latest_version": current_version,
    }


async def publish_version(db: AsyncSession, app_id: str, version: str,
                           platform: str = "windows", download_url: str = "",
                           changelog: str | None = None,
                           release_notes: str | None = None,
                           file_size: int | None = None,
                           sha256: str | None = None,
                           is_prerelease: bool = False,
                           rollout_percentage: int = 100) -> AppVersion:
    """Publish a new version. rollout_percentage controls staged rollout (0-100)."""
    _parse_version(version)

    if not 0 <= rollout_percentage <= 100:
        raise ValidationError("rollout_percentage must be between 0 and 100")

    result = await db.execute(select(App).where(App.id == app_id))
    app = result.scalar_one_or_none()
    if not app:
        raise NotFoundError("App", app_id)

    result = await db.execute(
        select(AppVersion).where(
            AppVersion.app_id == app_id,
            AppVersion.version == version,
            AppVersion.platform == platform,
        )
    )
    if result.scalar_one_or_none():
        raise ConflictError(f"Version {version} for platform {platform} already exists")

    app_version = AppVersion(
        app_id=app_id,
        version=version,
        platform=platform,
        download_url=download_url,
        changelog=changelog,
        release_notes=release_notes,
        file_size=file_size,
        sha256=sha256,
        is_prerelease=is_prerelease,
        rollout_percentage=rollout_percentage,
    )
    db.add(app_version)
    await db.flush()
    await db.refresh(app_version)
    return app_version


async def set_rollout_percentage(db: AsyncSession, version_id: str,
                                  percentage: int) -> dict:
    """Update the rollout percentage for a version (staged rollout control)."""
    if not 0 <= percentage <= 100:
        raise ValidationError("percentage must be between 0 and 100")

    result = await db.execute(select(AppVersion).where(AppVersion.id == version_id))
    version = result.scalar_one_or_none()
    if not version:
        raise NotFoundError("AppVersion", version_id)

    old = version.rollout_percentage
    version.rollout_percentage = percentage
    await db.flush()

    return {
        "version_id": version_id,
        "version": version.version,
        "old_percentage": old,
        "new_percentage": percentage,
    }


async def rollback_version(db: AsyncSession, version_id: str) -> dict:
    """Mark a version as rolled back. It will no longer be served to any user."""
    result = await db.execute(select(AppVersion).where(AppVersion.id == version_id))
    version = result.scalar_one_or_none()
    if not version:
        raise NotFoundError("AppVersion", version_id)

    version.is_rolled_back = True
    await db.flush()

    return {
        "version_id": version_id,
        "version": version.version,
        "rolled_back": True,
    }


async def unrollback_version(db: AsyncSession, version_id: str) -> dict:
    """Restore a previously rolled-back version."""
    result = await db.execute(select(AppVersion).where(AppVersion.id == version_id))
    version = result.scalar_one_or_none()
    if not version:
        raise NotFoundError("AppVersion", version_id)

    version.is_rolled_back = False
    await db.flush()

    return {
        "version_id": version_id,
        "version": version.version,
        "rolled_back": False,
    }


async def list_versions(db: AsyncSession, app_id: str,
                         platform: str | None = None,
                         limit: int = 20) -> list[AppVersion]:
    """List versions for an app, newest first."""
    query = select(AppVersion).where(AppVersion.app_id == app_id)
    if platform:
        query = query.where(AppVersion.platform == platform)
    query = query.order_by(desc(AppVersion.created_at)).limit(limit)
    result = await db.execute(query)
    return list(result.scalars().all())
