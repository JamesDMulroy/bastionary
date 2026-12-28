"""REST app, install, API key, and audit routes."""

import services.app as app_svc
import services.audit as audit_svc
from database import get_db
from fastapi import APIRouter, Depends, Query
from middleware.auth import require_not_impersonating, require_superadmin, require_user
from models.user import User
from schemas.app import (
    ApiKeyCreateParams,
    AppRegisterParams,
    AppUpdateParams,
    InstallAddParams,
    InstallUpdateConfigParams,
)
from sqlalchemy.ext.asyncio import AsyncSession
from utils.errors import BastionError, api_error, error_response, success_response

router = APIRouter(tags=["apps"])


@router.post("/apps")
async def register_app(body: AppRegisterParams, user: User = Depends(require_superadmin),
                       db: AsyncSession = Depends(get_db)):
    try:
        result = await app_svc.register_app(db, **body.model_dump())
        app = result["app"]
        return success_response("APP.REGISTER", {
            "id": app.id, "name": app.name, "slug": app.slug,
            "api_key": result["api_key"],
        })
    except BastionError as e:
        return error_response("APP.REGISTER", e.code, e.message)


@router.get("/apps/{app_id}")
async def get_app(app_id: str, user: User = Depends(require_user),
                  db: AsyncSession = Depends(get_db)):
    try:
        app = await app_svc.get_app(db, app_id=app_id)
        return success_response("APP.GET", {
            "id": app.id, "name": app.name, "slug": app.slug,
            "description": app.description,
        })
    except BastionError as e:
        return error_response("APP.GET", e.code, e.message)


@router.patch("/apps/{app_id}")
async def update_app(app_id: str, body: AppUpdateParams,
                     user: User = Depends(require_superadmin),
                     db: AsyncSession = Depends(get_db)):
    try:
        app = await app_svc.update_app(db, app_id, **body.model_dump(exclude_none=True))
        return success_response("APP.UPDATE", {"id": app.id, "name": app.name})
    except BastionError as e:
        return error_response("APP.UPDATE", e.code, e.message)


@router.delete("/apps/{app_id}")
async def delete_app(app_id: str, user: User = Depends(require_superadmin),
                     db: AsyncSession = Depends(get_db)):
    try:
        await app_svc.delete_app(db, app_id)
        return success_response("APP.DELETE", {"deleted": True})
    except BastionError as e:
        return error_response("APP.DELETE", e.code, e.message)


@router.get("/apps")
async def list_apps(user: User = Depends(require_user),
                    db: AsyncSession = Depends(get_db)):
    try:
        result = await app_svc.list_apps(db)
        return success_response("APP.LIST", result)
    except BastionError as e:
        return error_response("APP.LIST", e.code, e.message)


@router.post("/apps/{app_id}/rotate-key")
async def rotate_api_key(app_id: str, user: User = Depends(require_superadmin),
                         db: AsyncSession = Depends(get_db)):
    try:
        result = await app_svc.rotate_api_key(db, app_id)
        return success_response("APP.ROTATE_KEY", result)
    except BastionError as e:
        return error_response("APP.ROTATE_KEY", e.code, e.message)


@router.post("/installs")
async def install_app(body: InstallAddParams, user: User = Depends(require_user),
                      db: AsyncSession = Depends(get_db)):
    try:
        install = await app_svc.install_app(db, installed_by=user.id, caller=user, **body.model_dump())
        return success_response("INSTALL.ADD", {
            "id": install.id, "app_id": install.app_id, "team_id": install.team_id,
        })
    except BastionError as e:
        return api_error("INSTALL.ADD", e)


@router.delete("/installs/{app_id}/{team_id}")
async def uninstall_app(app_id: str, team_id: str, user: User = Depends(require_user),
                        db: AsyncSession = Depends(get_db)):
    try:
        await app_svc.uninstall_app(db, app_id, team_id, caller=user)
        return success_response("INSTALL.REMOVE", {"removed": True})
    except BastionError as e:
        return api_error("INSTALL.REMOVE", e)


@router.get("/installs/{team_id}")
async def list_installs(team_id: str, user: User = Depends(require_user),
                        db: AsyncSession = Depends(get_db)):
    try:
        result = await app_svc.list_installs(db, team_id, caller=user)
        return success_response("INSTALL.LIST", result)
    except BastionError as e:
        return api_error("INSTALL.LIST", e)


@router.patch("/installs/{app_id}/{team_id}/config")
async def update_install_config(app_id: str, team_id: str, body: InstallUpdateConfigParams,
                                user: User = Depends(require_user),
                                db: AsyncSession = Depends(get_db)):
    try:
        install = await app_svc.update_install_config(db, app_id, team_id, body.config, caller=user)
        return success_response("INSTALL.UPDATE_CONFIG", {"config": install.config})
    except BastionError as e:
        return api_error("INSTALL.UPDATE_CONFIG", e)


@router.post("/keys")
async def create_api_key(body: ApiKeyCreateParams, user: User = Depends(require_user),
                         _not_imp: User = Depends(require_not_impersonating),
                         db: AsyncSession = Depends(get_db)):
    try:
        result = await audit_svc.create_api_key(db, user.id, **body.model_dump())
        return success_response("KEY.CREATE", result)
    except BastionError as e:
        return error_response("KEY.CREATE", e.code, e.message)


@router.delete("/keys/{key_id}")
async def revoke_api_key(key_id: str, user: User = Depends(require_user),
                         _not_imp: User = Depends(require_not_impersonating),
                         db: AsyncSession = Depends(get_db)):
    try:
        await audit_svc.revoke_api_key(db, key_id, user.id)
        return success_response("KEY.REVOKE", {"revoked": True})
    except BastionError as e:
        return error_response("KEY.REVOKE", e.code, e.message)


@router.get("/keys")
async def list_api_keys(
    team_id: str | None = Query(None),
    user: User = Depends(require_user),
    db: AsyncSession = Depends(get_db),
):
    try:
        result = await audit_svc.list_api_keys(db, user.id, team_id=team_id)
        return success_response("KEY.LIST", result)
    except BastionError as e:
        return error_response("KEY.LIST", e.code, e.message)


@router.get("/audit")
async def list_audit(
    team_id: str | None = Query(None),
    user_id: str | None = Query(None),
    command: str | None = Query(None),
    page: int = Query(1),
    per_page: int = Query(50),
    user: User = Depends(require_user),
    db: AsyncSession = Depends(get_db),
):
    try:
        result = await audit_svc.list_audit(
            db, team_id=team_id, user_id=user_id, command=command,
            page=page, per_page=per_page,
        )
        return success_response("AUDIT.LIST", result)
    except BastionError as e:
        return error_response("AUDIT.LIST", e.code, e.message)


@router.get("/audit/export")
async def export_audit(
    team_id: str | None = Query(None),
    start_date: str | None = Query(None),
    end_date: str | None = Query(None),
    format: str = Query("json"),
    user: User = Depends(require_user),
    db: AsyncSession = Depends(get_db),
):
    try:
        result = await audit_svc.export_audit(
            db, team_id=team_id, start_date=start_date,
            end_date=end_date, format=format,
        )
        return success_response("AUDIT.EXPORT", {"data": result})
    except BastionError as e:
        return error_response("AUDIT.EXPORT", e.code, e.message)
