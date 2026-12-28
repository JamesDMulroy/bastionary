"""App service — register, CRUD, install/uninstall, API key rotation."""

import re

from models.app import App, AppInstall
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from utils.errors import ConflictError, ForbiddenError, NotFoundError
from utils.security import generate_api_key

from services.team import _require_team_role


def slugify(name: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")


async def _require_caller_team_member(db: AsyncSession, team_id: str, caller) -> None:
    if caller is None or getattr(caller, "is_superadmin", False):
        return
    try:
        await _require_team_role(db, team_id, str(caller.id), min_role="member")
    except NotFoundError as exc:
        raise ForbiddenError("Requires team membership") from exc


async def register_app(db: AsyncSession, name: str, slug: str | None = None,
                       description: str | None = None,
                       redirect_urls: list[str] | None = None) -> dict:
    slug = slug or slugify(name)
    result = await db.execute(select(App).where(App.slug == slug))
    if result.scalar_one_or_none():
        raise ConflictError(f"App with slug '{slug}' already exists")

    full_key, _prefix, key_hash = generate_api_key()
    app = App(
        name=name, slug=slug, description=description or "",
        api_key_hash=key_hash, redirect_urls=redirect_urls or [],
    )
    db.add(app)
    await db.flush()
    return {"app": app, "api_key": full_key}


async def get_app(db: AsyncSession, app_id: str | None = None,
                  slug: str | None = None) -> App:
    if app_id:
        result = await db.execute(select(App).where(App.id == app_id))
    elif slug:
        result = await db.execute(select(App).where(App.slug == slug))
    else:
        raise NotFoundError("App", "no identifier")
    app = result.scalar_one_or_none()
    if not app:
        raise NotFoundError("App", app_id or slug)
    return app


async def update_app(db: AsyncSession, app_id: str, name: str | None = None,
                     description: str | None = None,
                     redirect_urls: list[str] | None = None) -> App:
    app = await get_app(db, app_id=app_id)
    if name is not None:
        app.name = name
    if description is not None:
        app.description = description
    if redirect_urls is not None:
        app.redirect_urls = redirect_urls
    await db.flush()
    return app


async def delete_app(db: AsyncSession, app_id: str) -> None:
    app = await get_app(db, app_id=app_id)
    await db.delete(app)
    await db.flush()


async def list_apps(db: AsyncSession, page: int = 1, per_page: int = 50) -> dict:
    total_result = await db.execute(select(func.count(App.id)))
    total = total_result.scalar()
    result = await db.execute(
        select(App).offset((page - 1) * per_page).limit(per_page)
    )
    apps = result.scalars().all()
    return {"items": apps, "total": total, "page": page, "per_page": per_page}


async def rotate_api_key(db: AsyncSession, app_id: str) -> dict:
    app = await get_app(db, app_id=app_id)
    full_key, _prefix, key_hash = generate_api_key()
    app.api_key_hash = key_hash
    await db.flush()
    return {"app_id": app_id, "api_key": full_key}


async def install_app(db: AsyncSession, app_id: str, team_id: str,
                      installed_by: str, config: dict | None = None,
                      caller=None) -> AppInstall:
    await _require_caller_team_member(db, team_id, caller)
    await get_app(db, app_id=app_id)
    result = await db.execute(
        select(AppInstall).where(AppInstall.app_id == app_id, AppInstall.team_id == team_id)
    )
    if result.scalar_one_or_none():
        raise ConflictError(f"App already installed in team: {app_id}/{team_id}")

    install = AppInstall(
        app_id=app_id, team_id=team_id,
        installed_by=installed_by, config=config or {},
    )
    db.add(install)
    await db.flush()
    return install


async def uninstall_app(db: AsyncSession, app_id: str, team_id: str,
                        caller=None) -> None:
    await _require_caller_team_member(db, team_id, caller)
    result = await db.execute(
        select(AppInstall).where(AppInstall.app_id == app_id, AppInstall.team_id == team_id)
    )
    install = result.scalar_one_or_none()
    if not install:
        raise NotFoundError("AppInstall", f"{app_id}/{team_id}")
    await db.delete(install)
    await db.flush()


async def list_installs(db: AsyncSession, team_id: str, caller=None) -> list[dict]:
    await _require_caller_team_member(db, team_id, caller)
    result = await db.execute(
        select(AppInstall, App.name).join(App).where(AppInstall.team_id == team_id)
    )
    rows = result.all()
    return [
        {
            "id": install.id, "app_id": install.app_id, "app_name": app_name,
            "team_id": install.team_id, "installed_by": install.installed_by,
            "config": install.config,
            "created_at": install.installed_at.isoformat() if install.installed_at else None,
        }
        for install, app_name in rows
    ]


async def update_install_config(db: AsyncSession, app_id: str, team_id: str,
                                config: dict, caller=None) -> AppInstall:
    await _require_caller_team_member(db, team_id, caller)
    result = await db.execute(
        select(AppInstall).where(AppInstall.app_id == app_id, AppInstall.team_id == team_id)
    )
    install = result.scalar_one_or_none()
    if not install:
        raise NotFoundError("AppInstall", f"{app_id}/{team_id}")
    install.config = config
    await db.flush()
    return install
