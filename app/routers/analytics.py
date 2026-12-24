"""Analytics dashboard API: summary and timeseries."""

from datetime import datetime, timedelta, timezone
from typing import Literal

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func

from database import get_db
from middleware.auth import require_superadmin
from models.user import User, Session
from models.audit import ApiKey
from models.app import App, AppInstall
from models.license import License
from models.team import Team, TeamMember
from utils.errors import BastionError, error_response, success_response
from config import get_settings

router = APIRouter(prefix="/analytics", tags=["analytics"])


@router.get("/summary")
async def analytics_summary(
    user: User = Depends(require_superadmin),
    db: AsyncSession = Depends(get_db),
):
    try:
        total_users = (await db.execute(select(func.count(User.id)))).scalar() or 0
        total_apps = (await db.execute(select(func.count(App.id)))).scalar() or 0
        total_installs = (await db.execute(select(func.count(AppInstall.id)))).scalar() or 0
        active_licenses = (
            await db.execute(select(func.count(License.id)).where(License.status == "active"))
        ).scalar() or 0
        return success_response(
            "ANALYTICS.SUMMARY",
            {
                "total_users": total_users,
                "total_apps": total_apps,
                "total_installs": total_installs,
                "active_licenses": active_licenses,
            },
        )
    except BastionError as e:
        return error_response("ANALYTICS.SUMMARY", e.code, e.message)


Granularity = Literal["day", "week", "month"]


def _default_range(granularity: Granularity) -> tuple[datetime, datetime]:
    now = datetime.now(timezone.utc).replace(tzinfo=None)
    if granularity == "day":
        start = now - timedelta(days=30)
    elif granularity == "week":
        start = now - timedelta(weeks=26)
    else:
        start = now - timedelta(days=365)
    return (start, now)


def _period_expr(dialect: str, column, granularity: Granularity):
    if dialect == "postgresql":
        if granularity == "day":
            return func.date_trunc("day", column).label("period")
        if granularity == "week":
            return func.date_trunc("week", column).label("period")
        return func.date_trunc("month", column).label("period")
    # sqlite
    if granularity == "day":
        return func.strftime("%Y-%m-%d", column).label("period")
    if granularity == "week":
        return func.date(column, "-6 days", "weekday 1").label("period")
    return func.strftime("%Y-%m", column).label("period")


@router.get("/timeseries")
async def analytics_timeseries(
    granularity: Granularity = Query("day"),
    start: str | None = Query(None, description="ISO start datetime"),
    end: str | None = Query(None, description="ISO end datetime"),
    user: User = Depends(require_superadmin),
    db: AsyncSession = Depends(get_db),
):
    try:
        settings = get_settings()
        dialect = "postgresql" if "postgresql" in settings.database_url else "sqlite"

        if start and end:
            start_dt = datetime.fromisoformat(start.replace("Z", "+00:00"))
            end_dt = datetime.fromisoformat(end.replace("Z", "+00:00"))
        else:
            start_dt, end_dt = _default_range(granularity)

        # Registrations (users.created_at)
        user_period = _period_expr(dialect, User.created_at, granularity)
        q_users = (
            select(user_period, func.count(User.id).label("count"))
            .where(User.created_at >= start_dt, User.created_at <= end_dt)
            .group_by(user_period)
            .order_by(user_period)
        )
        regs = [
            {"period": str(row[0]), "count": int(row[1])}
            for row in (await db.execute(q_users)).all()
        ]

        # Installs (AppInstall.installed_at)
        install_period = _period_expr(dialect, AppInstall.installed_at, granularity)
        q_installs = (
            select(install_period, func.count(AppInstall.id).label("count"))
            .where(AppInstall.installed_at >= start_dt, AppInstall.installed_at <= end_dt)
            .group_by(install_period)
            .order_by(install_period)
        )
        installs = [
            {"period": str(row[0]), "count": int(row[1])}
            for row in (await db.execute(q_installs)).all()
        ]

        # License activations � approximate with License.created_at
        lic_period = _period_expr(dialect, License.created_at, granularity)
        q_lic = (
            select(lic_period, func.count(License.id).label("count"))
            .where(License.created_at >= start_dt, License.created_at <= end_dt)
            .group_by(lic_period)
            .order_by(lic_period)
        )
        license_activations = [
            {"period": str(row[0]), "count": int(row[1])}
            for row in (await db.execute(q_lic)).all()
        ]

        return success_response(
            "ANALYTICS.TIMESERIES",
            {
                "granularity": granularity,
                "start": start_dt.isoformat(),
                "end": end_dt.isoformat(),
                "registrations": regs,
                "installs": installs,
                "license_activations": license_activations,
            },
        )
    except BastionError as e:
        return error_response("ANALYTICS.TIMESERIES", e.code, e.message)


@router.get("/per-team")
async def analytics_per_team(
    limit: int = Query(20, ge=1, le=100),
    user: User = Depends(require_superadmin),
    db: AsyncSession = Depends(get_db),
):
    """Usage breakdown per team: app install count and member count."""
    try:
        install_sub = (
            select(AppInstall.team_id, func.count(AppInstall.id).label("app_count"))
            .group_by(AppInstall.team_id)
            .subquery()
        )
        member_sub = (
            select(TeamMember.team_id, func.count(TeamMember.user_id).label("user_count"))
            .group_by(TeamMember.team_id)
            .subquery()
        )
        q = (
            select(
                Team.id,
                Team.name,
                func.coalesce(install_sub.c.app_count, 0).label("app_count"),
                func.coalesce(member_sub.c.user_count, 0).label("user_count"),
            )
            .outerjoin(install_sub, Team.id == install_sub.c.team_id)
            .outerjoin(member_sub, Team.id == member_sub.c.team_id)
            .order_by(func.coalesce(install_sub.c.app_count, 0).desc())
            .limit(limit)
        )
        rows = (await db.execute(q)).all()
        return success_response("ANALYTICS.PER_TEAM", [
            {"team_id": r.id, "team_name": r.name, "app_count": r.app_count, "user_count": r.user_count}
            for r in rows
        ])
    except BastionError as e:
        return error_response("ANALYTICS.PER_TEAM", e.code, e.message)


@router.get("/per-user")
async def analytics_per_user(
    limit: int = Query(20, ge=1, le=100),
    user: User = Depends(require_superadmin),
    db: AsyncSession = Depends(get_db),
):
    """Usage breakdown per user: session count and API key count."""
    try:
        session_sub = (
            select(Session.user_id, func.count(Session.id).label("session_count"))
            .group_by(Session.user_id)
            .subquery()
        )
        key_sub = (
            select(ApiKey.user_id, func.count(ApiKey.id).label("api_key_count"))
            .group_by(ApiKey.user_id)
            .subquery()
        )
        q = (
            select(
                User.id,
                User.email,
                User.display_name,
                func.coalesce(session_sub.c.session_count, 0).label("session_count"),
                func.coalesce(key_sub.c.api_key_count, 0).label("api_key_count"),
            )
            .outerjoin(session_sub, User.id == session_sub.c.user_id)
            .outerjoin(key_sub, User.id == key_sub.c.user_id)
            .order_by(func.coalesce(session_sub.c.session_count, 0).desc())
            .limit(limit)
        )
        rows = (await db.execute(q)).all()
        return success_response("ANALYTICS.PER_USER", [
            {
                "user_id": r.id, "email": r.email, "display_name": r.display_name,
                "session_count": r.session_count, "api_key_count": r.api_key_count,
            }
            for r in rows
        ])
    except BastionError as e:
        return error_response("ANALYTICS.PER_USER", e.code, e.message)
