"""REST routes for auto-update checks, version management, staged rollouts, and rollback."""

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from database import get_db
from middleware.auth import require_superadmin
from models.user import User
from schemas.updates import (
    AppVersionOut, PublishVersionParams,
)
from utils.errors import BastionError, error_response, success_response
import services.updates as updates_svc

router = APIRouter(prefix="/updates", tags=["updates"])


@router.get("/check")
async def check_update(
    app_identifier: str = Query(..., description="App identifier (e.g., com.summitflux.fluxsheets)"),
    current_version: str = Query(..., description="Current app version (semver)"),
    platform: str = Query("windows", description="Target platform"),
    user_id: str = Query(None, description="User ID for staged rollout targeting"),
    db: AsyncSession = Depends(get_db),
):
    """Check if a newer version is available. Respects staged rollouts."""
    try:
        result = await updates_svc.check_update(db, app_identifier, current_version, platform, user_id)
        return success_response("UPDATES.CHECK", result)
    except BastionError as e:
        return error_response("UPDATES.CHECK", e.code, e.message)


@router.post("/publish")
async def publish_version(
    body: PublishVersionParams,
    user: User = Depends(require_superadmin),
    db: AsyncSession = Depends(get_db),
):
    """Publish a new app version. Requires superadmin."""
    try:
        version = await updates_svc.publish_version(db, **body.model_dump())
        return success_response("UPDATES.PUBLISH", AppVersionOut.model_validate(version).model_dump())
    except BastionError as e:
        return error_response("UPDATES.PUBLISH", e.code, e.message)


@router.get("/versions")
async def list_versions(
    app_id: str = Query(..., description="App UUID"),
    platform: str = Query(None, description="Filter by platform"),
    limit: int = Query(20, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
):
    """List published versions for an app, newest first."""
    try:
        versions = await updates_svc.list_versions(db, app_id, platform, limit)
        data = [AppVersionOut.model_validate(v).model_dump() for v in versions]
        return success_response("UPDATES.LIST", data)
    except BastionError as e:
        return error_response("UPDATES.LIST", e.code, e.message)


@router.patch("/rollout/{version_id}")
async def set_rollout(
    version_id: str,
    percentage: int = Query(..., ge=0, le=100),
    admin: User = Depends(require_superadmin),
    db: AsyncSession = Depends(get_db),
):
    """Set the rollout percentage for a version (staged rollout)."""
    try:
        result = await updates_svc.set_rollout_percentage(db, version_id, percentage)
        return success_response("UPDATES.SET_ROLLOUT", result)
    except BastionError as e:
        return error_response("UPDATES.SET_ROLLOUT", e.code, e.message)


@router.post("/rollback/{version_id}")
async def rollback_version(
    version_id: str,
    admin: User = Depends(require_superadmin),
    db: AsyncSession = Depends(get_db),
):
    """Roll back a version — it will no longer be served to any user."""
    try:
        result = await updates_svc.rollback_version(db, version_id)
        return success_response("UPDATES.ROLLBACK", result)
    except BastionError as e:
        return error_response("UPDATES.ROLLBACK", e.code, e.message)


@router.post("/unrollback/{version_id}")
async def unrollback_version(
    version_id: str,
    admin: User = Depends(require_superadmin),
    db: AsyncSession = Depends(get_db),
):
    """Restore a previously rolled-back version."""
    try:
        result = await updates_svc.unrollback_version(db, version_id)
        return success_response("UPDATES.UNROLLBACK", result)
    except BastionError as e:
        return error_response("UPDATES.UNROLLBACK", e.code, e.message)
