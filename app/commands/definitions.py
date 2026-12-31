"""
Command definitions — wires all command codes to service handlers.
Import this module at startup to register all commands.
"""
import logging

import services.app as app_svc
import services.audit as audit_svc
import services.auth as auth_svc
import services.license as license_svc
import services.license_transfer as transfer_svc
import services.metrics as metrics_svc
import services.permission as perm_svc
import services.product as product_svc
import services.product_stats as stats_svc
import services.team as team_svc
import services.user as user_svc
from schemas.app import (
    ApiKeyCreateParams,
    ApiKeyListParams,
    ApiKeyRevokeParams,
    AppDeleteParams,
    AppGetParams,
    AppRegisterParams,
    AppRotateKeyParams,
    AppUpdateParams,
    AuditExportParams,
    AuditListParams,
    InstallAddParams,
    InstallListParams,
    InstallRemoveParams,
    InstallUpdateConfigParams,
)
from schemas.auth import (
    ForgotPasswordParams,
    LoginParams,
    LogoutParams,
    RefreshParams,
    RegisterParams,
    ResetPasswordParams,
)
from schemas.common import PaginationParams
from schemas.consent import (
    ConsentCreateTypeParams,
    ConsentGetUserParams,
    ConsentListTypesParams,
    ConsentRecordParams,
)
from schemas.domain import DomainCreateParams, DomainVerifyParams
from schemas.email_otp import EmailOTPLoginParams, EmailOTPSendParams
from schemas.entitlement import (
    EntitlementCheckParams,
    EntitlementListParams,
    EntitlementOverrideParams,
    EntitlementSetParams,
)
from schemas.flags import (
    FlagCreateParams,
    FlagDeleteParams,
    FlagEvaluateParams,
    FlagOverrideParams,
    FlagUpdateParams,
)
from schemas.gdpr import GDPRAnonymizeParams, GDPRExportParams, GDPRPurgeParams
from schemas.guest import GuestConvertParams
from schemas.license import (
    LicenseActivateParams,
    LicenseCreateParams,
    LicenseDeactivateParams,
    LicenseGetParams,
    LicenseListParams,
    LicenseOut,
    LicenseRevokeParams,
    LicenseValidateParams,
)
from schemas.magic_link import MagicLinkSendParams, MagicLinkVerifyParams
from schemas.metrics import LicenseTransferParams, ProductStatsParams
from schemas.mfa import MFADisableParams, MFASetupParams, MFAValidateParams, MFAVerifyParams
from schemas.permission import (
    AssignRoleParams,
    CheckPermParams,
    ListPermsParams,
    RemoveRoleParams,
    RoleCreateParams,
    RoleDeleteParams,
    RoleGetParams,
    RoleListParams,
    RoleUpdateParams,
    UserPermsParams,
)
from schemas.product import (
    ProductCreateParams,
    ProductDeleteParams,
    ProductGetParams,
    ProductListParams,
    ProductOut,
    ProductUpdateParams,
    PublishUpdateParams,
)
from schemas.profile import ProfileCompleteStepParams
from schemas.retention import RetentionPurgeParams, RetentionStatsParams
from schemas.saml import (
    SAMLAcsParams,
    SAMLConfigGetParams,
    SAMLConfigUpdateParams,
    SAMLLoginParams,
    SAMLMetadataParams,
    SAMLSloParams,
)
from schemas.security import GeoValidateParams, HIBPCheckParams
from schemas.session import SessionListParams, SessionRevokeAllParams, SessionRevokeParams
from schemas.sms import SMSCodeParams
from schemas.social import SocialAuthUrlParams, SocialCallbackParams
from schemas.team import (
    AcceptInviteParams,
    InviteParams,
    ListMembersParams,
    RemoveMemberParams,
    TeamCreateParams,
    TeamDeleteParams,
    TeamGetParams,
    TeamUpdateParams,
    UpdateMemberRoleParams,
)
from schemas.token import TokenRevokeFamilyParams, TokenRotateParams
from schemas.user import (
    ChangePasswordParams,
    UserDeleteParams,
    UserGetParams,
    UserOut,
    UserSearchParams,
    UserUpdateParams,
)
from schemas.webauthn import (
    WebAuthnLoginOptionsParams,
    WebAuthnLoginVerifyParams,
    WebAuthnRegisterOptionsParams,
    WebAuthnRegisterVerifyParams,
    WebAuthnRevokeParams,
)
from schemas.webhook import WebhookDeleteParams, WebhookDeliveriesParams, WebhookRegisterParams
from services.captcha import is_captcha_enabled, verify_captcha
from utils.errors import BastionError, ForbiddenError, NotFoundError, ValidationError

from commands.registry import registry
from config import get_settings


def _user_dict(user) -> dict:
    return UserOut.model_validate(user).model_dump()


def _serialize_result(result):
    """Recursively serialize, handling ORM objects with 'user' key."""
    if isinstance(result, dict):
        out = {}
        for k, v in result.items():
            if k == "user" and hasattr(v, "id"):
                out[k] = _user_dict(v)
            elif isinstance(v, list):
                out[k] = [_user_dict(i) if hasattr(i, "id") and hasattr(i, "email") else i for i in v]
            else:
                out[k] = v
        return out
    return result


def _license_dict(lic) -> dict:
    return LicenseOut.model_validate(lic).model_dump(mode="json")


def _product_dict(product) -> dict:
    return ProductOut.model_validate(product).model_dump(mode="json")


# ── AUTH ──────────────────────────────────────────────────────────────────────

async def auth_register(db, user, **params):
    # Same gates as POST /auth/register: the command API is not a way around them.
    if not get_settings().enable_public_registration:
        raise BastionError("REGISTRATION_DISABLED",
                           "Public registration is disabled on this instance. Contact your administrator.", 403)
    token = params.pop("captcha_token", None)
    ip = params.pop("client_ip", None)
    await _require_captcha(token, ip)
    u = await auth_svc.register(db, **params)
    return _user_dict(u)

async def _require_captcha(token, ip):
    """The CAPTCHA gate POST /auth/register and /auth/login apply, for the command API."""
    if is_captcha_enabled() and not (await verify_captcha(token, ip))["success"]:
        raise BastionError("CAPTCHA_FAILED", "CAPTCHA verification failed")

async def auth_login(db, user, **params):
    # Same gates as POST /auth/login: CAPTCHA, and the caller's IP for lockout and login records.
    token = params.pop("captcha_token", None)
    ip = params.pop("client_ip", None)
    await _require_captcha(token, ip)
    result = await auth_svc.login(db, ip=ip, **params)
    return _serialize_result(result)

async def auth_logout(db, user, **params):
    await auth_svc.logout(db, user.id, params.get("refresh_token", ""))
    return {"logged_out": True}

async def auth_refresh(db, user, **params):
    result = await auth_svc.refresh(db, **params)
    return _serialize_result(result)

async def auth_forgot(db, user, **params):
    return await auth_svc.forgot_password(db, **params)

async def auth_reset(db, user, **params):
    await auth_svc.reset_password(db, **params)
    return {"reset": True}


# ── USER ──────────────────────────────────────────────────────────────────────

async def user_me(db, user):
    return _user_dict(user)

async def user_get(db, user, **params):
    from utils.errors import ForbiddenError
    if params["user_id"] != str(user.id) and not getattr(user, "is_superadmin", False):
        raise ForbiddenError("Cannot fetch another user")
    u = await user_svc.get_user(db, params["user_id"])
    return _user_dict(u)

async def user_update(db, user, **params):
    params.pop("self_service", None)
    u = await user_svc.update_user(db, user.id, self_service=True, **params)
    return _user_dict(u)

async def user_change_password(db, user, **params):
    await user_svc.change_password(db, user.id, **params)
    return {"changed": True}

async def user_list(db, user, **params):
    result = await user_svc.list_users(db, **params)
    result["items"] = [_user_dict(u) for u in result["items"]]
    return result

async def user_delete(db, user, **params):
    await user_svc.delete_user(db, params["user_id"])
    return {"deleted": True}

async def user_search(db, user, **params):
    result = await user_svc.search_users(db, **params)
    result["items"] = [_user_dict(u) for u in result["items"]]
    return result


# ── TEAM ──────────────────────────────────────────────────────────────────────

async def team_create(db, user, **params):
    if not user.is_superadmin:
        # Plan and seat limit are set by a superadmin, never by the caller.
        params.pop("plan", None)
        params.pop("max_members", None)
    team = await team_svc.create_team(db, user.id, **params)
    return {"id": team.id, "name": team.name, "slug": team.slug, "owner_id": team.owner_id}

async def team_get(db, user, **params):
    team = await team_svc.get_team(db, requester=user, **params)
    return {"id": team.id, "name": team.name, "slug": team.slug, "description": team.description,
            "owner_id": team.owner_id, "plan": team.plan, "max_members": team.max_members,
            "created_at": team.created_at.isoformat() if team.created_at else None}

async def team_update(db, user, **params):
    p = dict(params)
    tid = p.pop("team_id")
    if not user.is_superadmin:
        p.pop("plan", None)
        p.pop("max_members", None)
    team = await team_svc.update_team(db, tid, user.id, **p)
    return {"id": team.id, "name": team.name, "slug": team.slug}

async def team_delete(db, user, **params):
    await team_svc.delete_team(db, params["team_id"], user.id)
    return {"deleted": True}

async def team_list(db, user, **params):
    return await team_svc.list_user_teams(db, user.id)

async def team_list_all(db, user, **params):
    result = await team_svc.list_all_teams(db, **params)
    result["items"] = [
        {"id": t.id, "name": t.name, "slug": t.slug, "owner_id": t.owner_id,
         "created_at": t.created_at.isoformat() if t.created_at else None}
        for t in result["items"]
    ]
    return result


# ── MEMBER ────────────────────────────────────────────────────────────────────

async def member_invite(db, user, **params):
    return await team_svc.invite_member(db, params["team_id"], user.id, params["email"], params.get("role", "member"))

async def member_accept(db, user, **params):
    return await team_svc.accept_invite(db, params["token"], user.id)

async def member_remove(db, user, **params):
    await team_svc.remove_member(db, params["team_id"], params["user_id"], user.id)
    return {"removed": True}

async def member_update_role(db, user, **params):
    return await team_svc.update_member_role(db, params["team_id"], params["user_id"], params["role"], user.id)

async def member_list(db, user, **params):
    return await team_svc.list_members(db, requester=user, **params)


# ── APP ───────────────────────────────────────────────────────────────────────

async def app_register(db, user, **params):
    result = await app_svc.register_app(db, **params)
    app = result["app"]
    return {
        "id": app.id, "name": app.name, "slug": app.slug,
        "description": app.description, "api_key": result["api_key"],
        "created_at": app.created_at.isoformat() if app.created_at else None,
    }

async def app_get(db, user, **params):
    app = await app_svc.get_app(db, **params)
    return {"id": app.id, "name": app.name, "slug": app.slug, "description": app.description,
            "redirect_urls": app.redirect_urls,
            "created_at": app.created_at.isoformat() if app.created_at else None}

async def app_update(db, user, **params):
    return await app_svc.update_app(db, **params)

async def app_delete(db, user, **params):
    await app_svc.delete_app(db, params["app_id"])
    return {"deleted": True}

async def app_list(db, user, **params):
    result = await app_svc.list_apps(db)
    result["items"] = [
        {"id": a.id, "name": a.name, "slug": a.slug, "identifier": a.identifier,
         "description": a.description, "redirect_urls": a.redirect_urls,
         "created_at": a.created_at.isoformat() if a.created_at else None}
        for a in result["items"]
    ]
    return result

async def app_rotate_key(db, user, **params):
    return await app_svc.rotate_api_key(db, params["app_id"])


# ── INSTALL ───────────────────────────────────────────────────────────────────

def _install_dict(install) -> dict:
    """Serialize an AppInstall ORM row to a JSON-safe dict. The command bus cannot
    serialize the raw ORM object (PydanticSerializationError → 500), so INSTALL.ADD
    and INSTALL.UPDATE_CONFIG must return a dict (NXT-43(c))."""
    return {
        "id": install.id,
        "app_id": install.app_id,
        "team_id": install.team_id,
        "installed_by": install.installed_by,
        "config": install.config,
        "is_active": install.is_active,
        "installed_at": install.installed_at.isoformat() if install.installed_at else None,
    }


async def install_add(db, user, **params):
    install = await app_svc.install_app(db, installed_by=user.id, caller=user, **params)
    return _install_dict(install)

async def install_remove(db, user, **params):
    await app_svc.uninstall_app(db, params["app_id"], params["team_id"], caller=user)
    return {"removed": True}

async def install_list(db, user, **params):
    return await app_svc.list_installs(db, params["team_id"], caller=user)

async def install_update_config(db, user, **params):
    install = await app_svc.update_install_config(db, params["app_id"], params["team_id"], params["config"], caller=user)
    return _install_dict(install)


# ── ROLE ──────────────────────────────────────────────────────────────────────

def _role_dict(role) -> dict:
    return {
        "id": role.id,
        "name": role.name,
        "description": role.description,
        "team_id": role.team_id,
        "is_system": role.is_system,
        "created_at": role.created_at.isoformat() if role.created_at else None,
    }


async def role_create(db, user, **params):
    # Pass caller User so the privilege-escalation guard runs.
    role = await perm_svc.create_role(db, granted_by=user, **params)
    return _role_dict(role)

async def role_get(db, user, **params):
    role = await perm_svc.get_role(db, params["role_id"])
    await perm_svc.ensure_can_view_team_roles(db, user, role.get("team_id"))
    return role

async def role_update(db, user, **params):
    # Pass caller User so the privilege-escalation guard runs.
    role = await perm_svc.update_role(db, granted_by=user, **params)
    return _role_dict(role)

async def role_delete(db, user, **params):
    await perm_svc.delete_role(db, params["role_id"], granted_by=user)
    return {"deleted": True}

async def role_list(db, user, **params):
    await perm_svc.ensure_can_view_team_roles(db, user, params.get("team_id"))
    return await perm_svc.list_roles(db, **params)


# ── PERM ──────────────────────────────────────────────────────────────────────

async def perm_assign_role(db, user, **params):
    # Pass caller User (NOT user.id) so the privilege-escalation guard runs.
    ur = await perm_svc.assign_role(db, granted_by=user, **params)
    return {
        "id": ur.id,
        "user_id": ur.user_id,
        "role_id": ur.role_id,
        "team_id": ur.team_id,
        "granted_by": ur.granted_by,
        "granted_at": ur.granted_at.isoformat() if ur.granted_at else None,
    }

async def perm_remove_role(db, user, **params):
    await perm_svc.remove_role(db, granted_by=user, **params)
    return {"removed": True}

async def perm_check(db, user, **params):
    perm_svc.ensure_can_view_user(user, params["user_id"])
    has = await perm_svc.check_permission(db, **params)
    return {"has_permission": has}

async def perm_list(db, user, **params):
    return await perm_svc.list_permissions(db, **params)

async def perm_user_perms(db, user, **params):
    # IDOR guard: a caller may read only their OWN effective permissions unless
    # they are a superadmin (else any user could disclose the admin's perm map).
    target = params.get("user_id")
    if target and str(target) != str(user.id) and not getattr(user, "is_superadmin", False):
        from utils.errors import ForbiddenError
        raise ForbiddenError("Cannot view another user's permissions")
    return await perm_svc.get_user_permissions(db, **params)


# ── KEY ───────────────────────────────────────────────────────────────────────

async def key_create(db, user, **params):
    return await audit_svc.create_api_key(db, user.id, **params)

async def key_revoke(db, user, **params):
    await audit_svc.revoke_api_key(db, params["key_id"], user.id)
    return {"revoked": True}

async def key_list(db, user, **params):
    return await audit_svc.list_api_keys(db, user.id, **params)


# ── AUDIT ─────────────────────────────────────────────────────────────────────

async def audit_list(db, user, **params):
    return await audit_svc.list_audit(db, **params)

async def audit_export(db, user, **params):
    data = await audit_svc.export_audit(db, **params)
    return {"data": data, "format": params.get("format", "json")}


# ── SYS ───────────────────────────────────────────────────────────────────────

async def sys_health(db, user, **params):
    from config import get_settings
    return {"status": "healthy", "version": get_settings().app_version}

async def sys_info(db, user, **params):
    from config import get_settings
    s = get_settings()
    return {"name": s.app_name, "version": s.app_version, "commands_count": registry.count}

async def sys_commands(db, user, **params):
    return registry.list_commands()

async def sys_seed(db, user, **params):
    from seed import seed_data
    return await seed_data(db)

async def sys_metrics(db, user, **params):
    return await metrics_svc.get_metrics(db)


# ── LICENSE ───────────────────────────────────────────────────────────────────

async def license_create(db, user, **params):
    p = dict(params)
    app_slug = p.pop("app_slug")
    app = await app_svc.get_app(db, slug=app_slug)
    user_id = p.pop("user_id", None) or user.id
    expires_at_raw = p.pop("expires_at", None)
    if expires_at_raw is not None:
        from datetime import datetime

        from utils.errors import ValidationError as VE
        try:
            dt = datetime.fromisoformat(str(expires_at_raw))
        except (ValueError, TypeError):
            raise VE(f"Invalid expires_at format: {expires_at_raw!r} (expected ISO-8601)")
        if dt.tzinfo is not None:
            dt = dt.replace(tzinfo=None)
        p["expires_at"] = dt
    lic = await license_svc.create_license(db, app_id=app.id, user_id=user_id, **p)
    return _license_dict(lic)

async def license_validate(db, user, **params):
    return await license_svc.validate_license(db, **params)

async def license_revoke(db, user, **params):
    lic = await license_svc.revoke_license(db, **params)
    return _license_dict(lic)

async def license_activate(db, user, **params):
    return await license_svc.activate_license(db, **params)

async def license_deactivate(db, user, **params):
    return await license_svc.deactivate_license(db, requester=user, **params)

def _self_or_admin_uid(user, params):
    """Resolve effective target user_id; non-admins may only target themselves."""
    self_id = str(user.id)
    requested = params.get('user_id')
    if not requested or str(requested) == self_id:
        return self_id
    if getattr(user, 'is_superadmin', False):
        return str(requested)
    raise ForbiddenError("Cannot access another user's data")


async def license_get(db, user, **params):
    lic = await license_svc.get_license(db, params['license_id'])
    if lic and not getattr(user, 'is_superadmin', False) and str(getattr(lic, 'user_id', '')) != str(user.id):
        # Return an identical 404 (not 403) so a non-owner cannot distinguish
        # "exists but not yours" from "does not exist" (NXT-40 existence oracle).
        raise NotFoundError("License", params['license_id'])
    return _license_dict(lic)

async def license_list(db, user, **params):
    p = dict(params)
    app_slug = p.pop("app_slug", None)
    app_id = None
    if app_slug:
        app = await app_svc.get_app(db, slug=app_slug)
        app_id = app.id
    if not getattr(user, 'is_superadmin', False):
        if p.get('user_id') and str(p['user_id']) != str(user.id):
            raise ForbiddenError("Cannot list another user's licenses")
        p['user_id'] = user.id
    result = await license_svc.list_licenses(db, app_id=app_id, **p)
    result["items"] = [_license_dict(lic) for lic in result["items"]]
    return result

async def license_transfer(db, user, **params):
    lic = await transfer_svc.transfer_license(
        db, params["license_id"], user.id, params["to_user_id"]
    )
    return _license_dict(lic)

async def license_list_all(db, user, **params):
    p = dict(params)
    app_slug = p.pop("app_slug", None)
    app_id = None
    if app_slug:
        app = await app_svc.get_app(db, slug=app_slug)
        app_id = app.id
    user_id = p.pop("user_id", None)
    result = await license_svc.list_licenses(db, user_id=user_id, app_id=app_id, **p)
    result["items"] = [_license_dict(lic) for lic in result["items"]]
    return result


# ── PRODUCT ───────────────────────────────────────────────────────────────────

async def product_create(db, user, **params):
    product = await product_svc.create_product(db, **params)
    return _product_dict(product)

async def product_update(db, user, **params):
    product = await product_svc.update_product(db, **params)
    return _product_dict(product)

async def product_get(db, user, **params):
    product = await product_svc.get_product(db, **params)
    return _product_dict(product)

async def product_list(db, user, **params):
    result = await product_svc.list_products(db, **params)
    result["items"] = [_product_dict(p) for p in result["items"]]
    return result

async def product_delete(db, user, **params):
    await product_svc.delete_product(db, **params)
    return {"deleted": True}

async def product_publish_update(db, user, **params):
    product = await product_svc.publish_update(db, **params)
    return _product_dict(product)

async def product_stats(db, user, **params):
    return await stats_svc.get_product_stats(db, **params)


# ── DOWNLOAD ──────────────────────────────────────────────────────────────────

async def download_get(db, user, **params):
    """Get download URL for a licensed product."""
    from models.license import License
    from models.product import Product
    from sqlalchemy import select
    lic_result = await db.execute(
        select(License).where(License.user_id == user.id, License.id == params["license_id"], License.status == "active")
    )
    lic = lic_result.scalar_one_or_none()
    if not lic:
        from utils.errors import NotFoundError
        raise NotFoundError("License", params["license_id"])
    prod_result = await db.execute(select(Product).where(Product.app_id == lic.app_id))
    product = prod_result.scalar_one_or_none()
    if not product:
        from utils.errors import NotFoundError
        raise NotFoundError("Product", "for this license")
    # Record download
    from models.download import Download
    dl = Download(
        license_id=lic.id, product_id=product.id, user_id=user.id,
        version=product.version,
        ip_address=params.get("ip_address"),
        user_agent=params.get("user_agent"),
    )
    db.add(dl)
    await db.flush()
    return {
        "download_url": product.download_url,
        "download_filename": product.download_filename,
        "download_size_bytes": product.download_size_bytes,
        "version": product.version,
    }

async def download_list(db, user, **params):
    """List download history for a user."""
    from models.download import Download
    from models.product import Product
    from sqlalchemy import func, select
    query = select(Download, Product.name, Product.slug).join(Product, Download.product_id == Product.id)
    query = query.where(Download.user_id == user.id)
    count_query = select(func.count(Download.id)).where(Download.user_id == user.id)
    total_result = await db.execute(count_query)
    total = total_result.scalar()
    page = params.get("page", 1)
    per_page = params.get("per_page", 50)
    query = query.order_by(Download.created_at.desc())
    query = query.offset((page - 1) * per_page).limit(per_page)
    result = await db.execute(query)
    rows = result.all()
    items = [
        {
            "id": dl.id, "license_id": dl.license_id, "product_name": name,
            "product_slug": slug, "version": dl.version,
            "created_at": dl.created_at.isoformat() if dl.created_at else None,
        }
        for dl, name, slug in rows
    ]
    return {"items": items, "total": total, "page": page, "per_page": per_page}


# ── DOWNLOAD SCHEMAS (inline — too small for separate file) ───────────────────

from pydantic import BaseModel, Field


class DownloadGetParams(BaseModel):
    license_id: str
    ip_address: str | None = None
    user_agent: str | None = None

class DownloadListParams(BaseModel):
    page: int = Field(1, ge=1)
    per_page: int = Field(50, ge=1, le=200)


# ── WEBAUTHN HANDLERS ────────────────────────────────────────────────────────

import services.webauthn_service as webauthn_svc
from services import webauthn_rp


async def webauthn_register_options(db, user, **params):
    return await webauthn_svc.generate_registration_options(
        db,
        user_id=user.id,
        user_name=user.username,
        user_display_name=user.display_name or user.username,
        rp_id=webauthn_rp.server_rp_id(),
        rp_name=params.get("rp_name", "Bastionary"),
    )

async def webauthn_register_verify(db, user, **params):
    resp = dict(params.get("response", {}))
    if params.get("device_name"):
        resp["device_name"] = params["device_name"]
    cred = await webauthn_svc.verify_registration(
        db,
        challenge_id=params["challenge_id"],
        response=resp,
        rp_id=webauthn_rp.server_rp_id(),
        rp_origin=webauthn_rp.server_rp_origin(),
    )
    return {
        "credential_id": cred.credential_id,
        "device_name": cred.device_name,
        "created_at": cred.created_at.isoformat(),
    }

async def webauthn_login_options(db, user, **params):
    user_id = params.get("user_id") or ""
    email = (params.get("email") or "").strip().lower()
    if user_id:
        creds = await webauthn_svc.list_user_credentials(db, user_id)
    elif email:
        from models.user import User
        from sqlalchemy import select

        found = (await db.execute(select(User).where(User.email == email))).scalar_one_or_none()
        creds = []
        if found is not None and found.is_active:
            user_id = found.id
            creds = await webauthn_svc.list_user_credentials(db, user_id)
        if not creds:
            # Same answer for an unknown email as for a known one: the
            # assertion simply fails later, as for a wrong passkey.
            user_id, creds = webauthn_svc.decoy_login_subject(email)
    else:
        from utils.errors import ValidationError
        raise ValidationError("user_id or email is required")
    options = await webauthn_svc.generate_authentication_options(
        db,
        user_id=user_id,
        credentials=creds,
        rp_id=webauthn_rp.server_rp_id(),
    )
    return {**options, "user_id": user_id}

async def webauthn_login_verify(db, user, **params):
    # Locate the credential from the DB-backed store, scoped to the user_id
    # supplied in the assertion params.
    login_user_id = params.get("user_id") or params.get("response", {}).get("user_id", "")
    cred = None
    if login_user_id:
        cred = await webauthn_svc.get_user_credential(db, login_user_id, params["credential_id"])
    if not cred:
        from utils.errors import AuthError
        raise AuthError("Credential not found")
    await webauthn_svc.verify_authentication(
        db,
        challenge_id=params["challenge_id"],
        response=params["response"],
        credential=cred,
        rp_id=webauthn_rp.server_rp_id(),
        rp_origin=webauthn_rp.assertion_origin(params["response"]),
    )
    result = {"verified": True, "user_id": cred["user_id"], "credential_id": cred["credential_id"]}
    if params.get("sign_in"):
        # A verified passkey proves who the user is; lockout, hooks, risk,
        # flows, MFA and the session-bound token pair follow as for any login.
        from models.user import User

        account = await db.get(User, cred["user_id"])
        if account is None:
            from utils.errors import AuthError
            raise AuthError("Credential not found")
        result.update(_serialize_result(await auth_svc.passwordless_login(db, account, "webauthn")))
    return result

async def webauthn_list_credentials(db, user, **params):
    creds = await webauthn_svc.list_user_credentials(db, user.id)
    return {
        "credentials": [
            {"credential_id": c["credential_id"], "device_name": c["device_name"],
             "sign_count": c["sign_count"], "created_at": c["created_at"]}
            for c in creds
        ]
    }

async def webauthn_revoke(db, user, **params):
    removed = await webauthn_svc.revoke_credential(db, user.id, params["credential_id"])
    if not removed:
        from utils.errors import NotFoundError
        raise NotFoundError("Credential", params["credential_id"])
    return {"revoked": True}


# ── FLAG HANDLERS ────────────────────────────────────────────────────────────

import services.feature_flags as flags_svc


def _flag_to_dict(flag):
    return {
        "code": flag.code, "name": flag.name, "description": flag.description,
        "enabled": flag.enabled, "flag_type": flag.flag_type, "tiers": flag.tiers,
        "rollout_percentage": flag.rollout_percentage,
    }

async def flag_create(db, user, **params):
    flag = await flags_svc.create_flag(db, **params)
    return _flag_to_dict(flag)

async def flag_list(db, user, **params):
    flags = await flags_svc.list_flags(db)
    return {"flags": [_flag_to_dict(f) for f in flags], "total": len(flags)}

async def flag_evaluate(db, user, **params):
    result = await flags_svc.evaluate_flag(
        db,
        flag_code=params["flag_code"],
        user_id=params.get("user_id") or user.id,
        user_tier=params.get("user_tier", "free"),
        team_id=params.get("team_id"),
    )
    return {"flag_code": params["flag_code"], "enabled": result}

async def flag_update(db, user, **params):
    p = dict(params)
    code = p.pop("code")
    updates = {k: v for k, v in p.items() if v is not None}
    flag = await flags_svc.update_flag(db, code, **updates)
    if not flag:
        from utils.errors import NotFoundError
        raise NotFoundError("Flag", code)
    return _flag_to_dict(flag)

async def flag_delete(db, user, **params):
    deleted = await flags_svc.delete_flag(db, params["code"])
    if not deleted:
        from utils.errors import NotFoundError
        raise NotFoundError("Flag", params["code"])
    return {"deleted": True}

async def flag_override(db, user, **params):
    if params.get("user_id"):
        await flags_svc.set_user_override(db, params["user_id"], params["flag_code"], params["enabled"])
        return {"type": "user", "id": params["user_id"], "flag_code": params["flag_code"], "enabled": params["enabled"]}
    elif params.get("team_id"):
        await flags_svc.set_team_override(db, params["team_id"], params["flag_code"], params["enabled"])
        return {"type": "team", "id": params["team_id"], "flag_code": params["flag_code"], "enabled": params["enabled"]}
    from utils.errors import ValidationError
    raise ValidationError("Must provide either user_id or team_id")


# ── WEBHOOK HANDLERS ────────────────────────────────────────────────────────

from services.webhook_service import WebhookService


async def webhook_register(db, user, **params):
    try:
        ep = await WebhookService.register(db, url=params["url"], secret=params["secret"], events=params["events"])
    except ValueError as exc:
        # A refused URL or unknown event is bad input, not a server fault.
        from utils.errors import ValidationError
        reason = str(exc)
        if reason.startswith("SSRF:"):
            # Why a target was refused stays in the server log: the detail
            # would tell a caller what the server can and cannot reach.
            import logging
            logging.getLogger("bastion.webhooks").warning("webhook URL refused: %s", reason)
            reason = "Webhook URL not allowed"
        raise ValidationError(reason) from exc
    return {"id": ep.id, "url": ep.url, "events": ep.events, "active": ep.active}

async def webhook_list(db, user, **params):
    eps, _total = await WebhookService.list_endpoints(db)
    return {"endpoints": [{"id": ep.id, "url": ep.url, "events": ep.events, "active": ep.active} for ep in eps]}

async def webhook_delete(db, user, **params):
    removed = await WebhookService.delete(db, params["endpoint_id"])
    if not removed:
        from utils.errors import NotFoundError
        raise NotFoundError("Webhook endpoint", params["endpoint_id"])
    return {"deleted": True}

async def webhook_deliveries(db, user, **params):
    endpoint_id = params.get("endpoint_id")
    if not endpoint_id:
        return {"deliveries": []}
    deliveries, _total = await WebhookService.get_deliveries(
        db,
        endpoint_id=endpoint_id,
        limit=params.get("limit", 100),
    )
    return {
        "deliveries": [
            {"id": d.id, "endpoint_id": d.endpoint_id, "event_type": d.event_type,
             "status_code": d.status_code, "success": d.success, "attempts": d.attempts}
            for d in deliveries
        ]
    }


# ── SESSION HANDLERS ────────────────────────────────────────────────────────

import services.saml_auth as saml_svc
import services.session_service as session_svc


async def session_list(db, user, **params):
    sessions = await session_svc.list_sessions(db, user.id, include_revoked=params.get("include_revoked", False))
    active = await session_svc.count_active_sessions(db, user.id)
    return {"sessions": sessions, "active_count": active, "total": len(sessions)}

async def session_revoke(db, user, **params):
    return await session_svc.revoke_session(db, params["session_id"], user.id)

async def session_revoke_all(db, user, **params):
    return await session_svc.revoke_all_sessions(db, user.id, except_session_id=params.get("except_session_id"))


# ── SAML HANDLERS ────────────────────────────────────────────────────────

async def saml_metadata(db, user, **params):
    config = None
    if params.get("app_id"):
        cfg = await saml_svc.get_saml_config_for_app(db, params["app_id"])
        if cfg:
            config = saml_svc._db_config_to_saml_config(cfg)
    xml = saml_svc.generate_sp_metadata(config)
    return {"metadata_xml": xml}

async def saml_login_initiate(db, user, **params):
    cfg = await saml_svc.get_saml_config_for_app(db, params["app_id"])
    if not cfg:
        from utils.errors import NotFoundError
        raise NotFoundError("SAML configuration", params["app_id"])
    if not cfg.enabled:
        from utils.errors import ValidationError
        raise ValidationError("SAML SSO is not enabled for this application")
    config = saml_svc._db_config_to_saml_config(cfg)
    relay_state = saml_svc.build_login_relay_state(params["app_id"], params.get("relay_state", ""))
    request_id, redirect_url = saml_svc.create_authn_request(config, relay_state=relay_state)
    return {"request_id": request_id, "redirect_url": redirect_url}

async def saml_acs_handler(db, user, **params):
    saml_response_b64 = params["saml_response"]
    relay_state = params.get("relay_state", "")
    app_id = ""
    if relay_state and not relay_state.startswith("http"):
        if ":" in relay_state:
            app_id = relay_state.split(":", 1)[0]
        else:
            app_id = relay_state
    if not app_id:
        from models.saml import SAMLConfiguration
        from sqlalchemy import select as sa_select
        result = await db.execute(sa_select(SAMLConfiguration).where(SAMLConfiguration.enabled == True))
        configs = result.scalars().all()
        if len(configs) == 1:
            app_id = configs[0].app_id
        else:
            raise saml_svc.SAMLError("Cannot determine app_id — include it in relay_state")
    cfg = await saml_svc.get_saml_config_for_app(db, app_id)
    if not cfg or not cfg.enabled:
        raise saml_svc.SAMLError("SAML not configured or disabled for this app")
    config = saml_svc._db_config_to_saml_config(cfg)
    assertion = saml_svc.parse_saml_response(saml_response_b64, config)
    saml_svc.validate_saml_assertion(assertion, config)
    u = await saml_svc.provision_saml_user(db, assertion, cfg.attribute_mapping or config.attribute_mapping)
    session_result = await saml_svc.create_saml_session(db, u)
    return {
        "access_token": session_result["access_token"],
        "refresh_token": session_result["refresh_token"],
        "token_type": "bearer",
        "user": _user_dict(session_result["user"]),
    }

async def saml_slo_handler(db, user, **params):
    cfg = await saml_svc.get_saml_config_for_app(db, params["app_id"])
    if not cfg:
        from utils.errors import NotFoundError
        raise NotFoundError("SAML configuration", params["app_id"])
    config = saml_svc._db_config_to_saml_config(cfg)
    redirect_url = saml_svc.build_saml_logout_redirect(config, params["name_id"], params.get("session_index", ""))
    return {"redirect_url": redirect_url}

async def saml_config_get_handler(db, user, **params):
    return await saml_svc.get_saml_config(db, params["app_id"])

async def saml_config_update_handler(db, user, **params):
    p = dict(params)
    return await saml_svc.upsert_saml_config(db, **p)


# ── REGISTRATION ──────────────────────────────────────────────────────────────


def register_all_commands():
    # AUTH
    registry.register("AUTH.REGISTER", auth_register, RegisterParams, auth_required=False, inject_client_ip=True, description="Register a new user account", category="AUTH")
    registry.register("AUTH.LOGIN", auth_login, LoginParams, auth_required=False, inject_client_ip=True, description="Login with email and password", category="AUTH")
    registry.register("AUTH.LOGOUT", auth_logout, LogoutParams, auth_required=True, description="Logout and revoke session", category="AUTH")
    registry.register("AUTH.REFRESH", auth_refresh, RefreshParams, auth_required=False, description="Refresh access token", category="AUTH")
    registry.register("AUTH.FORGOT_PASSWORD", auth_forgot, ForgotPasswordParams, auth_required=False, description="Request password reset", category="AUTH")
    registry.register("AUTH.RESET_PASSWORD", auth_reset, ResetPasswordParams, auth_required=False, description="Reset password with token", category="AUTH")

    # USER
    registry.register("USER.ME", user_me, auth_required=True, description="Get current authenticated user", category="USER")
    registry.register("USER.GET", user_get, UserGetParams, auth_required=True, description="Get user by ID", category="USER")
    registry.register("USER.UPDATE", user_update, UserUpdateParams, auth_required=True, description="Update current user profile", category="USER")
    registry.register("USER.CHANGE_PASSWORD", user_change_password, ChangePasswordParams, auth_required=True, description="Change password", category="USER")
    registry.register("USER.LIST", user_list, PaginationParams, auth_required=True, permissions=["user.list"], description="List all users (paginated)", category="USER")
    registry.register("USER.DELETE", user_delete, UserDeleteParams, auth_required=True, permissions=["user.delete"], description="Delete a user account", category="USER")
    registry.register("USER.SEARCH", user_search, UserSearchParams, auth_required=True, description="Search users by name/email", category="USER")

    # TEAM
    registry.register("TEAM.CREATE", team_create, TeamCreateParams, auth_required=True, description="Create a new team", category="TEAM")
    registry.register("TEAM.GET", team_get, TeamGetParams, auth_required=True, description="Get team by ID or slug", category="TEAM")
    registry.register("TEAM.UPDATE", team_update, TeamUpdateParams, auth_required=True, description="Update team settings", category="TEAM")
    registry.register("TEAM.DELETE", team_delete, TeamDeleteParams, auth_required=True, description="Delete a team", category="TEAM")
    registry.register("TEAM.LIST", team_list, auth_required=True, description="List current user's teams", category="TEAM")
    registry.register("TEAM.LIST_ALL", team_list_all, PaginationParams, auth_required=True, permissions=["team.list_all"], description="List all teams (superadmin)", category="TEAM")

    # MEMBER
    registry.register("MEMBER.INVITE", member_invite, InviteParams, auth_required=True, description="Invite a user to a team", category="MEMBER")
    registry.register("MEMBER.ACCEPT", member_accept, AcceptInviteParams, auth_required=True, description="Accept a team invite", category="MEMBER")
    registry.register("MEMBER.REMOVE", member_remove, RemoveMemberParams, auth_required=True, description="Remove a member from a team", category="MEMBER")
    registry.register("MEMBER.UPDATE_ROLE", member_update_role, UpdateMemberRoleParams, auth_required=True, description="Change a team member's role", category="MEMBER")
    registry.register("MEMBER.LIST", member_list, ListMembersParams, auth_required=True, description="List team members", category="MEMBER")

    # APP
    registry.register("APP.REGISTER", app_register, AppRegisterParams, auth_required=True, permissions=["app.register"], description="Register a new application", category="APP")
    registry.register("APP.GET", app_get, AppGetParams, auth_required=True, description="Get app info", category="APP")
    registry.register("APP.UPDATE", app_update, AppUpdateParams, auth_required=True, permissions=["app.manage"], description="Update application", category="APP")
    registry.register("APP.DELETE", app_delete, AppDeleteParams, auth_required=True, permissions=["app.delete"], description="Delete application", category="APP")
    registry.register("APP.LIST", app_list, auth_required=True, description="List all applications", category="APP")
    registry.register("APP.ROTATE_KEY", app_rotate_key, AppRotateKeyParams, auth_required=True, permissions=["app.manage"], description="Rotate app API key", category="APP")

    # INSTALL
    registry.register("INSTALL.ADD", install_add, InstallAddParams, auth_required=True, description="Install app to team", category="INSTALL")
    registry.register("INSTALL.REMOVE", install_remove, InstallRemoveParams, auth_required=True, description="Uninstall app from team", category="INSTALL")
    registry.register("INSTALL.LIST", install_list, InstallListParams, auth_required=True, description="List team's installed apps", category="INSTALL")
    registry.register("INSTALL.UPDATE_CONFIG", install_update_config, InstallUpdateConfigParams, auth_required=True, description="Update app install configuration", category="INSTALL")

    # ROLE
    registry.register("ROLE.CREATE", role_create, RoleCreateParams, auth_required=True, permissions=["role.manage"], description="Create a new role", category="ROLE")
    registry.register("ROLE.GET", role_get, RoleGetParams, auth_required=True, description="Get role details", category="ROLE")
    registry.register("ROLE.UPDATE", role_update, RoleUpdateParams, auth_required=True, permissions=["role.manage"], description="Update a role", category="ROLE")
    registry.register("ROLE.DELETE", role_delete, RoleDeleteParams, auth_required=True, permissions=["role.manage"], description="Delete a role", category="ROLE")
    registry.register("ROLE.LIST", role_list, RoleListParams, auth_required=True, description="List roles", category="ROLE")

    # PERM
    registry.register("PERM.ASSIGN_ROLE", perm_assign_role, AssignRoleParams, auth_required=True, permissions=["perm.manage"], description="Assign role to user", category="PERM")
    registry.register("PERM.REMOVE_ROLE", perm_remove_role, RemoveRoleParams, auth_required=True, permissions=["perm.manage"], description="Remove role from user", category="PERM")
    registry.register("PERM.CHECK", perm_check, CheckPermParams, auth_required=True, description="Check if user has permission", category="PERM")
    registry.register("PERM.LIST", perm_list, ListPermsParams, auth_required=True, description="List all permissions", category="PERM")
    registry.register("PERM.USER_PERMS", perm_user_perms, UserPermsParams, auth_required=True, description="Get user's effective permissions", category="PERM")

    # KEY
    registry.register("KEY.CREATE", key_create, ApiKeyCreateParams, auth_required=True, description="Create an API key", category="KEY")
    registry.register("KEY.REVOKE", key_revoke, ApiKeyRevokeParams, auth_required=True, description="Revoke an API key", category="KEY")
    registry.register("KEY.LIST", key_list, ApiKeyListParams, auth_required=True, description="List your API keys", category="KEY")

    # AUDIT
    registry.register("AUDIT.LIST", audit_list, AuditListParams, auth_required=True, permissions=["audit.read"], description="List audit log entries", category="AUDIT")
    registry.register("AUDIT.EXPORT", audit_export, AuditExportParams, auth_required=True, permissions=["audit.export"], description="Export audit log", category="AUDIT")

    # SYS
    registry.register("SYS.HEALTH", sys_health, auth_required=False, description="Health check", category="SYS")
    registry.register("SYS.INFO", sys_info, auth_required=False, description="System info", category="SYS")
    registry.register("SYS.COMMANDS", sys_commands, auth_required=False, description="List all available commands with schemas", category="SYS")
    registry.register("SYS.SEED", sys_seed, auth_required=True, permissions=["sys.admin"], description="Seed default permissions, roles, and superadmin", category="SYS")
    registry.register("SYS.METRICS", sys_metrics, auth_required=True, permissions=["sys.admin"], description="Get system-wide metrics", category="SYS")

    # LICENSE
    registry.register("LICENSE.CREATE", license_create, LicenseCreateParams, auth_required=True, permissions=["license.manage"], description="Create a license key for a product", category="LICENSE")
    registry.register("LICENSE.VALIDATE", license_validate, LicenseValidateParams, auth_required=False, description="Validate a license key (called by apps)", category="LICENSE")
    registry.register("LICENSE.REVOKE", license_revoke, LicenseRevokeParams, auth_required=True, permissions=["license.manage"], description="Revoke a license key", category="LICENSE")
    registry.register("LICENSE.ACTIVATE", license_activate, LicenseActivateParams, auth_required=False, description="Activate a license on a machine (called by apps)", category="LICENSE")
    registry.register("LICENSE.DEACTIVATE", license_deactivate, LicenseDeactivateParams, auth_required=False, description="Deactivate a license on a machine (called by apps)", category="LICENSE")
    registry.register("LICENSE.GET", license_get, LicenseGetParams, auth_required=True, description="Get license details", category="LICENSE")
    registry.register("LICENSE.LIST", license_list, LicenseListParams, auth_required=True, description="List your licenses", category="LICENSE")
    registry.register("LICENSE.LIST_ALL", license_list_all, LicenseListParams, auth_required=True, permissions=["license.manage"], description="List all licenses (admin)", category="LICENSE")
    registry.register("LICENSE.TRANSFER", license_transfer, LicenseTransferParams, auth_required=True, description="Transfer a license to another user", category="LICENSE")

    # PRODUCT
    registry.register("PRODUCT.CREATE", product_create, ProductCreateParams, auth_required=True, permissions=["product.manage"], description="Create a product listing", category="PRODUCT")
    registry.register("PRODUCT.UPDATE", product_update, ProductUpdateParams, auth_required=True, permissions=["product.manage"], description="Update product details", category="PRODUCT")
    registry.register("PRODUCT.GET", product_get, ProductGetParams, auth_required=False, description="Get product info (public)", category="PRODUCT")
    registry.register("PRODUCT.LIST", product_list, ProductListParams, auth_required=False, description="List products (public catalog)", category="PRODUCT")
    registry.register("PRODUCT.DELETE", product_delete, ProductDeleteParams, auth_required=True, permissions=["product.manage"], description="Delete a product", category="PRODUCT")
    registry.register("PRODUCT.PUBLISH_UPDATE", product_publish_update, PublishUpdateParams, auth_required=True, permissions=["product.manage"], description="Publish a new version update", category="PRODUCT")
    registry.register("PRODUCT.STATS", product_stats, ProductStatsParams, auth_required=True, permissions=["product.manage"], description="Get product sales/usage stats", category="PRODUCT")


    # DOWNLOAD
    registry.register("DOWNLOAD.GET", download_get, DownloadGetParams, auth_required=True, description="Get download URL for a licensed product", category="DOWNLOAD")
    registry.register("DOWNLOAD.LIST", download_list, DownloadListParams, auth_required=True, description="List download history", category="DOWNLOAD")

    # WEBAUTHN
    registry.register("WEBAUTHN.REGISTER_OPTIONS", webauthn_register_options, WebAuthnRegisterOptionsParams, auth_required=True, description="Generate WebAuthn/FIDO2 registration options", category="WEBAUTHN")
    registry.register("WEBAUTHN.REGISTER_VERIFY", webauthn_register_verify, WebAuthnRegisterVerifyParams, auth_required=True, description="Verify WebAuthn registration response", category="WEBAUTHN")
    registry.register("WEBAUTHN.LOGIN_OPTIONS", webauthn_login_options, WebAuthnLoginOptionsParams, auth_required=False, description="Generate WebAuthn authentication options", category="WEBAUTHN")
    registry.register("WEBAUTHN.LOGIN_VERIFY", webauthn_login_verify, WebAuthnLoginVerifyParams, auth_required=False, description="Verify WebAuthn authentication assertion", category="WEBAUTHN")
    registry.register("WEBAUTHN.LIST_CREDENTIALS", webauthn_list_credentials, auth_required=True, description="List registered passkeys/security keys", category="WEBAUTHN")
    registry.register("WEBAUTHN.REVOKE", webauthn_revoke, WebAuthnRevokeParams, auth_required=True, description="Revoke a WebAuthn credential", category="WEBAUTHN")

    # FLAGS
    registry.register("FLAGS.CREATE", flag_create, FlagCreateParams, auth_required=True, permissions=["sys.admin"], description="Create a feature flag", category="FLAGS")
    registry.register("FLAGS.LIST", flag_list, auth_required=True, description="List feature flags", category="FLAGS")
    registry.register("FLAGS.EVALUATE", flag_evaluate, FlagEvaluateParams, auth_required=True, description="Evaluate a feature flag for a user", category="FLAGS")
    registry.register("FLAGS.UPDATE", flag_update, FlagUpdateParams, auth_required=True, permissions=["sys.admin"], description="Update a feature flag", category="FLAGS")
    registry.register("FLAGS.DELETE", flag_delete, FlagDeleteParams, auth_required=True, permissions=["sys.admin"], description="Delete a feature flag", category="FLAGS")
    registry.register("FLAGS.OVERRIDE", flag_override, FlagOverrideParams, auth_required=True, permissions=["sys.admin"], description="Set a flag override for a user or team", category="FLAGS")

    # WEBHOOK
    registry.register("WEBHOOK.REGISTER", webhook_register, WebhookRegisterParams, auth_required=True, permissions=["sys.admin"], description="Register a webhook endpoint", category="WEBHOOK")
    registry.register("WEBHOOK.LIST", webhook_list, auth_required=True, permissions=["sys.admin"], description="List webhook endpoints", category="WEBHOOK")
    registry.register("WEBHOOK.DELETE", webhook_delete, WebhookDeleteParams, auth_required=True, permissions=["sys.admin"], description="Delete a webhook endpoint", category="WEBHOOK")
    registry.register("WEBHOOK.DELIVERIES", webhook_deliveries, WebhookDeliveriesParams, auth_required=True, permissions=["sys.admin"], description="List webhook deliveries", category="WEBHOOK")

    # SESSION
    registry.register("SESSION.LIST", session_list, SessionListParams, auth_required=True, description="List active sessions", category="SESSION")
    registry.register("SESSION.REVOKE", session_revoke, SessionRevokeParams, auth_required=True, description="Revoke a specific session", category="SESSION")
    registry.register("SESSION.REVOKE_ALL", session_revoke_all, SessionRevokeAllParams, auth_required=True, description="Revoke all sessions except specified", category="SESSION")

    # SAML
    registry.register("SAML.METADATA", saml_metadata, SAMLMetadataParams, auth_required=False, description="Generate SAML SP metadata XML", category="SAML")
    registry.register("SAML.LOGIN", saml_login_initiate, SAMLLoginParams, auth_required=False, description="Initiate SAML SSO login (redirect to IdP)", category="SAML")
    registry.register("SAML.ACS", saml_acs_handler, SAMLAcsParams, auth_required=False, description="Process SAML assertion response from IdP", category="SAML")
    registry.register("SAML.SLO", saml_slo_handler, SAMLSloParams, auth_required=True, description="Initiate SAML Single Logout", category="SAML")
    registry.register("SAML.CONFIG_GET", saml_config_get_handler, SAMLConfigGetParams, auth_required=True, permissions=["sys.admin"], description="Get SAML SSO configuration for an app", category="SAML")
    registry.register("SAML.CONFIG_UPDATE", saml_config_update_handler, SAMLConfigUpdateParams, auth_required=True, permissions=["sys.admin"], description="Create or update SAML SSO configuration", category="SAML")


# ── MFA HANDLERS ─────────────────────────────────────────────────────────────

import services.mfa as mfa_svc


async def mfa_setup(db, user, **params):
    return await mfa_svc.setup_mfa(db, user)

async def mfa_verify(db, user, **params):
    return await mfa_svc.verify_mfa(db, user, params["code"])

async def mfa_disable(db, user, **params):
    return await mfa_svc.disable_mfa(db, user, params["code"])

async def mfa_validate(db, user, **params):
    u = await mfa_svc.validate_mfa(db, params["mfa_token"], params["code"])
    # The same session path as every other sign-in: a session-bound access
    # token, the session cap, custom claims and the sign-in alert (BAS-032, BAS-037).
    tokens = await auth_svc.create_login_session(db, u)
    return {"access_token": tokens["access_token"], "refresh_token": tokens["refresh_token"],
            "token_type": "bearer", "user": _user_dict(u)}


# ── SOCIAL AUTH HANDLERS ─────────────────────────────────────────────────────

import services.social_auth as social_svc


async def social_auth_url(db, user, **params):
    provider = params["provider"].lower()
    redirect_uri = params["redirect_uri"]
    if provider == "google":
        url = social_svc.get_google_auth_url(redirect_uri)
    elif provider == "github":
        url = social_svc.get_github_auth_url(redirect_uri)
    else:
        from utils.errors import ValidationError as VE
        raise VE(f"Unsupported provider: {provider}")
    return {"auth_url": url, "provider": provider}

async def social_callback(db, user, **params):
    provider = params["provider"].lower()
    code = params["code"]
    redirect_uri = params["redirect_uri"]
    if provider == "google":
        result = await social_svc.google_callback(db, code, redirect_uri)
    elif provider == "github":
        result = await social_svc.github_callback(db, code, redirect_uri)
    else:
        from utils.errors import ValidationError as VE
        raise VE(f"Unsupported provider: {provider}")
    return _serialize_result(result)


# ── MAGIC LINK HANDLERS ──────────────────────────────────────────────────────

import services.magic_link as magic_svc


async def magic_link_send(db, user, **params):
    token = magic_svc.generate_magic_link(params["email"])
    from config import get_settings as _gs
    response = {"email": params["email"], "sent": True, "expires_in_minutes": 15}
    # Only expose token in debug mode (for testing)
    if _gs().debug:
        response["token"] = token
    return response

async def magic_link_verify(db, user, **params):
    result = await magic_svc.verify_magic_link(db, params["token"])
    return _serialize_result(result)


# ── EMAIL OTP HANDLERS ───────────────────────────────────────────────────────

import services.email_otp as otp_svc


async def email_otp_send(db, user, **params):
    import asyncio

    import services.email_sender as _email_sender
    code = await otp_svc.create_otp(db, params["email"])
    # Actually deliver the code (mirrors the REST /auth/otp/request route).
    # send_otp_email is synchronous, so run it off the event loop.
    await asyncio.to_thread(_email_sender.send_otp_email, params["email"], code)
    from config import get_settings as _gs
    response = {"email": params["email"], "otp_sent": True}
    # Only expose OTP code in debug mode (for testing)
    if _gs().debug:
        response["code"] = code
    return response

async def email_otp_login(db, user, **params):
    result = await otp_svc.otp_login(db, params["email"], params["code"])
    return _serialize_result(result)


# ── GUEST AUTH HANDLERS ──────────────────────────────────────────────────────

import services.guest_auth as guest_svc
import services.guest_conversion as guest_conv_svc


async def guest_create(db, user, **params):
    return guest_svc.create_guest_token()

async def guest_convert(db, user, **params):
    result = await guest_conv_svc.convert_guest_to_user(
        db, params["guest_token"], params["email"],
        params["username"], params["password"],
        display_name=params.get("display_name"),
    )
    return _serialize_result(result)


# ── ENTITLEMENT HANDLERS ─────────────────────────────────────────────────────

import services.entitlements as ent_svc


async def entitlement_check(db, user, **params):
    uid = _self_or_admin_uid(user, params)
    return await ent_svc.check_entitlement(db, uid, params["product_id"], params["feature_key"])

async def entitlement_list(db, user, **params):
    items = await ent_svc.list_entitlements(db, params["product_id"], tier=params.get("tier"))
    return {"entitlements": items, "total": len(items)}

async def entitlement_set(db, user, **params):
    return await ent_svc.set_entitlement(
        db, params["product_id"], params["feature_key"], params["tier"],
        enabled=params.get("enabled", True),
        limit_value=params.get("limit_value"),
        description=params.get("description"),
    )

async def entitlement_override(db, user, **params):
    return await ent_svc.set_user_override(
        db, params["user_id"], params["feature_key"],
        enabled=params.get("enabled", True),
        limit_value=params.get("limit_value"),
        reason=params.get("reason"),
    )


async def _require_license_owner(db, user, license_id):
    """Owner-or-superadmin guard for license-scoped commands. Returns the license,
    or raises NotFoundError (404, no existence oracle) if the caller doesn't own it.
    SECURITY: license-scoped commands are registered without a permissions=
    gate (self-service), so the dispatcher's permission loop does NOT run —
    without this in-handler ownership check any authenticated user could act
    on ANY tenant's licence."""
    lic = await license_svc.get_license(db, license_id)
    if not getattr(user, "is_superadmin", False) and str(getattr(lic, "user_id", "")) != str(user.id):
        raise NotFoundError("License", license_id)
    return lic


# ── CONSENT HANDLERS ─────────────────────────────────────────────────────────

import services.consent as consent_svc


async def consent_create_type(db, user, **params):
    return await consent_svc.create_consent_type(
        db, params["code"], params["name"],
        description=params.get("description", ""),
        required=params.get("required", False),
    )

async def consent_list_types(db, user, **params):
    items = await consent_svc.list_consent_types(db)
    return {"consent_types": items, "total": len(items)}

async def consent_record(db, user, **params):
    return await consent_svc.record_consent(
        db, str(user.id), params["consent_code"], params["granted"],
    )

async def consent_get_user(db, user, **params):
    uid = _self_or_admin_uid(user, params)
    items = await consent_svc.get_user_consents(db, uid)
    return {"consents": items}


# ── GDPR HANDLERS ────────────────────────────────────────────────────────────

import services.gdpr as gdpr_svc


async def gdpr_export(db, user, **params):
    return await gdpr_svc.export_user_data(db, params["user_id"])

async def gdpr_anonymize(db, user, **params):
    return await gdpr_svc.anonymize_user(db, params["user_id"])

async def gdpr_purge(db, user, **params):
    return await gdpr_svc.purge_expired_data(db)


# ── CONFIG MANAGEMENT HANDLERS ───────────────────────────────────────────────

import services.config_manager as config_svc


class ConfigImportParams(BaseModel):
    config: dict
    merge: bool = True

async def config_export(db, user, **params):
    return await config_svc.export_config(db)

async def config_import(db, user, **params):
    return await config_svc.import_config(db, params["config"], merge=params.get("merge", True))


# ── DATA RETENTION HANDLERS ──────────────────────────────────────────────────

import services.data_retention as retention_svc


async def retention_purge(db, user, **params):
    audits = await retention_svc.purge_old_audit_logs(db, params.get("audit_days", 90))
    sessions = await retention_svc.purge_old_sessions(db, params.get("session_days", 60))
    return {"purged_audit_logs": audits, "purged_sessions": sessions}

async def retention_stats(db, user, **params):
    return await retention_svc.get_retention_stats(db)


# ── UPDATE SYSTEM HANDLERS ───────────────────────────────────────────────────

import services.updates as updates_svc


class UpdateCheckParams(BaseModel):
    app_identifier: str
    current_version: str
    platform: str = "windows"
    user_id: str | None = None

class UpdatePublishParams(BaseModel):
    app_id: str
    version: str
    platform: str = "windows"
    download_url: str = ""
    changelog: str | None = None
    release_notes: str | None = None
    file_size: int | None = None
    sha256: str | None = None
    is_prerelease: bool = False
    rollout_percentage: int = 100

class UpdateRollbackParams(BaseModel):
    version_id: str

class UpdateRolloutParams(BaseModel):
    version_id: str
    percentage: int

async def update_check(db, user, **params):
    return await updates_svc.check_update(
        db, params["app_identifier"], params["current_version"],
        platform=params.get("platform", "windows"),
        user_id=params.get("user_id"),
    )

async def update_publish(db, user, **params):
    v = await updates_svc.publish_version(
        db, params["app_id"], params["version"],
        platform=params.get("platform", "windows"),
        download_url=params.get("download_url", ""),
        changelog=params.get("changelog"),
        release_notes=params.get("release_notes"),
        file_size=params.get("file_size"),
        sha256=params.get("sha256"),
        is_prerelease=params.get("is_prerelease", False),
        rollout_percentage=params.get("rollout_percentage", 100),
    )
    return {
        "id": v.id, "app_id": v.app_id, "version": v.version,
        "platform": v.platform, "download_url": v.download_url,
        "rollout_percentage": v.rollout_percentage,
        "is_prerelease": v.is_prerelease,
        "created_at": v.created_at.isoformat() if v.created_at else None,
    }

async def update_rollback(db, user, **params):
    return await updates_svc.rollback_version(db, params["version_id"])

async def update_rollout(db, user, **params):
    return await updates_svc.set_rollout_percentage(db, params["version_id"], params["percentage"])


register_all_commands()


# ── REGISTER EXTENDED COMMANDS ───────────────────────────────────────────────

def register_extended_commands():
    # MFA
    registry.register("MFA.SETUP", mfa_setup, MFASetupParams, auth_required=True, description="Setup TOTP MFA (generates QR code)", category="MFA")
    registry.register("MFA.VERIFY", mfa_verify, MFAVerifyParams, auth_required=True, description="Verify TOTP code to enable MFA", category="MFA")
    registry.register("MFA.DISABLE", mfa_disable, MFADisableParams, auth_required=True, description="Disable MFA (requires valid code)", category="MFA")
    registry.register("MFA.VALIDATE", mfa_validate, MFAValidateParams, auth_required=False, description="Validate MFA token + TOTP code during login", category="MFA")

    # SOCIAL
    registry.register("SOCIAL.AUTH_URL", social_auth_url, SocialAuthUrlParams, auth_required=False, description="Get OAuth authorization URL for a provider", category="SOCIAL")
    registry.register("SOCIAL.CALLBACK", social_callback, SocialCallbackParams, auth_required=False, description="Exchange OAuth callback code for session tokens", category="SOCIAL")

    # MAGIC_LINK
    registry.register("MAGIC_LINK.SEND", magic_link_send, MagicLinkSendParams, auth_required=False, description="Generate a passwordless magic link", category="MAGIC_LINK")
    registry.register("MAGIC_LINK.VERIFY", magic_link_verify, MagicLinkVerifyParams, auth_required=False, description="Verify magic link and create session", category="MAGIC_LINK")

    # EMAIL_OTP
    registry.register("EMAIL_OTP.SEND", email_otp_send, EmailOTPSendParams, auth_required=False, description="Send a one-time password via email", category="EMAIL_OTP")
    registry.register("EMAIL_OTP.LOGIN", email_otp_login, EmailOTPLoginParams, auth_required=False, description="Passwordless login via email OTP", category="EMAIL_OTP")

    # GUEST
    registry.register("GUEST.CREATE", guest_create, auth_required=False, description="Create an anonymous guest session", category="GUEST")
    registry.register("GUEST.CONVERT", guest_convert, GuestConvertParams, auth_required=False, description="Convert guest session to registered user", category="GUEST")


    # ENTITLEMENT
    registry.register("ENTITLEMENT.CHECK", entitlement_check, EntitlementCheckParams, auth_required=True, description="Check feature entitlement for a user", category="ENTITLEMENT")
    registry.register("ENTITLEMENT.LIST", entitlement_list, EntitlementListParams, auth_required=True, description="List entitlements for a product", category="ENTITLEMENT")
    registry.register("ENTITLEMENT.SET", entitlement_set, EntitlementSetParams, auth_required=True, permissions=["product.manage"], description="Create/update an entitlement", category="ENTITLEMENT")
    registry.register("ENTITLEMENT.OVERRIDE", entitlement_override, EntitlementOverrideParams, auth_required=True, permissions=["product.manage"], description="Set per-user entitlement override", category="ENTITLEMENT")


    # CONSENT
    registry.register("CONSENT.CREATE_TYPE", consent_create_type, ConsentCreateTypeParams, auth_required=True, permissions=["sys.admin"], description="Create a consent type", category="CONSENT")
    registry.register("CONSENT.LIST_TYPES", consent_list_types, ConsentListTypesParams, auth_required=True, description="List all consent types", category="CONSENT")
    registry.register("CONSENT.RECORD", consent_record, ConsentRecordParams, auth_required=True, description="Record a consent decision", category="CONSENT")
    registry.register("CONSENT.GET_USER", consent_get_user, ConsentGetUserParams, auth_required=True, description="Get user's consent decisions", category="CONSENT")

    # GDPR
    registry.register("GDPR.EXPORT", gdpr_export, GDPRExportParams, auth_required=True, permissions=["sys.admin"], description="Export user data (GDPR portability)", category="GDPR")
    registry.register("GDPR.ANONYMIZE", gdpr_anonymize, GDPRAnonymizeParams, auth_required=True, permissions=["sys.admin"], description="Anonymize user PII (GDPR erasure)", category="GDPR")
    registry.register("GDPR.PURGE", gdpr_purge, GDPRPurgeParams, auth_required=True, permissions=["sys.admin"], description="Purge expired data per retention policy", category="GDPR")

    # CONFIG (extends SYS category)
    registry.register("SYS.EXPORT_CONFIG", config_export, auth_required=True, permissions=["sys.admin"], description="Export all configuration as JSON", category="SYS")
    registry.register("SYS.IMPORT_CONFIG", config_import, ConfigImportParams, auth_required=True, permissions=["sys.admin"], description="Import configuration from JSON", category="SYS")

    # RETENTION
    registry.register("RETENTION.PURGE", retention_purge, RetentionPurgeParams, auth_required=True, permissions=["sys.admin"], description="Purge old audit logs and sessions", category="RETENTION")
    registry.register("RETENTION.STATS", retention_stats, RetentionStatsParams, auth_required=True, permissions=["sys.admin"], description="Get data retention statistics", category="RETENTION")

    # UPDATE
    registry.register("UPDATE.CHECK", update_check, UpdateCheckParams, auth_required=False, description="Check for app updates (called by desktop apps)", category="UPDATE")
    registry.register("UPDATE.PUBLISH", update_publish, UpdatePublishParams, auth_required=True, permissions=["product.manage"], description="Publish a new app version", category="UPDATE")
    registry.register("UPDATE.ROLLBACK", update_rollback, UpdateRollbackParams, auth_required=True, permissions=["product.manage"], description="Rollback a published version", category="UPDATE")
    registry.register("UPDATE.SET_ROLLOUT", update_rollout, UpdateRolloutParams, auth_required=True, permissions=["product.manage"], description="Set rollout percentage for staged release", category="UPDATE")


register_extended_commands()


# ─── Batch 1: Stub completion commands (Session 10) ─────────────

class UserMetadataSetParams(BaseModel):
    user_id: str
    key: str
    value: str = ""

class UserMetadataGetParams(BaseModel):
    user_id: str

class RoleEvaluateParams(BaseModel):
    user_id: str
    role_id: str


async def user_metadata_set(db, user, **params):
    from utils.errors import ForbiddenError
    if params["user_id"] != str(user.id) and not getattr(user, "is_superadmin", False):
        raise ForbiddenError("Cannot set metadata for another user")
    from services.user_metadata import merge_user_metadata
    return await merge_user_metadata(db, params["user_id"], {params["key"]: params.get("value", "")})

async def user_metadata_get(db, user, **params):
    from utils.errors import ForbiddenError
    if params["user_id"] != str(user.id) and not getattr(user, "is_superadmin", False):
        raise ForbiddenError("Cannot get metadata for another user")
    from services.user_metadata import get_metadata
    return await get_metadata(db, params["user_id"])

async def domain_verify(db, user, **params):
    from services.domain_verification import check_verification
    return await check_verification(db, params["org_id"], params["domain"])

async def domain_create(db, user, **params):
    from services.domain_verification import create_verification
    return await create_verification(db, params["org_id"], params["domain"])

async def token_rotate(db, user, **params):
    from services.token_rotation import rotate_token
    from utils.security import create_refresh_token
    # Rotation mints a NEW refresh token, marks the old one used, and returns the
    # new token to the caller (the service requires the new token to hash + store).
    new_token = create_refresh_token(user.id)
    result = await rotate_token(db, params["old_token"], new_token)
    if result.get("rotated"):
        result["refresh_token"] = new_token
    return result

async def token_revoke_family(db, user, **params):
    from services.token_rotation import _revoke_family
    revoked = await _revoke_family(db, params["family_id"])
    return {"revoked": revoked, "family_id": params["family_id"]}

registry.register("USER.SET_METADATA", user_metadata_set, UserMetadataSetParams, auth_required=True, description="Set user metadata key-value", category="USER")
registry.register("USER.GET_METADATA", user_metadata_get, UserMetadataGetParams, auth_required=True, description="Get all metadata for a user", category="USER")
registry.register("DOMAIN.CREATE", domain_create, DomainCreateParams, auth_required=True, permissions=["sys.admin"], description="Create domain verification challenge", category="DOMAIN")
registry.register("DOMAIN.VERIFY", domain_verify, DomainVerifyParams, auth_required=True, permissions=["sys.admin"], description="Trigger DNS verification for a domain", category="DOMAIN")
registry.register("TOKEN.ROTATE", token_rotate, TokenRotateParams, auth_required=True, description="Rotate refresh token (reuse detection)", category="TOKEN")
registry.register("TOKEN.REVOKE_FAMILY", token_revoke_family, TokenRevokeFamilyParams, auth_required=True, description="Revoke all tokens in a family", category="TOKEN")
# ROLE.EVALUATE_CONDITIONS removed 2026-06-09: never implemented — its handler
# imported a nonexistent services.access_control.evaluate_role_conditions and
# ImportError'd on every call (no role-condition data model exists). Dropped
# rather than ship a dead/fake command.


# ─── Batch 1 A++ push: profile / SMS / HIBP / RSA license ─────────────
from pydantic import BaseModel


class RSALicenseSignParams(BaseModel):
    license_key: str
    product_id: str
    user_id: str
    expires_at: str
    machine_fingerprint: str
    private_key_pem: str

async def profile_get_steps(db, user, **params):
    from routers.progressive_profile import _get_steps
    return {"steps": _get_steps(user)}

async def profile_next_step(db, user, **params):
    from routers.progressive_profile import _get_steps
    steps = _get_steps(user)
    step = next((s for s in steps if not s["completed"]), None)
    return {"next_step": step, "complete": step is None}

async def profile_complete_step(db, user, **params):
    from routers.progressive_profile import _STEP_DEFINITIONS, _get_steps, _progress, _save_step
    from utils.errors import NotFoundError
    step_id = params["step_id"]
    defn = next((d for d in _STEP_DEFINITIONS if d["step_id"] == step_id), None)
    if defn is None:
        raise NotFoundError("ProfileStep", str(step_id))
    _save_step(user, defn["step_name"], params.get("value"))
    await db.flush()
    await db.commit()
    steps = _get_steps(user)
    step_state = next(s for s in steps if s["step_id"] == step_id)
    return {"step": step_state, "progress": _progress(steps)}

async def sms_send_code(db, user, **params):
    import services.sms_mfa as sms_svc
    result = await sms_svc.send_code(db, user.id, phone_number=params.get("phone_number"))
    await db.commit()
    return result

async def sms_verify_code(db, user, **params):
    import services.sms_mfa as sms_svc
    verified = await sms_svc.verify_code(db, user.id, params.get("code") or "")
    await db.commit()
    return {"verified": verified}

async def hibp_check_password(db, user, **params):
    from services.haveibeenpwned import check_password
    return (await check_password(params["password"])).to_dict()

async def license_rsa_sign(db, user, **params):
    from services.license_crypto import rsa_sign_license
    token = rsa_sign_license({
        "license_key": params["license_key"],
        "product_id": params["product_id"],
        "user_id": params["user_id"],
        "expires_at": params["expires_at"],
        "machine_fingerprint": params["machine_fingerprint"],
    }, params["private_key_pem"])
    return {"token": token}

registry.register("PROFILE.GET_STEPS", profile_get_steps, auth_required=True, description="List progressive profile steps", category="PROFILE")
registry.register("PROFILE.NEXT_STEP", profile_next_step, auth_required=True, description="Get next incomplete profile step", category="PROFILE")
registry.register("PROFILE.COMPLETE_STEP", profile_complete_step, ProfileCompleteStepParams, auth_required=True, description="Complete a progressive profile step", category="PROFILE")
registry.register("SMS.SEND_CODE", sms_send_code, SMSCodeParams, auth_required=False, description="Send SMS auth code", category="SMS")
registry.register("SMS.VERIFY_CODE", sms_verify_code, SMSCodeParams, auth_required=False, description="Verify SMS auth code", category="SMS")
registry.register("SECURITY.HIBP_CHECK", hibp_check_password, HIBPCheckParams, auth_required=False, description="Check password in HaveIBeenPwned", category="SECURITY")
registry.register("LICENSE.RSA_SIGN", license_rsa_sign, RSALicenseSignParams, auth_required=True, permissions=["product.manage"], description="Create RSA-signed offline license token", category="LICENSE")


class LicenseRSAVerifyParams(BaseModel):
    token: str
    public_key_pem: str

async def security_geo_validate(db, user, **params):
    from routers.security_tools import GeoValidateRequest, geo_validate
    return await geo_validate(GeoValidateRequest(**params))


async def license_rsa_verify(db, user, **params):
    from services.license_crypto import rsa_verify_license
    payload = rsa_verify_license(params["token"], params["public_key_pem"])
    return {"valid": payload is not None, "payload": payload}

registry.register("SECURITY.GEO_VALIDATE", security_geo_validate, GeoValidateParams, auth_required=False, description="Validate session IP geography", category="SECURITY")
registry.register("LICENSE.RSA_VERIFY", license_rsa_verify, LicenseRSAVerifyParams, auth_required=False, description="Verify RSA-signed offline license token", category="LICENSE")


# ─── SYS / AUDIT admin commands (18 new) ────────────────────────────────────
from schemas.audit import (
    ArchiveAuditParams,
    GetRetentionParams,
    PurgeAuditParams,
    SetRetentionParams,
)
from schemas.system_admin import (
    AddReadReplicaParams,
    BackupCreateParams,
    BackupDeleteParams,
    BackupListParams,
    BackupRestoreParams,
    DbExportParams,
    DbImportParams,
    DbMigrateParams,
    DbStatusParams,
    DbSwitchBackendParams,
    ListReadReplicasParams,
    MigrateBackendParams,
    RemoveReadReplicaParams,
    RotateSigningKeyParams,
    TestEmailParams,
)


def _user_id(user) -> str | None:
    if user is None:
        return None
    return getattr(user, "id", None) or (user.get("id") if isinstance(user, dict) else None)


# -- SYS handlers --------------------------------------------------------------

async def sys_test_email(db, user, **params):
    from services.email_sender import send_test_email
    return send_test_email(
        to=params["to"],
        subject=params.get("subject"),
        body=params.get("body"),
    )


async def sys_rotate_signing_key(db, user, **params):
    from services.jwt_keys import rotate_signing_key
    if not params.get("confirm", False):
        return {"rotated": False, "message": "Pass confirm=true to rotate the signing key."}
    result = rotate_signing_key(reason=params.get("reason"))
    return {"rotated": True, **result}


async def sys_db_status(db, user, **params):
    from services.db_admin import db_status
    return await db_status(db, include_tables=params.get("include_tables", True))


async def sys_db_migrate(db, user, **params):
    from services.db_admin import db_migrate
    return await db_migrate(
        target=params.get("target", "head"),
        dry_run=params.get("dry_run", True),
    )


async def sys_db_switch_backend(db, user, **params):
    from services.db_admin import db_switch_backend
    return await db_switch_backend(
        backend=params["backend"],
        connection_url=params["connection_url"],
        validate_only=params.get("validate_only", True),
    )


async def sys_backup_create(db, user, **params):
    from services.backup import create_backup
    return await create_backup(
        db,
        name=params.get("name"),
        notes=params.get("notes"),
        created_by=_user_id(user),
    )


async def sys_backup_restore(db, user, **params):
    from services.backup import restore_backup
    return await restore_backup(
        db,
        name=params["name"],
        confirm=params.get("confirm", False),
    )


async def sys_backup_list(db, user, **params):
    from services.backup import list_backups
    items = await list_backups(
        db,
        limit=params.get("limit", 100),
        backend=params.get("backend"),
    )
    return {"items": items, "total": len(items)}


async def sys_backup_delete(db, user, **params):
    from services.backup import delete_backup
    return await delete_backup(
        db,
        name=params["name"],
        confirm=params.get("confirm", False),
    )


async def sys_db_export(db, user, **params):
    from services.db_admin import export_db
    return await export_db(
        db,
        format=params.get("format", "json"),
        tables=params.get("tables"),
        output_path=params.get("output_path"),
    )


async def sys_db_import(db, user, **params):
    from services.db_admin import import_db
    return await import_db(
        db,
        source_path=params["source_path"],
        format=params.get("format", "json"),
        merge=params.get("merge", True),
        dry_run=params.get("dry_run", True),
    )


async def sys_migrate_backend(db, user, **params):
    from services.db_admin import migrate_backend
    return await migrate_backend(
        db,
        target_backend=params["target_backend"],
        target_connection_url=params["target_connection_url"],
        include_audit=params.get("include_audit", False),
        dry_run=params.get("dry_run", True),
    )


async def sys_add_read_replica(db, user, **params):
    from services.read_replicas import add_replica
    return await add_replica(
        db,
        label=params["label"],
        connection_url=params["connection_url"],
        region=params.get("region"),
        weight=params.get("weight", 1),
    )


async def sys_list_read_replicas(db, user, **params):
    from services.read_replicas import list_replicas
    items = await list_replicas(db, include_inactive=params.get("include_inactive", False))
    return {"items": items, "total": len(items)}


async def sys_remove_read_replica(db, user, **params):
    from services.read_replicas import remove_replica
    return await remove_replica(db, label=params["label"])


# -- AUDIT handlers -----------------------------------------------------------

async def audit_set_retention(db, user, **params):
    from services.audit_retention import set_retention
    return await set_retention(
        db,
        retention_days=params["retention_days"],
        category=params.get("category"),
        archive_to=params.get("archive_to", "none"),
        archive_target=params.get("archive_target"),
        updated_by=_user_id(user),
    )


async def audit_get_retention(db, user, **params):
    from services.audit_retention import get_retention
    return await get_retention(db, category=params.get("category"))


async def audit_archive(db, user, **params):
    from services.audit_retention import archive_audit
    return await archive_audit(
        db,
        older_than_days=params.get("older_than_days"),
        category=params.get("category"),
        dry_run=params.get("dry_run", True),
        max_rows=params.get("max_rows", 10000),
    )


async def audit_purge(db, user, **params):
    from services.audit_retention import purge_audit
    return await purge_audit(
        db,
        older_than_days=params.get("older_than_days"),
        category=params.get("category"),
        include_archive=params.get("include_archive", False),
        confirm_token=params["confirm_token"],
        dry_run=params.get("dry_run", True),
    )


# -- Registration --------------------------------------------------------------

registry.register("SYS.TEST_EMAIL", sys_test_email, TestEmailParams, auth_required=True, permissions=["sys.admin"], description="Send a test email via the configured SMTP relay", category="SYS")
registry.register("SYS.ROTATE_SIGNING_KEY", sys_rotate_signing_key, RotateSigningKeyParams, auth_required=True, permissions=["sys.admin"], description="Rotate the JWT signing keypair", category="SYS")
registry.register("SYS.DB_STATUS", sys_db_status, DbStatusParams, auth_required=True, permissions=["sys.admin"], description="Return current DB backend, connection state, table count, and version", category="SYS")
registry.register("SYS.DB_MIGRATE", sys_db_migrate, DbMigrateParams, auth_required=True, permissions=["sys.admin"], description="Run or plan alembic migrations against the active backend", category="SYS")
registry.register("SYS.DB_SWITCH_BACKEND", sys_db_switch_backend, DbSwitchBackendParams, auth_required=True, permissions=["sys.admin"], description="Validate and optionally swap the active database backend", category="SYS")
registry.register("SYS.BACKUP", sys_backup_create, BackupCreateParams, auth_required=True, permissions=["sys.admin"], description="Create a database backup", category="SYS")
registry.register("SYS.RESTORE", sys_backup_restore, BackupRestoreParams, auth_required=True, permissions=["sys.admin"], description="Restore from a named backup", category="SYS")
registry.register("SYS.LIST_BACKUPS", sys_backup_list, BackupListParams, auth_required=True, permissions=["sys.admin"], description="List registered backups with metadata", category="SYS")
registry.register("SYS.DELETE_BACKUP", sys_backup_delete, BackupDeleteParams, auth_required=True, permissions=["sys.admin"], description="Delete a named backup", category="SYS")
registry.register("SYS.EXPORT_DB", sys_db_export, DbExportParams, auth_required=True, permissions=["sys.admin"], description="Export the database to a portable JSON or SQL dump", category="SYS")
registry.register("SYS.IMPORT_DB", sys_db_import, DbImportParams, auth_required=True, permissions=["sys.admin"], description="Import from a portable export file", category="SYS")
registry.register("SYS.MIGRATE_BACKEND", sys_migrate_backend, MigrateBackendParams, auth_required=True, permissions=["sys.admin"], description="Full migration from one database backend to another", category="SYS")
registry.register("SYS.ADD_READ_REPLICA", sys_add_read_replica, AddReadReplicaParams, auth_required=True, permissions=["sys.admin"], description="Register a read replica connection", category="SYS")
registry.register("SYS.LIST_READ_REPLICAS", sys_list_read_replicas, ListReadReplicasParams, auth_required=True, permissions=["sys.admin"], description="List registered read replicas", category="SYS")
registry.register("SYS.REMOVE_READ_REPLICA", sys_remove_read_replica, RemoveReadReplicaParams, auth_required=True, permissions=["sys.admin"], description="Remove a registered read replica", category="SYS")

registry.register("AUDIT.SET_RETENTION", audit_set_retention, SetRetentionParams, auth_required=True, permissions=["sys.admin"], description="Set audit log retention policy (global or per-category)", category="AUDIT")
registry.register("AUDIT.GET_RETENTION", audit_get_retention, GetRetentionParams, auth_required=True, permissions=["sys.admin"], description="Get current audit retention policies", category="AUDIT")
registry.register("AUDIT.ARCHIVE", audit_archive, ArchiveAuditParams, auth_required=True, permissions=["sys.admin"], description="Archive audit logs older than retention", category="AUDIT")
registry.register("AUDIT.PURGE", audit_purge, PurgeAuditParams, auth_required=True, permissions=["sys.admin"], description="Permanently delete audit logs older than retention", category="AUDIT")

# -- New commands: LICENSE multi-machine, floating, webhook pause/resume, MFA regen, dashboard --

from datetime import UTC

from pydantic import BaseModel as _BaseModel


class ListMachinesParams(_BaseModel):
    license_key: str

class DeactivateMachineParams(_BaseModel):
    license_key: str
    machine_fingerprint: str

class CreateFloatingParams(_BaseModel):
    app_id: str
    seat_count: int = 1
    concurrent_limit: int = 1
    tier: str = "standard"

class CheckoutSeatParams(_BaseModel):
    license_key: str
    machine_fingerprint: str
    label: str | None = None

class ReleaseSeatParams(_BaseModel):
    license_key: str
    machine_fingerprint: str

class ListActiveSeatsParams(_BaseModel):
    license_id: str


class WebhookPauseParams(_BaseModel):
    endpoint_id: str

class WebhookResumeParams(_BaseModel):
    endpoint_id: str

class DashboardStatsParams(_BaseModel):
    pass

async def license_list_machines(db, user, **params):
    from services.license_machines import list_machines
    return {"machines": await list_machines(db, params["license_key"], user)}

async def license_deactivate_machine(db, user, **params):
    from services.license_machines import deactivate_machine
    return await deactivate_machine(db, params["license_key"], params["machine_fingerprint"], user)

async def license_create_floating(db, user, **params):
    from services.floating_license import create_floating_license
    lic = await create_floating_license(db, user_id=user.id, app_id=params["app_id"],
        seat_count=params["seat_count"], concurrent_limit=params["concurrent_limit"],
        tier=params.get("tier", "standard"))
    return {"id": lic.id, "key": lic.key, "seat_count": params["seat_count"],
            "concurrent_limit": params["concurrent_limit"]}

async def license_checkout_seat(db, user, **params):
    from services.floating_license import checkout_seat
    return await checkout_seat(db, params["license_key"], params["machine_fingerprint"],
                               params.get("label"))

async def license_release_seat(db, user, **params):
    from services.floating_license import release_seat
    return await release_seat(db, params["license_key"], params["machine_fingerprint"])

async def license_list_active_seats(db, user, **params):
    from services.floating_license import list_active_seats
    # Owner-or-admin only — otherwise any authed user could enumerate another
    # tenant's active seat holders (machine fingerprints/labels) by license_id.
    await _require_license_owner(db, user, params["license_id"])
    return await list_active_seats(db, params["license_id"])


async def webhook_pause(db, user, **params):
    from services.webhook_service import WebhookService
    ep = await WebhookService.pause_endpoint(db, params["endpoint_id"])
    if not ep:
        from utils.errors import NotFoundError
        raise NotFoundError("WebhookEndpoint", params["endpoint_id"])
    return {"endpoint_id": ep.id, "active": ep.active, "paused": True}

async def webhook_resume(db, user, **params):
    from services.webhook_service import WebhookService
    ep = await WebhookService.resume_endpoint(db, params["endpoint_id"])
    if not ep:
        from utils.errors import NotFoundError
        raise NotFoundError("WebhookEndpoint", params["endpoint_id"])
    return {"endpoint_id": ep.id, "active": ep.active, "paused": False}

async def admin_get_dashboard_stats(db, user, **params):
    from datetime import datetime, timedelta

    from models.audit import AuditLog
    from models.license import License
    from models.user import Session
    from models.user import User as UserModel
    from sqlalchemy import func, select
    now = datetime.now(UTC).replace(tzinfo=None)
    thirty = now - timedelta(days=30)
    total_users = (await db.execute(select(func.count(UserModel.id)))).scalar() or 0
    active_sessions = 0
    try:
        active_sessions = (await db.execute(
            select(func.count(Session.id)).where(Session.revoked == False, Session.expires_at > now)
        )).scalar() or 0
    except Exception:
        logging.getLogger(__name__).debug("ignored error", exc_info=True)
    active_licenses = (await db.execute(select(func.count(License.id)).where(License.status == "active"))).scalar() or 0
    new_users_30d = (await db.execute(select(func.count(UserModel.id)).where(UserModel.created_at >= thirty))).scalar() or 0
    error_30d = 0
    try:
        error_30d = (await db.execute(select(func.count(AuditLog.id)).where(AuditLog.result == "error", AuditLog.created_at >= thirty))).scalar() or 0
    except Exception:
        logging.getLogger(__name__).debug("ignored error", exc_info=True)
    return {"total_users": total_users, "active_sessions": active_sessions,
            "active_licenses": active_licenses, "new_users_30d": new_users_30d,
            "error_events_30d": error_30d}

registry.register("LICENSE.LIST_MACHINES", license_list_machines, ListMachinesParams, auth_required=True, description="List all machines activated for a license", category="LICENSE")
registry.register("LICENSE.DEACTIVATE_MACHINE", license_deactivate_machine, DeactivateMachineParams, auth_required=True, description="Deactivate a specific machine fingerprint from a license", category="LICENSE")
registry.register("LICENSE.CREATE_FLOATING", license_create_floating, CreateFloatingParams, auth_required=True, permissions=["sys.admin"], description="Create a floating (concurrent-use) license", category="LICENSE")
registry.register("LICENSE.CHECKOUT_SEAT", license_checkout_seat, CheckoutSeatParams, auth_required=True, description="Check out a floating seat for a machine", category="LICENSE")
registry.register("LICENSE.RELEASE_SEAT", license_release_seat, ReleaseSeatParams, auth_required=True, description="Release a floating seat back to the pool", category="LICENSE")
registry.register("LICENSE.LIST_ACTIVE_SEATS", license_list_active_seats, ListActiveSeatsParams, auth_required=True, description="List active concurrent seat holders for a floating license", category="LICENSE")
registry.register("WEBHOOK.PAUSE", webhook_pause, WebhookPauseParams, auth_required=True, permissions=["sys.admin"], description="Pause delivery for a webhook endpoint", category="WEBHOOK")
registry.register("WEBHOOK.RESUME", webhook_resume, WebhookResumeParams, auth_required=True, permissions=["sys.admin"], description="Resume delivery for a paused webhook endpoint", category="WEBHOOK")

# ── SERVICE — orchestration registry ──────────────────────────────────────────
import services.infra_manager as _infra_mgr
import services.service_manager as _svc_mgr
from schemas.service import (
    BackupServiceParams,
    CertIssueParams,
    CertRenewParams,
    ConfigTemplateParams,
    HealthDashboardParams,
    LogAggregateParams,
    NetworkCreateParams,
    NetworkDeleteParams,
    RestoreServiceParams,
    SecretAuditParams,
    SecretLeaseParams,
    SecretRotateParams,
    ServiceCanaryParams,
    ServiceConfigGetParams,
    ServiceConfigListParams,
    ServiceConfigSetParams,
    ServiceDepsCheckParams,
    ServiceDiscoverDeregisterParams,
    ServiceDiscoverLookupParams,
    ServiceDiscoverRegisterParams,
    ServiceGetParams,
    ServiceHealthParams,
    ServiceLbSetParams,
    ServiceLogsParams,
    ServiceMeshDisableParams,
    ServiceMeshEnableParams,
    ServiceRegisterParams,
    ServiceResourceSetParams,
    ServiceRestartParams,
    ServiceRollbackParams,
    ServiceStackDefineParams,
    ServiceStartParams,
    ServiceStartStackParams,
    ServiceStatusParams,
    ServiceStopParams,
    ServiceStopStackParams,
    ServiceUnregisterParams,
    ServiceUpdateBluegreenParams,
    ServiceUpdateRollingParams,
    ServiceVersionPinParams,
)


async def service_register(db, user, **p):
    r = await _svc_mgr.register_service(db, **p)
    await db.commit()
    return r

async def service_unregister(db, user, **p):
    r = await _svc_mgr.unregister_service(db, p["name"])
    await db.commit()
    return r

async def service_list(db, user, **p):
    return {"services": await _svc_mgr.list_services(db)}

async def service_get(db, user, **p):
    return await _svc_mgr.get_service_detail(db, p["name"])

async def service_start(db, user, **p):
    r = await _svc_mgr.start_service(db, p["name"])
    await db.commit()
    return r

async def service_stop(db, user, **p):
    r = await _svc_mgr.stop_service(db, p["name"])
    await db.commit()
    return r

async def service_restart(db, user, **p):
    r = await _svc_mgr.restart_service(db, p["name"])
    await db.commit()
    return r

async def service_status(db, user, **p):
    return await _svc_mgr.get_status(db, p["name"])

async def service_health(db, user, **p):
    r = await _svc_mgr.health_check(db, p["name"])
    await db.commit()
    return r

async def service_health_all(db, user, **p):
    r = await _svc_mgr.health_check_all(db)
    await db.commit()
    return {"results": r}

async def service_logs(db, user, **p):
    return await _svc_mgr.get_logs(db, p["name"], p.get("lines", 50))

async def service_config_set(db, user, **p):
    r = await _svc_mgr.config_set(db, p["service_name"], p["key"], p["value"])
    await db.commit()
    return r

async def service_config_get(db, user, **p):
    return await _svc_mgr.config_get(db, p["service_name"], p["key"])

async def service_config_list(db, user, **p):
    return await _svc_mgr.config_list(db, p["service_name"])

async def service_deps_check(db, user, **p):
    return await _svc_mgr.deps_check(db, p["name"])

async def service_start_stack(db, user, **p):
    r = await _svc_mgr.start_stack(db, p["stack_name"])
    await db.commit()
    return {"results": r}

async def service_stop_stack(db, user, **p):
    r = await _svc_mgr.stop_stack(db, p["stack_name"])
    await db.commit()
    return {"results": r}

async def service_stack_define(db, user, **p):
    r = await _svc_mgr.stack_define(db, p["stack_name"], p["services"])
    await db.commit()
    return r

async def service_stack_list(db, user, **p):
    return {"stacks": await _svc_mgr.stack_list(db)}

async def service_version_pin(db, user, **p):
    r = await _svc_mgr.version_pin(db, p["name"], p["version"])
    await db.commit()
    return r

async def service_rollback(db, user, **p):
    r = await _svc_mgr.rollback(db, p["name"])
    await db.commit()
    return r


registry.register("SERVICE.REGISTER", service_register, ServiceRegisterParams, auth_required=True, permissions=["sys.admin"], description="Register a service in the orchestration registry", category="SERVICE")
registry.register("SERVICE.UNREGISTER", service_unregister, ServiceUnregisterParams, auth_required=True, permissions=["sys.admin"], description="Remove a service registration", category="SERVICE")
registry.register("SERVICE.LIST", service_list, None, auth_required=True, description="List all registered services with status", category="SERVICE")
registry.register("SERVICE.GET", service_get, ServiceGetParams, auth_required=True, description="Get details for one service", category="SERVICE")
registry.register("SERVICE.START", service_start, ServiceStartParams, auth_required=True, permissions=["sys.admin"], description="Start a service (runs start_cmd via subprocess, tracks PID)", category="SERVICE")
registry.register("SERVICE.STOP", service_stop, ServiceStopParams, auth_required=True, permissions=["sys.admin"], description="Stop a service (SIGTERM then SIGKILL after 5s)", category="SERVICE")
registry.register("SERVICE.RESTART", service_restart, ServiceRestartParams, auth_required=True, permissions=["sys.admin"], description="Restart a service (stop then start)", category="SERVICE")
registry.register("SERVICE.STATUS", service_status, ServiceStatusParams, auth_required=True, description="Get real-time status, PID, and last health check for a service", category="SERVICE")
registry.register("SERVICE.HEALTH", service_health, ServiceHealthParams, auth_required=True, description="Trigger immediate health check via HTTP GET to health_endpoint", category="SERVICE")
registry.register("SERVICE.HEALTH_ALL", service_health_all, None, auth_required=True, permissions=["sys.admin"], description="Health check all registered services", category="SERVICE")
registry.register("SERVICE.LOGS", service_logs, ServiceLogsParams, auth_required=True, permissions=["sys.admin"], description="Get last N lines of service stdout/stderr", category="SERVICE")
registry.register("SERVICE.CONFIG_SET", service_config_set, ServiceConfigSetParams, auth_required=True, permissions=["sys.admin"], description="Store encrypted key=value config for a service", category="SERVICE")
registry.register("SERVICE.CONFIG_GET", service_config_get, ServiceConfigGetParams, auth_required=True, permissions=["sys.admin"], description="Retrieve decrypted config value for a service", category="SERVICE")
registry.register("SERVICE.CONFIG_LIST", service_config_list, ServiceConfigListParams, auth_required=True, permissions=["sys.admin"], description="List config keys for a service (values not returned)", category="SERVICE")
registry.register("SERVICE.DEPS_CHECK", service_deps_check, ServiceDepsCheckParams, auth_required=True, permissions=["sys.admin"], description="Verify all dependencies for a service are running", category="SERVICE")
registry.register("SERVICE.START_STACK", service_start_stack, ServiceStartStackParams, auth_required=True, permissions=["sys.admin"], description="Start a named stack of services in dependency order", category="SERVICE")
registry.register("SERVICE.STOP_STACK", service_stop_stack, ServiceStopStackParams, auth_required=True, permissions=["sys.admin"], description="Stop a named stack of services in reverse dependency order", category="SERVICE")
registry.register("SERVICE.STACK_DEFINE", service_stack_define, ServiceStackDefineParams, auth_required=True, permissions=["sys.admin"], description="Define a named stack (ordered list of service names)", category="SERVICE")
registry.register("SERVICE.STACK_LIST", service_stack_list, None, auth_required=True, permissions=["sys.admin"], description="List all defined service stacks", category="SERVICE")
registry.register("SERVICE.VERSION_PIN", service_version_pin, ServiceVersionPinParams, auth_required=True, permissions=["sys.admin"], description="Pin a service to a specific version", category="SERVICE")
registry.register("SERVICE.ROLLBACK", service_rollback, ServiceRollbackParams, auth_required=True, permissions=["sys.admin"], description="Stop current version, start previous pinned version", category="SERVICE")
registry.register("ADMIN.GET_DASHBOARD_STATS", admin_get_dashboard_stats, DashboardStatsParams, auth_required=True, permissions=["sys.admin"], description="Return admin dashboard summary stats", category="ADMIN")

# ── SERVICE — extended orchestration commands ─────────────────────────────────

async def service_resource_set(db, user, **p):
    r = await _svc_mgr.resource_set(db, name=p["name"], cpu_shares=p.get("cpu_shares"),
                                    memory_mb=p.get("memory_mb"), max_open_files=p.get("max_open_files"))
    await db.commit()
    return r

async def service_update_rolling(db, user, **p):
    r = await _svc_mgr.update_rolling(db, name=p["name"], new_cmd=p["new_cmd"], batch_size=p.get("batch_size", 1))
    await db.commit()
    return r

async def service_update_bluegreen(db, user, **p):
    r = await _svc_mgr.update_bluegreen(db, name=p["name"], blue_cmd=p.get("blue_cmd"), green_cmd=p.get("green_cmd"))
    await db.commit()
    return r

async def service_canary(db, user, **p):
    r = await _svc_mgr.canary_set(db, name=p["name"], weight=int(p["weight"]))
    await db.commit()
    return r

async def service_discover_register(db, user, **p):
    r = await _svc_mgr.discovery_register(db, name=p["name"], host=p["host"],
                                           port=p.get("port"), metadata=p.get("metadata"))
    await db.commit()
    return r

async def service_discover_lookup(db, user, **p):
    return await _svc_mgr.discovery_lookup(db, p["name"])

async def service_discover_deregister(db, user, **p):
    r = await _svc_mgr.discovery_deregister(db, p["name"])
    await db.commit()
    return r

async def service_discover_list(db, user, **p):
    return {"entries": await _svc_mgr.discovery_list(db)}

async def service_mesh_enable(db, user, **p):
    r = await _svc_mgr.mesh_enable(db, name=p["name"], sidecar_config=p.get("sidecar_config"))
    await db.commit()
    return r

async def service_mesh_disable(db, user, **p):
    r = await _svc_mgr.mesh_disable(db, name=p["name"])
    await db.commit()
    return r

async def service_lb_set(db, user, **p):
    r = await _svc_mgr.lb_set(db, name=p["name"], algorithm=p["algorithm"])
    await db.commit()
    return r

async def secret_rotate(db, user, **p):
    r = await _svc_mgr.secret_rotate(db, service_name=p["service_name"],
                                      actor_user_id=str(user.id) if user else None)
    await db.commit()
    return r

async def secret_lease(db, user, **p):
    r = await _svc_mgr.secret_lease(db, service_name=p["service_name"], key=p["key"],
                                     ttl_seconds=int(p["ttl_seconds"]),
                                     actor_user_id=str(user.id) if user else None)
    await db.commit()
    return r

async def secret_audit(db, user, **p):
    entries = await _svc_mgr.secret_audit(db, service_name=p.get("service_name"),
                                           key=p.get("key"), limit=p.get("limit", 100))
    return {"entries": entries}

async def cert_issue(db, user, **p):
    r = await _infra_mgr.cert_issue(db, domain=p["domain"], use_acme=p.get("use_acme", False),
                                     contact_email=p.get("contact_email"), auto_renew=p.get("auto_renew", True))
    await db.commit()
    return r

async def cert_renew(db, user, **p):
    r = await _infra_mgr.cert_renew(db, domain=p["domain"])
    await db.commit()
    return r

async def cert_list(db, user, **p):
    return {"certs": await _infra_mgr.cert_list(db)}

async def network_create(db, user, **p):
    r = await _infra_mgr.network_create(db, name=p["name"], cidr=p.get("cidr"), metadata=p.get("metadata"))
    await db.commit()
    return r

async def network_delete(db, user, **p):
    r = await _infra_mgr.network_delete(db, name=p["name"])
    await db.commit()
    return r

async def network_list(db, user, **p):
    return {"networks": await _infra_mgr.network_list(db)}

async def health_dashboard(db, user, **p):
    return await _svc_mgr.health_dashboard(db)

async def log_aggregate(db, user, **p):
    results = await _svc_mgr.log_aggregate(db, names=p["names"], lines=p.get("lines", 50))
    return {"results": results}

async def config_template(db, user, **p):
    return await _svc_mgr.config_template_render(db, service_name=p["service_name"], template=p["template"])

async def backup_service(db, user, **p):
    r = await _svc_mgr.backup_service(db, service_name=p["service_name"], backup_name=p["name"])
    await db.commit()
    return r

async def restore_service(db, user, **p):
    r = await _svc_mgr.restore_service(db, backup_id=p["backup_id"])
    await db.commit()
    return r


registry.register("SERVICE.RESOURCE.SET", service_resource_set, ServiceResourceSetParams, auth_required=True, permissions=["sys.admin"], description="Set CPU/memory/file resource limits for a service (applied at next start)", category="SERVICE")
registry.register("SERVICE.UPDATE.ROLLING", service_update_rolling, ServiceUpdateRollingParams, auth_required=True, permissions=["sys.admin"], description="Rolling update: replace start_cmd, restart with health-check gate", category="SERVICE")
registry.register("SERVICE.UPDATE.BLUEGREEN", service_update_bluegreen, ServiceUpdateBluegreenParams, auth_required=True, permissions=["sys.admin"], description="Blue/green deployment: configure slots, swap active slot with health gate", category="SERVICE")
registry.register("SERVICE.CANARY", service_canary, ServiceCanaryParams, auth_required=True, permissions=["sys.admin"], description="Set canary traffic weight (0-100) for a service", category="SERVICE")
registry.register("SERVICE.DISCOVER.REGISTER", service_discover_register, ServiceDiscoverRegisterParams, auth_required=True, permissions=["sys.admin"], description="Register or update a service in the discovery registry", category="SERVICE")
registry.register("SERVICE.DISCOVER.LOOKUP", service_discover_lookup, ServiceDiscoverLookupParams, auth_required=True, description="Look up a service by name in the discovery registry", category="SERVICE")
registry.register("SERVICE.DISCOVER.DEREGISTER", service_discover_deregister, ServiceDiscoverDeregisterParams, auth_required=True, permissions=["sys.admin"], description="Remove a service from the discovery registry", category="SERVICE")
registry.register("SERVICE.DISCOVER.LIST", service_discover_list, None, auth_required=True, description="List all entries in the service discovery registry", category="SERVICE")
registry.register("SERVICE.MESH.ENABLE", service_mesh_enable, ServiceMeshEnableParams, auth_required=True, permissions=["sys.admin"], description="Enable service mesh (sidecar proxy) for a service", category="SERVICE")
registry.register("SERVICE.MESH.DISABLE", service_mesh_disable, ServiceMeshDisableParams, auth_required=True, permissions=["sys.admin"], description="Disable service mesh for a service", category="SERVICE")
registry.register("SERVICE.LB.SET", service_lb_set, ServiceLbSetParams, auth_required=True, permissions=["sys.admin"], description="Set load balancer algorithm hint for a service", category="SERVICE")
registry.register("SECRET.ROTATE", secret_rotate, SecretRotateParams, auth_required=True, permissions=["sys.admin"], description="Re-encrypt all config values for a service and send SIGHUP for zero-downtime reload", category="SECRET")
registry.register("SECRET.LEASE", secret_lease, SecretLeaseParams, auth_required=True, permissions=["sys.admin"], description="Set a TTL lease on a service config key; access after expiry returns LEASE_EXPIRED", category="SECRET")
registry.register("SECRET.AUDIT", secret_audit, SecretAuditParams, auth_required=True, permissions=["sys.admin"], description="Return secret audit log entries filtered by service/key", category="SECRET")
registry.register("CERT.ISSUE", cert_issue, CertIssueParams, auth_required=True, permissions=["sys.admin"], description="Issue a TLS certificate for a domain (self-signed or ACME/Let's Encrypt)", category="CERT")
registry.register("CERT.RENEW", cert_renew, CertRenewParams, auth_required=True, permissions=["sys.admin"], description="Renew an existing certificate (replaces cert + key in place)", category="CERT")
registry.register("CERT.LIST", cert_list, None, auth_required=True, description="List all certificates with domain, issuer, expiry, and days until expiry", category="CERT")
registry.register("NETWORK.CREATE", network_create, NetworkCreateParams, auth_required=True, permissions=["sys.admin"], description="Create a virtual network namespace (ip netns on Linux; advisory on other OS)", category="NETWORK")
registry.register("NETWORK.DELETE", network_delete, NetworkDeleteParams, auth_required=True, permissions=["sys.admin"], description="Delete a virtual network namespace", category="NETWORK")
registry.register("NETWORK.LIST", network_list, None, auth_required=True, description="List all network namespaces", category="NETWORK")
registry.register("HEALTH.DASHBOARD", health_dashboard, HealthDashboardParams, auth_required=True, permissions=["sys.admin"], description="Aggregate health dashboard across all services", category="HEALTH")
registry.register("LOG.AGGREGATE", log_aggregate, LogAggregateParams, auth_required=True, permissions=["sys.admin"], description="Tail logs from multiple services simultaneously", category="LOG")
registry.register("CONFIG.TEMPLATE", config_template, ConfigTemplateParams, auth_required=True, permissions=["sys.admin"], description="Render a Jinja2 config template with service config + env substitution", category="CONFIG")
registry.register("BACKUP.SERVICE", backup_service, BackupServiceParams, auth_required=True, permissions=["sys.admin"], description="Snapshot service state (registration + config + stacks) to a named backup", category="BACKUP")
registry.register("RESTORE.SERVICE", restore_service, RestoreServiceParams, auth_required=True, permissions=["sys.admin"], description="Restore service state from a backup snapshot", category="RESTORE")


# ── AGENT AUTH — AI agent identity management ────────────────────────────────

from pydantic import BaseModel as _BM


class AgentRegisterParams(_BM):
    name: str
    description: str | None = None
    owner_team_id: str | None = None
    scopes: list[str] = []
    metadata: dict = {}

class AgentGetParams(_BM):
    agent_id: str

class AgentUpdateParams(_BM):
    agent_id: str
    description: str | None = None
    scopes: list[str] | None = None
    metadata: dict | None = None

class AgentRotateKeyParams(_BM):
    agent_id: str

class AgentDeactivateParams(_BM):
    agent_id: str

class AgentDeleteParams(_BM):
    agent_id: str

class AgentTokenParams(_BM):
    agent_id: str
    ttl_minutes: int = Field(60, ge=1, le=1440)

class AgentListParams(_BM):
    owner_team_id: str | None = None
    include_inactive: bool = False
    page: int = Field(1, ge=1)
    per_page: int = Field(50, ge=1, le=200)

class AgentValidateParams(_BM):
    api_key: str

import services.agent_auth as _agent_svc


async def agent_register(db, user, **params):
    agent, raw_key = await _agent_svc.register_agent(db, **params)
    return {**_agent_svc._agent_to_dict(agent), "api_key": raw_key}

async def agent_get(db, user, **params):
    agent = await _agent_svc.get_agent_by_id(db, params["agent_id"])
    return _agent_svc._agent_to_dict(agent)

async def agent_list(db, user, **params):
    return await _agent_svc.list_agents(db, **params)

async def agent_update(db, user, **params):
    p = dict(params)
    agent_id = p.pop("agent_id")
    agent = await _agent_svc.update_agent(db, agent_id=agent_id, **p)
    return _agent_svc._agent_to_dict(agent)

async def agent_rotate_key(db, user, **params):
    agent, raw_key = await _agent_svc.rotate_agent_key(db, params["agent_id"])
    return {**_agent_svc._agent_to_dict(agent), "api_key": raw_key}

async def agent_deactivate(db, user, **params):
    agent = await _agent_svc.deactivate_agent(db, params["agent_id"])
    return _agent_svc._agent_to_dict(agent)

async def agent_delete(db, user, **params):
    await _agent_svc.delete_agent(db, params["agent_id"])
    return {"deleted": True, "agent_id": params["agent_id"]}

async def agent_issue_token(db, user, **params):
    return await _agent_svc.issue_agent_jwt(db, params["agent_id"], ttl_minutes=params.get("ttl_minutes", 60))

async def agent_validate(db, user, **params):
    ctx = await _agent_svc.validate_agent_token(db, params["api_key"])
    return {"valid": True, **ctx}

registry.register("AGENT.REGISTER", agent_register, AgentRegisterParams, auth_required=True, permissions=["sys.admin"], description="Register a new AI agent identity with scoped API key", category="AGENT")
registry.register("AGENT.GET", agent_get, AgentGetParams, auth_required=True, description="Get agent identity details", category="AGENT")
registry.register("AGENT.LIST", agent_list, AgentListParams, auth_required=True, description="List registered agent identities", category="AGENT")
registry.register("AGENT.UPDATE", agent_update, AgentUpdateParams, auth_required=True, permissions=["sys.admin"], description="Update agent description, scopes, or metadata", category="AGENT")
registry.register("AGENT.ROTATE_KEY", agent_rotate_key, AgentRotateKeyParams, auth_required=True, permissions=["sys.admin"], description="Rotate agent API key (old key immediately invalidated)", category="AGENT")
registry.register("AGENT.DEACTIVATE", agent_deactivate, AgentDeactivateParams, auth_required=True, permissions=["sys.admin"], description="Deactivate an agent identity", category="AGENT")
registry.register("AGENT.DELETE", agent_delete, AgentDeleteParams, auth_required=True, permissions=["sys.admin"], description="Permanently delete an agent identity", category="AGENT")
registry.register("AGENT.ISSUE_TOKEN", agent_issue_token, AgentTokenParams, auth_required=True, permissions=["sys.admin"], description="Issue a short-lived JWT for an agent identity", category="AGENT")
registry.register("AGENT.VALIDATE", agent_validate, AgentValidateParams, auth_required=False, description="Validate an agent API key and return its context", category="AGENT")


# ── DPOP — RFC 9449 DPoP token binding ──────────────────────────────────────

class DPoPRegisterParams(_BM):
    public_jwk: dict
    ttl_hours: int = 24
    agent_id: str | None = None

class DPoPVerifyParams(_BM):
    dpop_proof: str
    htm: str
    htu: str
    access_token: str | None = None
    expected_jkt: str | None = None

class DPoPRevokeParams(_BM):
    binding_id: str

class DPoPThumbprintParams(_BM):
    public_jwk: dict

import services.dpop_tokens as _dpop_svc


async def dpop_register(db, user, **params):
    binding = await _dpop_svc.register_dpop_binding(
        db,
        public_jwk=params["public_jwk"],
        user_id=str(user.id) if user else None,
        agent_id=params.get("agent_id"),
        ttl_hours=params.get("ttl_hours", 24),
    )
    return {
        "id": binding.id,
        "jkt": binding.jkt,
        "alg": binding.alg,
        "expires_at": binding.expires_at.isoformat() if binding.expires_at else None,
    }

async def dpop_verify(db, user, **params):
    result = _dpop_svc.verify_dpop_proof(
        proof_jwt=params["dpop_proof"],
        htm=params["htm"],
        htu=params["htu"],
        access_token=params.get("access_token"),
        expected_jkt=params.get("expected_jkt"),
    )
    return {"valid": True, **result}

async def dpop_revoke(db, user, **params):
    revoked = await _dpop_svc.revoke_binding(db, params["binding_id"])
    return {"revoked": revoked, "binding_id": params["binding_id"]}

async def dpop_thumbprint(db, user, **params):
    jkt = _dpop_svc.compute_jwk_thumbprint(params["public_jwk"])
    return {"jkt": jkt}

async def dpop_list(db, user, **params):
    bindings = await _dpop_svc.list_bindings(db, user_id=str(user.id) if user else None)
    return {"bindings": bindings, "total": len(bindings)}

registry.register("DPOP.REGISTER", dpop_register, DPoPRegisterParams, auth_required=True, description="Register a DPoP public key binding for sender-constrained tokens (RFC 9449)", category="DPOP")
registry.register("DPOP.VERIFY", dpop_verify, DPoPVerifyParams, auth_required=False, description="Verify a DPoP proof JWT header", category="DPOP")
registry.register("DPOP.REVOKE", dpop_revoke, DPoPRevokeParams, auth_required=True, description="Revoke a DPoP key binding", category="DPOP")
registry.register("DPOP.THUMBPRINT", dpop_thumbprint, DPoPThumbprintParams, auth_required=False, description="Compute JWK thumbprint (RFC 7638) for a public key", category="DPOP")
registry.register("DPOP.LIST", dpop_list, auth_required=True, description="List current user's DPoP key bindings", category="DPOP")


# ── MCP — Model Context Protocol authorization ───────────────────────────────

class MCPClientRegisterParams(_BM):
    name: str
    description: str | None = None
    allowed_scopes: list[str] = ["tool.call"]
    capabilities: dict = {}

class MCPClientGetParams(_BM):
    client_id: str

class MCPClientRevokeParams(_BM):
    client_id: str

class MCPTokenIssueParams(_BM):
    client_id: str
    client_secret: str
    scopes: list[str] = ["tool.call"]
    subject: str | None = None
    ttl_minutes: int = 60

class MCPTokenVerifyParams(_BM):
    token: str

class MCPTokenRevokeParams(_BM):
    jti: str

class MCPTokenListParams(_BM):
    client_id: str | None = None
    include_revoked: bool = False

import services.mcp_auth as _mcp_svc


async def mcp_client_register(db, user, **params):
    client, raw_secret = await _mcp_svc.register_mcp_client(db, **params)
    return {**_mcp_svc._client_to_dict(client), "client_secret": raw_secret}

async def mcp_client_get(db, user, **params):
    client = await _mcp_svc.get_mcp_client(db, params["client_id"])
    return _mcp_svc._client_to_dict(client)

async def mcp_client_list(db, user, **params):
    clients = await _mcp_svc.list_mcp_clients(db)
    return {"clients": clients, "total": len(clients)}

async def mcp_client_revoke(db, user, **params):
    await _mcp_svc.revoke_mcp_client(db, params["client_id"])
    count = await _mcp_svc.revoke_client_tokens(db, params["client_id"])
    return {"revoked": True, "client_id": params["client_id"], "tokens_revoked": count}

async def mcp_token_issue(db, user, **params):
    return await _mcp_svc.issue_mcp_token(db, **params)

async def mcp_token_verify(db, user, **params):
    claims = await _mcp_svc.verify_mcp_token(db, params["token"])
    return {"valid": True, **claims}

async def mcp_token_revoke(db, user, **params):
    await _mcp_svc.revoke_mcp_token(db, params["jti"])
    return {"revoked": True, "jti": params["jti"]}

async def mcp_token_list(db, user, **params):
    tokens = await _mcp_svc.list_mcp_tokens(
        db,
        client_id=params.get("client_id"),
        include_revoked=params.get("include_revoked", False),
    )
    return {"tokens": tokens, "total": len(tokens)}

registry.register("MCP.CLIENT.REGISTER", mcp_client_register, MCPClientRegisterParams, auth_required=True, permissions=["sys.admin"], description="Register a new MCP tool server (client credentials)", category="MCP")
registry.register("MCP.CLIENT.GET", mcp_client_get, MCPClientGetParams, auth_required=True, description="Get MCP client details", category="MCP")
registry.register("MCP.CLIENT.LIST", mcp_client_list, auth_required=True, description="List all MCP clients", category="MCP")
registry.register("MCP.CLIENT.REVOKE", mcp_client_revoke, MCPClientRevokeParams, auth_required=True, permissions=["sys.admin"], description="Revoke MCP client and all its tokens", category="MCP")
registry.register("MCP.TOKEN.ISSUE", mcp_token_issue, MCPTokenIssueParams, auth_required=False, description="MCP client credentials flow: exchange client_id+secret for access token", category="MCP")
registry.register("MCP.TOKEN.VERIFY", mcp_token_verify, MCPTokenVerifyParams, auth_required=False, description="Verify an MCP access token and return its claims", category="MCP")
registry.register("MCP.TOKEN.REVOKE", mcp_token_revoke, MCPTokenRevokeParams, auth_required=True, permissions=["sys.admin"], description="Revoke an MCP token by jti", category="MCP")
registry.register("MCP.TOKEN.LIST", mcp_token_list, MCPTokenListParams, auth_required=True, permissions=["sys.admin"], description="List MCP tokens (optionally filtered by client)", category="MCP")


# ── FGA — Fine-Grained Authorization (Zanzibar-style) ───────────────────────

import time as _time

import services.fga_changes as _fga_changes
import services.fga_decisions as _fga_decisions
import services.fga_service as _fga_svc
from schemas.fga import ChangesQuery as FGAChangesParams
from schemas.fga import DecisionsQuery as FGADecisionsParams
from schemas.fga import TupleCheck as FGACheckParams
from schemas.fga import TupleDelete as FGADeleteParams
from schemas.fga import TupleExpand as FGAExpandParams
from schemas.fga import TupleRead as FGAReadParams
from schemas.fga import TupleWrite as FGAWriteParams


async def fga_check(db, user, **params):
    if not await _fga_svc.may_check_subject(db, user, params["subject_type"], params["subject_id"]):
        raise ForbiddenError("Permission required: sys.admin")
    started = _time.perf_counter()
    allowed = await _fga_svc.check(db, **{k: v for k, v in params.items() if k in
        ("object_type", "object_id", "relation", "subject_type", "subject_id", "namespace")})
    await _fga_decisions.record_tuple_check(
        db, params, allowed, actor=str(user.id) if user else None,
        latency_ms=(_time.perf_counter() - started) * 1000)
    return {"allowed": allowed, "object": f"{params['object_type']}:{params['object_id']}",
            "relation": params["relation"], "subject": f"{params['subject_type']}:{params['subject_id']}"}

async def fga_write(db, user, **params):
    try:
        result = await _fga_svc.write_tuple(db, created_by=str(user.id) if user else None, **params)
    except ValueError as exc:
        raise ValidationError(str(exc)) from None
    return {**result, "consistency_token": await _fga_changes.current_token(db)}

async def fga_delete(db, user, **params):
    deleted = await _fga_svc.delete_tuple(db, actor=str(user.id) if user else None, **params)
    return {"deleted": deleted, "consistency_token": await _fga_changes.current_token(db)}

async def fga_read(db, user, **params):
    try:
        tuples, next_cursor = await _fga_svc.read_tuples(db, **params)
    except ValueError as exc:
        raise ValidationError(str(exc)) from None
    return {"tuples": tuples, "total": len(tuples), "next_cursor": next_cursor}

async def fga_expand(db, user, **params):
    subjects = await _fga_svc.expand(db, **{k: v for k, v in params.items()
        if k in ("object_type", "object_id", "relation", "namespace", "limit")})
    return {"subjects": subjects, "total": len(subjects)}

registry.register("FGA.CHECK", fga_check, FGACheckParams, auth_required=True, description="Check if subject has relation on object (ReBAC tuple check)", category="FGA")
registry.register("FGA.WRITE", fga_write, FGAWriteParams, auth_required=True, permissions=["sys.admin"], description="Write a relation tuple (object, relation, subject)", category="FGA")
registry.register("FGA.DELETE", fga_delete, FGADeleteParams, auth_required=True, permissions=["sys.admin"], description="Delete a relation tuple", category="FGA")
registry.register("FGA.READ", fga_read, FGAReadParams, auth_required=True, permissions=["sys.admin"], description="Read tuples matching filter criteria", category="FGA")
registry.register("FGA.EXPAND", fga_expand, FGAExpandParams, auth_required=True, permissions=["sys.admin"], description="Expand all subjects that have a relation on an object", category="FGA")


class FGASweepParams(BaseModel):
    pass

async def fga_sweep_expired(db, user, **params):
    removed = await _fga_svc.sweep_expired(db, actor=str(user.id) if user else None)
    pruned = await _fga_changes.prune(db)
    decisions_pruned = await _fga_decisions.prune(db)
    return {"removed": removed, "changes_pruned": pruned, "decisions_pruned": decisions_pruned,
            "consistency_token": await _fga_changes.current_token(db)}

async def fga_decisions(db, user, **params):
    return await _fga_decisions.query(db, **params)

async def fga_changes(db, user, **params):
    try:
        return await _fga_changes.page(db, **params)
    except ValueError as exc:
        raise ValidationError(str(exc)) from None

registry.register("FGA.SWEEP_EXPIRED", fga_sweep_expired, FGASweepParams, auth_required=True, permissions=["sys.admin"], description="Delete relation tuples whose expiry has passed", category="FGA")
registry.register("FGA.CHANGES", fga_changes, FGAChangesParams, auth_required=True, permissions=["sys.admin"], description="Read the authorization change feed after a consistency token", category="FGA")
registry.register("FGA.DECISIONS", fga_decisions, FGADecisionsParams, auth_required=True, permissions=["sys.admin"], description="Read the authorization decision log, newest first", category="FGA")


# ── POLICY — OPA-style policy engine ─────────────────────────────────────────

from typing import Any as _Any

import services.policy_engine as _policy_svc


class PolicyCreateParams(BaseModel):
    name: str
    description: str | None = None
    rules: list[dict] = []
    priority: int = 0
    namespace: str = "default"

class PolicyGetParams(BaseModel):
    policy_id: str

class PolicyUpdateParams(BaseModel):
    policy_id: str
    rules: list[dict] | None = None
    description: str | None = None
    priority: int | None = None
    enabled: bool | None = None

class PolicyDeleteParams(BaseModel):
    policy_id: str

class PolicyListParams(BaseModel):
    namespace: str = "default"

class PolicyEvalParams(BaseModel):
    context: dict[str, _Any]
    namespace: str = "default"
    policy_names: list[str] | None = None

async def policy_create(db, user, **params):
    return await _policy_svc.create_policy(db, created_by=str(user.id) if user else None, **params)

async def policy_get(db, user, **params):
    return await _policy_svc.get_policy(db, params["policy_id"])

async def policy_list(db, user, **params):
    policies = await _policy_svc.list_policies(db, namespace=params.get("namespace", "default"), enabled_only=False)
    return {"policies": policies, "total": len(policies)}

async def policy_update(db, user, **params):
    policy_id = params.pop("policy_id")
    return await _policy_svc.update_policy(db, policy_id, **params)

async def policy_delete(db, user, **params):
    deleted = await _policy_svc.delete_policy(db, params["policy_id"])
    return {"deleted": deleted}

async def policy_eval(db, user, **params):
    return await _policy_svc.eval_policy(db, context=params["context"],
        namespace=params.get("namespace", "default"), policy_names=params.get("policy_names"))

registry.register("POLICY.CREATE", policy_create, PolicyCreateParams, auth_required=True, permissions=["sys.admin"], description="Create an OPA-style authorization policy with JSON rules", category="POLICY")
registry.register("POLICY.GET", policy_get, PolicyGetParams, auth_required=True, description="Get a policy by ID", category="POLICY")
registry.register("POLICY.LIST", policy_list, PolicyListParams, auth_required=True, description="List all policies in a namespace", category="POLICY")
registry.register("POLICY.UPDATE", policy_update, PolicyUpdateParams, auth_required=True, permissions=["sys.admin"], description="Update policy rules, priority, or enabled state", category="POLICY")
registry.register("POLICY.DELETE", policy_delete, PolicyDeleteParams, auth_required=True, permissions=["sys.admin"], description="Delete a policy", category="POLICY")
registry.register("POLICY.EVAL", policy_eval, PolicyEvalParams, auth_required=True, description="Evaluate all matching policies against a context dict — returns allow/deny decision", category="POLICY")


# ── PAR — Pushed Authorization Requests (RFC 9126) ───────────────────────────

import services.par_service as _par_svc


class PARCreateParams(BaseModel):
    client_id: str
    response_type: str = "code"
    redirect_uri: str | None = None
    scope: str | None = None
    state: str | None = None
    nonce: str | None = None
    code_challenge: str | None = None
    code_challenge_method: str | None = "S256"
    audience: str | None = None

async def par_create(db, user, **params):
    client_id = params.pop("client_id")
    return _par_svc.create_par_request(client_id=client_id, params={k: v for k, v in params.items() if v is not None})

registry.register("PAR.CREATE", par_create, PARCreateParams, auth_required=False,
    description="Push authorization request params (RFC 9126), receive short-lived request_uri", category="PAR")


# ── M2M — Machine-to-Machine token framework ─────────────────────────────────

import services.m2m_service as _m2m_svc


class M2MTokenParams(BaseModel):
    client_id: str
    client_secret: str
    scopes: list[str] = ["read"]
    audience: str | None = None
    ttl_seconds: int = 3600

class M2MIntrospectParams(BaseModel):
    token: str

class M2MRevokeParams(BaseModel):
    jti: str

async def m2m_token(db, user, **params):
    return await _m2m_svc.issue_m2m_token(db, **params)

async def m2m_introspect(db, user, **params):
    return _m2m_svc.introspect_m2m_token(params["token"])

async def m2m_revoke(db, user, **params):
    revoked = _m2m_svc.revoke_m2m_token(params["jti"])
    return {"revoked": revoked, "jti": params["jti"]}

registry.register("M2M.TOKEN", m2m_token, M2MTokenParams, auth_required=False,
    description="Issue M2M service-to-service JWT with azp claim and scope enforcement", category="M2M")
registry.register("M2M.INTROSPECT", m2m_introspect, M2MIntrospectParams, auth_required=False,
    description="Introspect an M2M access token — returns active status and claims", category="M2M")
registry.register("M2M.REVOKE", m2m_revoke, M2MRevokeParams, auth_required=True, permissions=["sys.admin"],
    description="Revoke an M2M token by JTI", category="M2M")


# ── UPDATE.DELTA — Binary delta patch generation/application ─────────────────

import base64 as _b64

import services.delta_updates as _delta_svc


class DeltaCreateParams(BaseModel):
    source_b64: str          # base64-encoded source binary
    target_b64: str          # base64-encoded target binary

class DeltaApplyParams(BaseModel):
    source_b64: str
    patch_b64: str
    algorithm: str = "zlib"

class DeltaStoreParams(BaseModel):
    version_id: str
    from_version: str
    source_b64: str
    target_b64: str

class DeltaGetParams(BaseModel):
    version_id: str
    from_version: str

async def delta_create(db, user, **params):
    source = _b64.b64decode(params["source_b64"])
    target = _b64.b64decode(params["target_b64"])
    return _delta_svc.create_delta(source, target)

async def delta_apply(db, user, **params):
    source = _b64.b64decode(params["source_b64"])
    result_bytes = _delta_svc.apply_delta(source, params["patch_b64"], params["algorithm"])
    return {"result_b64": _b64.b64encode(result_bytes).decode(), "size": len(result_bytes)}

async def delta_store(db, user, **params):
    source = _b64.b64decode(params["source_b64"])
    target = _b64.b64decode(params["target_b64"])
    patch_info = _delta_svc.create_delta(source, target)
    await _delta_svc.store_delta_in_version(db, version_id=params["version_id"],
        from_version=params["from_version"], patch_info=patch_info)
    return {"stored": True, "version_id": params["version_id"],
            "from_version": params["from_version"], **{k: v for k, v in patch_info.items() if k != "patch_b64"}}

async def delta_get(db, user, **params):
    patch = await _delta_svc.get_delta_for_version(db, version_id=params["version_id"],
        from_version=params["from_version"])
    if not patch:
        from utils.errors import NotFoundError
        raise NotFoundError("DeltaPatch", f"{params['version_id']}@{params['from_version']}")
    return patch

registry.register("UPDATE.DELTA.CREATE", delta_create, DeltaCreateParams, auth_required=True, permissions=["product.manage"],
    description="Generate binary delta patch from source to target (bsdiff4/zlib fallback)", category="UPDATE")
registry.register("UPDATE.DELTA.APPLY", delta_apply, DeltaApplyParams, auth_required=False,
    description="Apply a binary delta patch to reconstruct target binary", category="UPDATE")
registry.register("UPDATE.DELTA.STORE", delta_store, DeltaStoreParams, auth_required=True, permissions=["product.manage"],
    description="Generate and persist a delta patch in an AppVersion record", category="UPDATE")
registry.register("UPDATE.DELTA.GET", delta_get, DeltaGetParams, auth_required=False,
    description="Retrieve a stored delta patch for a version upgrade path", category="UPDATE")


# ── JIT Provisioning commands ─────────────────────────────────────────────────
# (jit_provisioning service already exists; wire commands for discoverability)

class JITGroupRoleMapParams(BaseModel):
    org_id: str
    idp_group: str
    role: str

class JITGroupRoleListParams(BaseModel):
    org_id: str

class JITGroupRoleDeleteParams(BaseModel):
    org_id: str
    idp_group: str

import services.organization_sso as _org_sso


async def jit_group_role_map(db, user, **params):
    """Store a group→role mapping in org SSO config."""
    config = await _org_sso.get_sso_config(db, params["org_id"]) or {}
    mappings = config.get("group_role_mappings", {})
    mappings[params["idp_group"]] = params["role"]
    config["group_role_mappings"] = mappings
    # Persist via set_sso_config maintaining existing provider/enforce
    from models.organization import Organization
    from sqlalchemy import select as _select
    result = await db.execute(_select(Organization).where(Organization.id == params["org_id"]))
    org = result.scalar_one_or_none()
    if not org:
        from utils.errors import NotFoundError
        raise NotFoundError("Organization", params["org_id"])
    meta = org.metadata_json or {}
    existing = meta.get("sso_config", {})
    existing["group_role_mappings"] = mappings
    meta["sso_config"] = existing
    org.metadata_json = meta
    await db.flush()
    return {"org_id": params["org_id"], "idp_group": params["idp_group"], "role": params["role"],
            "all_mappings": mappings}

async def jit_group_role_list(db, user, **params):
    config = await _org_sso.get_sso_config(db, params["org_id"]) or {}
    return {"org_id": params["org_id"], "group_role_mappings": config.get("group_role_mappings", {})}

async def jit_group_role_delete(db, user, **params):
    config = await _org_sso.get_sso_config(db, params["org_id"]) or {}
    mappings = config.get("group_role_mappings", {})
    removed = mappings.pop(params["idp_group"], None)
    config["group_role_mappings"] = mappings
    from models.organization import Organization
    from sqlalchemy import select as _select2
    result = await db.execute(_select2(Organization).where(Organization.id == params["org_id"]))
    org = result.scalar_one_or_none()
    if org:
        meta = org.metadata_json or {}
        existing = meta.get("sso_config", {})
        existing["group_role_mappings"] = mappings
        meta["sso_config"] = existing
        org.metadata_json = meta
        await db.flush()
    return {"org_id": params["org_id"], "removed_group": params["idp_group"], "existed": removed is not None}

registry.register("JIT.GROUP_ROLE.MAP", jit_group_role_map, JITGroupRoleMapParams, auth_required=True, permissions=["sys.admin"],
    description="Map an IdP group to a Bastionary role for JIT provisioning", category="JIT")
registry.register("JIT.GROUP_ROLE.LIST", jit_group_role_list, JITGroupRoleListParams, auth_required=True,
    description="List IdP group→role mappings for an organization", category="JIT")
registry.register("JIT.GROUP_ROLE.DELETE", jit_group_role_delete, JITGroupRoleDeleteParams, auth_required=True, permissions=["sys.admin"],
    description="Remove an IdP group→role mapping", category="JIT")


# ── SSO enforcement commands ──────────────────────────────────────────────────

class SSOEnforceParams(BaseModel):
    org_id: str
    require_sso: bool = True

class SSOStatusParams(BaseModel):
    org_id: str

async def sso_set_enforcement(db, user, **params):
    config = await _org_sso.get_sso_config(db, params["org_id"])
    if not config:
        from utils.errors import ValidationError
        raise ValidationError("Organization has no SSO configuration. Set up SSO first.")
    from models.organization import Organization
    from sqlalchemy import select as _select3
    result = await db.execute(_select3(Organization).where(Organization.id == params["org_id"]))
    org = result.scalar_one_or_none()
    if not org:
        from utils.errors import NotFoundError
        raise NotFoundError("Organization", params["org_id"])
    meta = org.metadata_json or {}
    existing = meta.get("sso_config", {})
    existing["enforce"] = params["require_sso"]
    meta["sso_config"] = existing
    org.metadata_json = meta
    await db.flush()
    return {"org_id": params["org_id"], "sso_required": params["require_sso"]}

async def sso_get_status(db, user, **params):
    config = await _org_sso.get_sso_config(db, params["org_id"])
    if not config:
        return {"org_id": params["org_id"], "sso_configured": False, "sso_required": False}
    return {
        "org_id": params["org_id"],
        "sso_configured": True,
        "sso_required": config.get("enforce", False),
        "provider": config.get("provider"),
        "allowed_domains": config.get("allowed_domains", []),
    }

registry.register("SSO.ENFORCE", sso_set_enforcement, SSOEnforceParams, auth_required=True, permissions=["sys.admin"],
    description="Enable or disable SSO enforcement for an org (blocks password login when enabled)", category="SSO")
registry.register("SSO.STATUS", sso_get_status, SSOStatusParams, auth_required=True,
    description="Get SSO enforcement status and configuration for an organization", category="SSO")


# ── JWKS / Key management commands ───────────────────────────────────────────

import services.jwt_keys as _jwt_key_svc


class KeyRotateParams(BaseModel):
    reason: str | None = None

class KeyAlgorithmParams(BaseModel):
    algorithm: str  # RS256, ES256, EdDSA, HS256

async def key_get_jwks(db, user, **params):
    return _jwt_key_svc.get_jwks_document()

async def key_rotate(db, user, **params):
    return _jwt_key_svc.rotate_signing_key(reason=params.get("reason"))

async def key_ensure_all(db, user, **params):
    _jwt_key_svc.ensure_all_keys()
    return {"rsa": True, "ec_p256": True, "ed25519": True,
            "message": "All keypairs generated and ready"}

registry.register("KEY.JWKS", key_get_jwks, auth_required=False,
    description="Return JWKS document with all public keys (RS256/ES256/EdDSA)", category="KEY")
registry.register("KEY.ROTATE", key_rotate, KeyRotateParams, auth_required=True, permissions=["sys.admin"],
    description="Rotate the active JWT signing keypair and archive the old one", category="KEY")
registry.register("KEY.ENSURE_ALL", key_ensure_all, auth_required=True, permissions=["sys.admin"],
    description="Pre-generate all algorithm keypairs (RSA, EC P-256, Ed25519)", category="KEY")


# ── New Feature Commands (Session N) ─────────────────────────────────────────
from pydantic import BaseModel as _NF_BM

# ── SSO Enforcement ───────────────────────────────────────────────────────────

class SSOEnforceNewParams(_NF_BM):
    org_id: str
    require_sso: bool = True

class SSOStatusNewParams(_NF_BM):
    org_id: str

async def _sso_enforce_cmd(db, user, **params):
    import services.sso_enforcement as _sso_enf
    result = await _sso_enf.set_sso_enforcement(db, params["org_id"], params.get("require_sso", True))
    await db.flush()
    return result

async def _sso_bypass_cmd(db, user, **params):
    import services.sso_enforcement as _sso_enf
    result = await _sso_enf.set_sso_enforcement(db, params["org_id"], False)
    await db.flush()
    return result

async def _sso_status_cmd(db, user, **params):
    import services.sso_enforcement as _sso_enf
    return await _sso_enf.get_sso_status(db, params["org_id"])

registry.register("SSO.ENFORCE_ORG", _sso_enforce_cmd, SSOEnforceNewParams, auth_required=True,
    permissions=["sys.admin"], description="Enable SSO enforcement for an organization (blocks password login)", category="SSO")
registry.register("SSO.BYPASS_ORG", _sso_bypass_cmd, SSOStatusNewParams, auth_required=True,
    permissions=["sys.admin"], description="Disable SSO enforcement for an organization (allow password login)", category="SSO")
registry.register("SSO.ORG_STATUS", _sso_status_cmd, SSOStatusNewParams, auth_required=True,
    description="Get SSO enforcement status for an organization", category="SSO")


# ── SMS Auth (standalone login flow) ─────────────────────────────────────────

class SMSLoginSendParams(_NF_BM):
    phone: str

class SMSLoginVerifyParams(_NF_BM):
    phone: str
    code: str

class SMSLoginParams(_NF_BM):
    phone: str
    code: str

async def _sms_login_send(db, user, **params):
    import services.sms_auth as _sms
    return await _sms.send_sms_code(db, params["phone"])

async def _sms_login_verify(db, user, **params):
    import services.sms_auth as _sms
    verified = await _sms.verify_sms_code(db, params["phone"], params["code"])
    return {"verified": verified}

async def _sms_login(db, user, **params):
    import services.sms_auth as _sms
    return await _sms.sms_login(db, params["phone"], params["code"])

registry.register("SMS.AUTH.SEND_CODE", _sms_login_send, SMSLoginSendParams, auth_required=False,
    description="Send 6-digit SMS code for phone authentication", category="SMS")
registry.register("SMS.AUTH.VERIFY_CODE", _sms_login_verify, SMSLoginVerifyParams, auth_required=False,
    description="Verify SMS code (mark used without creating session)", category="SMS")
registry.register("SMS.AUTH.LOGIN", _sms_login, SMSLoginParams, auth_required=False,
    description="Verify SMS code and create a JWT session (creates user if needed)", category="SMS")


# ── Enterprise Connections ────────────────────────────────────────────────────

from schemas.enterprise import AuthDiscoverParams
from schemas.enterprise import EnterpriseConnectionCreateParams as EntConnCreateParams
from schemas.enterprise import EnterpriseConnectionGetParams as EntConnGetParams
from schemas.enterprise import EnterpriseConnectionListParams as EntConnListParams
from schemas.enterprise import EnterpriseConnectionUpdateParams as EntConnUpdateParams


class EntConnDeleteParams(EntConnGetParams):
    pass


class EntConnTestParams(EntConnGetParams):
    pass

async def _ent_conn_create(db, user, **params):
    import services.enterprise_connections as _ec
    config = dict(params.get("config") or {})
    if params.get("metadata_url") is not None:
        config["metadata_url"] = params["metadata_url"]
    if params.get("issuer") is not None:
        config["issuer"] = params["issuer"]
    return await _ec.create_connection(
        db,
        params["org_id"],
        params["name"],
        params["type"],
        config,
        provider_key=params.get("provider_key"),
        domains=params.get("domains"),
        domain=params.get("domain"),
        enabled=params.get("enabled", True),
        sso_enabled=params.get("sso_enabled", True),
        scim_enabled=params.get("scim_enabled", False),
        enforce_sso=params.get("enforce_sso"),
    )

async def _ent_conn_list(db, user, **params):
    import services.enterprise_connections as _ec
    items = await _ec.list_connections(db, params["org_id"])
    return {"connections": items, "total": len(items)}

async def _ent_conn_get(db, user, **params):
    import services.enterprise_connections as _ec
    return await _ec.get_connection(db, params["connection_id"])

async def _ent_conn_update(db, user, **params):
    import services.enterprise_connections as _ec
    p = dict(params)
    conn_id = p.pop("connection_id")
    return await _ec.update_connection(db, conn_id, p)

async def _ent_conn_delete(db, user, **params):
    import services.enterprise_connections as _ec
    return await _ec.delete_connection(db, params["connection_id"])

async def _ent_conn_test(db, user, **params):
    import services.enterprise_connections as _ec
    return await _ec.test_connection(db, params["connection_id"])

async def _enterprise_catalog_list(db, user, **params):
    import services.enterprise_connections as _ec
    return {"items": _ec.list_idp_catalog(params.get("type"))}

async def _enterprise_admin_overview(db, user, **params):
    import services.enterprise_connections as _ec
    return await _ec.get_admin_portal_overview(db, params["org_id"])

async def _enterprise_scim_rotate_token(db, user, **params):
    import services.enterprise_connections as _ec
    return await _ec.rotate_scim_token(db, params["connection_id"])

async def _auth_discover(db, user, **params):
    import services.home_realm as _hrd
    return await _hrd.discover(db, params["email"])

async def _auth_discover_list(db, user, **params):
    import services.home_realm as _hrd
    mappings = await _hrd.list_mappings(db)
    return {"mappings": mappings, "total": len(mappings)}

async def _auth_discover_create(db, user, **params):
    import services.home_realm as _hrd
    return await _hrd.create_mapping(
        db,
        domain=params["domain"],
        idp_type=params["idp_type"],
        idp_config_id=params["idp_config_id"],
        idp_metadata=params.get("idp_metadata"),
    )

async def _auth_discover_delete(db, user, **params):
    import services.home_realm as _hrd
    return await _hrd.delete_mapping(db, params["domain"])

async def _ldap_config_create(db, user, **params):
    import services.ldap_auth as _ldap
    return await _ldap.create_config(db, **params)

async def _ldap_config_list(db, user, **params):
    import services.ldap_auth as _ldap
    items = await _ldap.list_configs(db, params["org_id"])
    return {"configs": items, "total": len(items)}

async def _ldap_config_get(db, user, **params):
    import services.ldap_auth as _ldap
    return await _ldap.get_config(db, params["config_id"])

async def _ldap_config_update(db, user, **params):
    import services.ldap_auth as _ldap
    p = dict(params)
    config_id = p.pop("config_id")
    return await _ldap.update_config(db, config_id, p)

async def _ldap_config_delete(db, user, **params):
    import services.ldap_auth as _ldap
    return await _ldap.delete_config(db, params["config_id"])

async def _ldap_config_test(db, user, **params):
    import services.ldap_auth as _ldap
    return await _ldap.test_connection(db, params["config_id"])

async def _ldap_sync(db, user, **params):
    import services.ldap_auth as _ldap
    return await _ldap.sync_directory_users(
        db,
        params["config_id"],
        limit=params.get("limit", 25),
        dry_run=params.get("dry_run", True),
    )

registry.register("ENTERPRISE.CONNECTION.CREATE", _ent_conn_create, EntConnCreateParams, auth_required=True,
    permissions=["sys.admin"], description="Create a SAML or OIDC enterprise connection for an org", category="ENTERPRISE")
registry.register("ENTERPRISE.CONNECTION.LIST", _ent_conn_list, EntConnListParams, auth_required=True,
    permissions=["sys.admin"], description="List enterprise connections for an org", category="ENTERPRISE")
registry.register("ENTERPRISE.CONNECTION.GET", _ent_conn_get, EntConnGetParams, auth_required=True,
    permissions=["sys.admin"], description="Get enterprise connection details", category="ENTERPRISE")
registry.register("ENTERPRISE.CONNECTION.UPDATE", _ent_conn_update, EntConnUpdateParams, auth_required=True,
    permissions=["sys.admin"], description="Update an enterprise connection", category="ENTERPRISE")
registry.register("ENTERPRISE.CONNECTION.DELETE", _ent_conn_delete, EntConnDeleteParams, auth_required=True,
    permissions=["sys.admin"], description="Delete an enterprise connection", category="ENTERPRISE")
registry.register("ENTERPRISE.CONNECTION.TEST", _ent_conn_test, EntConnTestParams, auth_required=True,
    permissions=["sys.admin"], description="Test connectivity to enterprise IdP", category="ENTERPRISE")


# ── SAML IdP catalog + enterprise portal ─────────────────────────────────────

class SAMLPresetGetParams(_NF_BM):
    preset_key: str

class SAMLApplyPresetParams(_NF_BM):
    org_id: str
    name: str
    preset_key: str
    variables: dict = {}
    overrides: dict = {}

class EnterprisePortalGetParams(_NF_BM):
    org_id: str

class EnterprisePortalBrandingUpdateParams(_NF_BM):
    org_id: str
    logo_url: str | None = None
    favicon_url: str | None = None
    primary_color: str | None = None
    secondary_color: str | None = None
    company_name: str | None = None
    custom_css: str | None = None
    font_family: str | None = None

class ManagedLoginPageGetParams(_NF_BM):
    app_id: str

class ManagedLoginPageUpdateParams(_NF_BM):
    app_id: str
    title: str | None = None
    subtitle: str | None = None
    logo_url: str | None = None
    primary_color: str | None = None
    secondary_color: str | None = None
    background_style: str | None = None
    font_family: str | None = None
    custom_css: str | None = None
    allowed_identity_providers: list[str] | None = None
    enable_password: bool | None = None
    enable_magic_link: bool | None = None
    enable_passkey: bool | None = None
    enable_email_otp: bool | None = None

async def _saml_catalog_list(db, user, **params):
    import services.saml_catalog as _catalog
    return {"presets": _catalog.list_presets()}

async def _saml_catalog_get(db, user, **params):
    import services.saml_catalog as _catalog
    return _catalog.get_preset(params["preset_key"])

async def _saml_catalog_apply(db, user, **params):
    import services.enterprise_portal as _portal
    return await _portal.configure_saml_connection_from_preset(
        db,
        org_id=params["org_id"],
        name=params["name"],
        preset_key=params["preset_key"],
        variables=params.get("variables"),
        overrides=params.get("overrides"),
    )

async def _enterprise_portal_get(db, user, **params):
    import services.enterprise_portal as _portal
    return await _portal.get_portal_overview(db, params["org_id"])

async def _enterprise_portal_branding_update(db, user, **params):
    import services.enterprise_portal as _portal
    p = dict(params)
    org_id = p.pop("org_id")
    return await _portal.update_portal_branding(db, org_id, p)

async def _managed_login_get(db, user, **params):
    import services.enterprise_portal as _portal
    return await _portal.get_managed_login_page(db, params["app_id"])

async def _managed_login_update(db, user, **params):
    import services.enterprise_portal as _portal
    p = dict(params)
    app_id = p.pop("app_id")
    return await _portal.update_managed_login_page(db, app_id, p)

registry.register("SAML.CATALOG.LIST", _saml_catalog_list, auth_required=True,
    permissions=["sys.admin"], description="List built-in SAML IdP presets (Okta, Azure AD, OneLogin, Keycloak)", category="SAML")
registry.register("SAML.CATALOG.GET", _saml_catalog_get, SAMLPresetGetParams, auth_required=True,
    permissions=["sys.admin"], description="Get one SAML IdP preset definition", category="SAML")
registry.register("SAML.CATALOG.APPLY", _saml_catalog_apply, SAMLApplyPresetParams, auth_required=True,
    permissions=["sys.admin"], description="Create an enterprise SAML connection from a catalog preset", category="SAML")
registry.register("ENTERPRISE.PORTAL.GET", _enterprise_portal_get, EnterprisePortalGetParams, auth_required=True,
    permissions=["sys.admin"], description="Return self-serve enterprise admin portal data for an organization", category="ENTERPRISE")
registry.register("ENTERPRISE.PORTAL.BRANDING.UPDATE", _enterprise_portal_branding_update, EnterprisePortalBrandingUpdateParams, auth_required=True,
    permissions=["sys.admin"], description="Update organization branding used by enterprise login and setup pages", category="ENTERPRISE")
registry.register("MANAGED_LOGIN.GET", _managed_login_get, ManagedLoginPageGetParams, auth_required=True,
    permissions=["sys.admin"], description="Get the managed login page configuration for an app", category="AUTH")
registry.register("MANAGED_LOGIN.UPDATE", _managed_login_update, ManagedLoginPageUpdateParams, auth_required=True,
    permissions=["sys.admin"], description="Update the managed login page configuration for an app", category="AUTH")


# ── User Impersonation ────────────────────────────────────────────────────────

class ImpersonateParams(_NF_BM):
    target_user_id: str

class ImpersonateEndParams(_NF_BM):
    impersonation_id: str

class ImpersonateStatusParams(_NF_BM):
    admin_user_id: str | None = None

async def _user_impersonate(db, user, **params):
    import services.impersonation as _imp
    return await _imp.create_impersonation_token(db, user.id, params["target_user_id"])

async def _user_impersonate_end(db, user, **params):
    import services.impersonation as _imp
    return await _imp.end_impersonation(db, params["impersonation_id"])

async def _user_impersonate_status(db, user, **params):
    import services.impersonation as _imp
    admin_id = params.get("admin_user_id") or user.id
    return await _imp.get_impersonation_status(db, admin_id)

registry.register("USER.IMPERSONATE", _user_impersonate, ImpersonateParams, auth_required=True,
    permissions=["sys.admin"], description="Start an impersonation session as another user (admin only)", category="USER")
registry.register("USER.IMPERSONATE.END", _user_impersonate_end, ImpersonateEndParams, auth_required=True,
    permissions=["sys.admin"], description="End an active impersonation session", category="USER")
registry.register("USER.IMPERSONATE.STATUS", _user_impersonate_status, ImpersonateStatusParams, auth_required=True,
    permissions=["sys.admin"], description="List impersonation sessions for an admin user", category="USER")


# ── Session Concurrency Limits ────────────────────────────────────────────────

class SessionLimitGetParams(_NF_BM):
    user_id: str

class SessionLimitSetParams(_NF_BM):
    plan: str
    max_sessions: int

async def _session_limit_get(db, user, **params):
    import services.session_limits as _sl
    count = await _sl.get_session_count(db, params["user_id"])
    return {"user_id": params["user_id"], "active_sessions": count, "default_limit": _sl.MAX_CONCURRENT_SESSIONS}

async def _session_limit_set(db, user, **params):
    import services.session_limits as _sl
    _sl.set_plan_limit(params["plan"], params["max_sessions"])
    return {"plan": params["plan"], "max_sessions": params["max_sessions"], "applied": True}

registry.register("SESSION.LIMIT.GET", _session_limit_get, SessionLimitGetParams, auth_required=True,
    permissions=["sys.admin"], description="Get active session count for a user and the applicable limit", category="SESSION")
registry.register("SESSION.LIMIT.SET", _session_limit_set, SessionLimitSetParams, auth_required=True,
    permissions=["sys.admin"], description="Set maximum concurrent sessions for a plan tier", category="SESSION")


# ── Bot Detection ─────────────────────────────────────────────────────────────

class BotDetectRegistrationParams(_NF_BM):
    ip: str
    email: str
    user_agent: str = ""
    timing_ms: float = 1000.0

class BotDetectLoginParams(_NF_BM):
    ip: str
    user_agent: str = ""
    attempts_last_hour: int = 0

class BotScoreParams(_NF_BM):
    ip: str
    email: str | None = None
    user_agent: str = ""
    timing_ms: float = 1000.0
    attempts_last_hour: int = 0

async def _bot_detect_registration(db, user, **params):
    from services.bot_detection import score_registration
    result = score_registration(
        ip=params["ip"],
        email=params.get("email", ""),
        user_agent=params.get("user_agent", ""),
        timing_ms=params.get("timing_ms", 1000.0),
    )
    return {"score": result.score, "signals": result.signals, "recommendation": result.recommendation}

async def _bot_detect_login(db, user, **params):
    from services.bot_detection import score_login
    result = score_login(
        ip=params["ip"],
        user_agent=params.get("user_agent", ""),
        attempts_last_hour=params.get("attempts_last_hour", 0),
    )
    return {"score": result.score, "signals": result.signals, "recommendation": result.recommendation}

registry.register("SECURITY.BOT_DETECT", _bot_detect_registration, BotDetectRegistrationParams, auth_required=True,
    permissions=["sys.admin"], description="Score a registration attempt for bot signals", category="SECURITY")
registry.register("SECURITY.BOT_SCORE", _bot_detect_login, BotDetectLoginParams, auth_required=True,
    permissions=["sys.admin"], description="Score a login attempt for bot signals", category="SECURITY")


# ── Webhook Signature Verification ───────────────────────────────────────────

class WebhookSigVerifyParams(_NF_BM):
    payload: str
    signature: str
    secret: str

async def _webhook_sig_verify(db, user, **params):
    import hashlib
    import hmac as _hmac
    expected = _hmac.new(
        params["secret"].encode(),
        params["payload"].encode(),
        hashlib.sha256,
    ).hexdigest()
    provided = params["signature"].removeprefix("sha256=")
    valid = _hmac.compare_digest(expected, provided)
    return {"valid": valid}

registry.register("WEBHOOK.SIGNATURE.VERIFY", _webhook_sig_verify, WebhookSigVerifyParams, auth_required=False,
    description="Verify HMAC-SHA256 webhook signature", category="WEBHOOK")


# ── Tenant Isolation Self-Test ────────────────────────────────────────────────

async def _tenant_isolation_test(db, user, **params):
    import services.tenant_isolation as _ti
    return await _ti.run_isolation_test(db)

registry.register("SYS.TENANT.VERIFY_ISOLATION", _tenant_isolation_test, auth_required=True,
    permissions=["sys.admin"], description="Run tenant data isolation self-test (creates/cleans temp data)", category="SYS")


# ── SMS Provider commands (multi-PSP router) ─────────────────────────────────

from pydantic import BaseModel as _SmsBM


class SmsListProvidersParams(_SmsBM):
    pass

class SmsSetDefaultProviderParams(_SmsBM):
    provider: str

class SmsSendParams(_SmsBM):
    to: str
    message: str
    provider: str | None = None


async def _sms_list_providers(db, user, **params):
    import services.sms as _sms  # noqa: F401
    from services.sms.router import list_providers
    return {"providers": list_providers()}


async def _sms_set_default_provider(db, user, **params):
    import services.sms as _sms  # noqa: F401
    from services.sms.router import get_provider, registered_names
    name = params["provider"]
    if name not in registered_names():
        from utils.errors import ValidationError
        raise ValidationError(f"Unknown SMS provider: {name}. Available: {registered_names()}")
    get_provider(name)
    from services.runtime_config import set_config_value
    await set_config_value(db, key="sms_provider", value=name)
    return {"ok": True, "provider": name, "note": "Persisted to runtime config; effective immediately on this worker and on every worker after restart (no env var needed)."}


async def _sms_send(db, user, **params):
    import services.sms as _sms  # noqa: F401
    from services.sms.router import send_sms
    result = await send_sms(to=params["to"], message=params["message"], provider=params.get("provider"))
    return {
        "success": result.success,
        "provider": result.provider,
        "message_id": result.message_id,
        "error": result.error,
    }


registry.register("SMS.LIST_PROVIDERS", _sms_list_providers, SmsListProvidersParams, auth_required=True,
    description="List every registered SMS provider and its availability", category="SMS")
registry.register("SMS.SET_DEFAULT_PROVIDER", _sms_set_default_provider, SmsSetDefaultProviderParams, auth_required=True,
    permissions=["sys.admin"], description="Set the default SMS provider", category="SMS")
registry.register("SMS.SEND", _sms_send, SmsSendParams, auth_required=True,
    permissions=["sys.admin"], description="Send an SMS via the configured provider", category="SMS")


# ── Email Provider commands (multi-provider router) ─────────────────────────

class EmailListProvidersParams(_SmsBM):
    pass

class EmailSetDefaultProviderParams(_SmsBM):
    provider: str

class EmailSendParams(_SmsBM):
    to: str
    subject: str
    html: str
    text: str | None = None
    from_addr: str | None = None
    reply_to: str | None = None
    provider: str | None = None


async def _email_list_providers(db, user, **params):
    import services.email as _em  # noqa: F401
    from services.email.router import list_providers
    return {"providers": list_providers()}


async def _email_set_default_provider(db, user, **params):
    import services.email as _em  # noqa: F401
    from services.email.router import get_provider, registered_names
    name = params["provider"]
    if name not in registered_names():
        from utils.errors import ValidationError
        raise ValidationError(f"Unknown email provider: {name}. Available: {registered_names()}")
    get_provider(name)
    from services.runtime_config import set_config_value
    await set_config_value(db, key="email_provider", value=name)
    return {"ok": True, "provider": name, "note": "Persisted to runtime config; effective immediately on this worker and on every worker after restart (no env var needed)."}


async def _email_send(db, user, **params):
    import services.email as _em  # noqa: F401
    from services.email.router import send_email
    result = await send_email(
        to=params["to"],
        subject=params["subject"],
        html=params["html"],
        text=params.get("text"),
        from_addr=params.get("from_addr"),
        reply_to=params.get("reply_to"),
        provider=params.get("provider"),
    )
    return {
        "success": result.success,
        "provider": result.provider,
        "message_id": result.message_id,
        "error": result.error,
    }


registry.register("EMAIL.LIST_PROVIDERS", _email_list_providers, EmailListProvidersParams, auth_required=True,
    permissions=["sys.admin"], description="List every registered email provider and its availability", category="EMAIL")
registry.register("EMAIL.SET_DEFAULT_PROVIDER", _email_set_default_provider, EmailSetDefaultProviderParams, auth_required=True,
    permissions=["sys.admin"], description="Set the default email provider", category="EMAIL")
registry.register("EMAIL.SEND", _email_send, EmailSendParams, auth_required=True,
    permissions=["sys.admin"], description="Send an email via the configured provider", category="EMAIL")


# ── Risk engine commands (SP5) ───────────────────────────────────────────────

class RiskAssessParams(_SmsBM):
    user_id: str | None = None
    is_new_user: bool = False
    login_attempts: int = 0
    is_from_untrusted_location: bool = False
    mfa_enabled: bool = True
    is_new_device: bool = False
    email_verified: bool = True


async def _risk_assess(db, user, **params):
    from services.risk_engine import RiskEngine
    signals = {k: v for k, v in params.items() if k != "user_id"}
    engine = RiskEngine(signals)
    score = engine.assess_risk()
    band = "critical" if score >= 70 else "high" if score >= 40 else "medium" if score >= 20 else "low"
    return {
        "score": score,
        "band": band,
        "reasons": engine.get_reasons(),
        "is_high": engine.is_high_risk(),
        "is_critical": engine.is_critical_risk(),
    }


registry.register("RISK.ASSESS", _risk_assess, RiskAssessParams, auth_required=True,
    description="Assess risk score for a set of login signals", category="RISK")


# ── Auth Flow Builder commands (SP6) ─────────────────────────────────────────

class FlowListParams(_SmsBM):
    trigger: str | None = None
    enabled_only: bool = False

class FlowGetParams(_SmsBM):
    id: str | None = None
    name: str | None = None

class FlowCreateParams(_SmsBM):
    name: str
    trigger: str
    definition: dict
    description: str | None = None
    enabled: bool = True

class FlowUpdateParams(_SmsBM):
    id: str
    name: str | None = None
    trigger: str | None = None
    definition: dict | None = None
    description: str | None = None
    enabled: bool | None = None

class FlowDeleteParams(_SmsBM):
    id: str

class FlowTestParams(_SmsBM):
    definition: dict
    context: dict = {}
    risk_score: int | None = None
    risk_band: str | None = None


def _flow_to_dict(f) -> dict:
    return {
        "id": f.id,
        "name": f.name,
        "trigger": f.trigger,
        "description": f.description,
        "definition": f.definition,
        "enabled": f.enabled,
        "version": f.version,
        "created_at": f.created_at.isoformat() if f.created_at else None,
        "updated_at": f.updated_at.isoformat() if f.updated_at else None,
    }


async def _flow_list(db, user, **params):
    from models.auth_flow import AuthFlow
    from sqlalchemy import select
    stmt = select(AuthFlow).order_by(AuthFlow.trigger, AuthFlow.name)
    if params.get("trigger"):
        stmt = stmt.where(AuthFlow.trigger == params["trigger"])
    if params.get("enabled_only"):
        stmt = stmt.where(AuthFlow.enabled.is_(True))
    result = await db.execute(stmt)
    flows = result.scalars().all()
    return {"flows": [_flow_to_dict(f) for f in flows], "count": len(flows)}


async def _flow_get(db, user, **params):
    from models.auth_flow import AuthFlow
    from sqlalchemy import select
    from utils.errors import NotFoundError, ValidationError
    stmt = select(AuthFlow)
    if params.get("id"):
        stmt = stmt.where(AuthFlow.id == params["id"])
    elif params.get("name"):
        stmt = stmt.where(AuthFlow.name == params["name"])
    else:
        raise ValidationError("must supply id or name")
    result = await db.execute(stmt)
    f = result.scalar_one_or_none()
    if not f:
        raise NotFoundError("flow not found")
    return _flow_to_dict(f)


async def _flow_create(db, user, **params):
    from models.auth_flow import AuthFlow
    from services.flow_engine import FlowError, run_flow
    from utils.errors import ValidationError
    try:
        await run_flow(params["definition"], context={}, risk_band="low")
    except FlowError as e:
        raise ValidationError(f"invalid flow definition: {e}")
    f = AuthFlow(
        name=params["name"],
        trigger=params["trigger"],
        definition=params["definition"],
        description=params.get("description"),
        enabled=params.get("enabled", True),
    )
    db.add(f)
    await db.commit()
    await db.refresh(f)
    return _flow_to_dict(f)


async def _flow_update(db, user, **params):
    from models.auth_flow import AuthFlow
    from services.flow_engine import FlowError, run_flow
    from sqlalchemy import select
    from utils.errors import NotFoundError, ValidationError
    result = await db.execute(select(AuthFlow).where(AuthFlow.id == params["id"]))
    f = result.scalar_one_or_none()
    if not f:
        raise NotFoundError("flow not found")
    if params.get("definition") is not None:
        try:
            await run_flow(params["definition"], context={}, risk_band="low")
        except FlowError as e:
            raise ValidationError(f"invalid flow definition: {e}")
        f.definition = params["definition"]
        f.version = (f.version or 1) + 1
    for field in ("name", "trigger", "description", "enabled"):
        if params.get(field) is not None:
            setattr(f, field, params[field])
    await db.commit()
    await db.refresh(f)
    return _flow_to_dict(f)


async def _flow_delete(db, user, **params):
    from models.auth_flow import AuthFlow
    from sqlalchemy import select
    from utils.errors import NotFoundError
    result = await db.execute(select(AuthFlow).where(AuthFlow.id == params["id"]))
    f = result.scalar_one_or_none()
    if not f:
        raise NotFoundError("flow not found")
    await db.delete(f)
    await db.commit()
    return {"deleted": True, "id": params["id"]}


async def _flow_test(db, user, **params):
    from services.flow_engine import FlowError, run_flow
    from utils.errors import ValidationError
    try:
        verdict = await run_flow(
            params["definition"],
            context=params.get("context") or {},
            risk_score=params.get("risk_score"),
            risk_band=params.get("risk_band"),
        )
    except FlowError as e:
        raise ValidationError(str(e))
    return verdict


registry.register("FLOW.LIST", _flow_list, FlowListParams, auth_required=True,
    permissions=["flow.read"], description="List all auth flows", category="FLOW")
registry.register("FLOW.GET", _flow_get, FlowGetParams, auth_required=True,
    permissions=["flow.read"], description="Get a single flow by id or name", category="FLOW")
registry.register("FLOW.CREATE", _flow_create, FlowCreateParams, auth_required=True,
    permissions=["flow.write"], description="Create a new auth flow", category="FLOW")
registry.register("FLOW.UPDATE", _flow_update, FlowUpdateParams, auth_required=True,
    permissions=["flow.write"], description="Update an existing flow", category="FLOW")
registry.register("FLOW.DELETE", _flow_delete, FlowDeleteParams, auth_required=True,
    permissions=["flow.write"], description="Delete an auth flow", category="FLOW")
registry.register("FLOW.TEST", _flow_test, FlowTestParams, auth_required=True,
    permissions=["flow.read"], description="Dry-run a flow definition against a sample context", category="FLOW")

# Task 12 patch — adds AUDIT.SEARCH, AUDIT.STATS, AUTH.INVALIDATE_RESET_TOKENS,
# DOWNLOAD.PRESIGN, MFA.REGENERATE_CODES, USER.EXPORT_DATA
# (FLAG.* singular aliases removed — audit P3: dead duplicate of FLAGS.*; UI uses FLAGS.*)
from pydantic import BaseModel as _TargetBM
from pydantic import Field as _TargetField


class AuthDiscoverCreateParams(_TargetBM):
    domain: str
    idp_type: str
    idp_config_id: str
    idp_metadata: dict | None = None


class AuthDiscoverDeleteParams(_TargetBM):
    domain: str


class SocialUnlinkParams(_TargetBM):
    provider: str


class EmailChangeRequestParams(_TargetBM):
    new_email: str
    current_password: str


class EmailChangeVerifyParams(_TargetBM):
    token: str


class OidcRotateSecretParams(_TargetBM):
    client_id: str
    grace_hours: int = _TargetField(default=24, ge=1, le=168)


class OidcListSecretsParams(_TargetBM):
    client_id: str


class ScimGroupsListParams(_TargetBM):
    filter: str | None = None
    start_index: int = 1
    count: int = 100


class ScimGroupsCreateParams(_TargetBM):
    display_name: str
    external_id: str | None = None
    members: list[dict] = []


class ScimGroupsGetParams(_TargetBM):
    group_id: str


class ScimGroupsReplaceParams(_TargetBM):
    group_id: str
    display_name: str
    external_id: str | None = None
    members: list[dict] = []


class ScimGroupsPatchParams(_TargetBM):
    group_id: str
    operations: list[dict]


class ScimGroupsDeleteParams(_TargetBM):
    group_id: str


async def _auth_discover(db, user, **params):
    import services.home_realm as _home_realm
    return await _home_realm.discover(db, email=params["email"])


async def _auth_discover_list(db, user, **params):
    import services.home_realm as _home_realm
    return {"mappings": await _home_realm.list_mappings(db)}


async def _auth_discover_create(db, user, **params):
    import services.home_realm as _home_realm
    return await _home_realm.create_mapping(
        db,
        domain=params["domain"],
        idp_type=params["idp_type"],
        idp_config_id=params["idp_config_id"],
        idp_metadata=params.get("idp_metadata"),
    )


async def _auth_discover_delete(db, user, **params):
    import services.home_realm as _home_realm
    return await _home_realm.delete_mapping(db, domain=params["domain"])


async def _auth_social_linked(db, user, **params):
    import services.social_unlink as _social_unlink
    return {"accounts": await _social_unlink.get_linked_accounts(db, user)}


async def _auth_social_unlink(db, user, **params):
    import services.social_unlink as _social_unlink
    return await _social_unlink.unlink_provider(db, user, params["provider"])


async def _auth_email_change_request(db, user, **params):
    import services.email_change as _email_change
    return await _email_change.request_email_change(
        db,
        user=user,
        new_email=params["new_email"],
        current_password=params["current_password"],
    )


async def _auth_email_change_verify(db, user, **params):
    import services.email_change as _email_change
    return await _email_change.verify_email_change(db, raw_token=params["token"])


async def _auth_email_change_cancel(db, user, **params):
    import services.email_change as _email_change
    return await _email_change.cancel_email_change(db, user=user)


async def _oidc_rotate_secret(db, user, **params):
    import services.oidc_client_secrets as _oidc_client_secrets
    return await _oidc_client_secrets.rotate_client_secret(
        db,
        client_id=params["client_id"],
        grace_hours=params["grace_hours"],
    )


async def _oidc_list_secrets(db, user, **params):
    import services.oidc_client_secrets as _oidc_client_secrets
    return {
        "client_id": params["client_id"],
        "secrets": await _oidc_client_secrets.list_client_secrets(db, params["client_id"]),
    }


async def _scim_groups_list(db, user, **params):
    import services.scim_groups as _scim_groups
    return await _scim_groups.scim_list_groups(
        db,
        filter_str=params.get("filter"),
        start_index=params.get("start_index", 1),
        count=params.get("count", 100),
    )


async def _scim_groups_create(db, user, **params):
    import services.scim_groups as _scim_groups
    payload = _scim_groups.ScimGroupPayload(
        displayName=params["display_name"],
        externalId=params.get("external_id"),
        members=params.get("members", []),
    )
    return await _scim_groups.scim_create_group(payload, db=db)


async def _scim_groups_get(db, user, **params):
    import services.scim_groups as _scim_groups
    group = await _scim_groups.scim_get_group(params["group_id"], db=db)
    return _scim_groups._group_to_scim(group)


async def _scim_groups_replace(db, user, **params):
    import services.scim_groups as _scim_groups
    payload = _scim_groups.ScimGroupPayload(
        displayName=params["display_name"],
        externalId=params.get("external_id"),
        members=params.get("members", []),
    )
    return await _scim_groups.scim_replace_group(params["group_id"], payload, db=db)


async def _scim_groups_patch(db, user, **params):
    import services.scim_groups as _scim_groups
    operations = [_scim_groups.ScimPatchOp(**op) for op in params["operations"]]
    return await _scim_groups.scim_patch_group(params["group_id"], operations, db=db)


async def _scim_groups_delete(db, user, **params):
    import services.scim_groups as _scim_groups
    deleted = await _scim_groups.scim_delete_group(params["group_id"], db=db)
    return {"deleted": deleted, "group_id": params["group_id"]}


registry.register("AUTH.DISCOVER", _auth_discover, AuthDiscoverParams, auth_required=False,
    description="Discover the correct IdP for an email domain", category="AUTH")
registry.register("AUTH.DISCOVER_LIST", _auth_discover_list, auth_required=True,
    permissions=["sys.admin"], description="List home realm discovery mappings", category="AUTH")
registry.register("AUTH.DISCOVER_CREATE", _auth_discover_create, AuthDiscoverCreateParams, auth_required=True,
    permissions=["sys.admin"], description="Create a home realm discovery mapping", category="AUTH")
registry.register("AUTH.DISCOVER_DELETE", _auth_discover_delete, AuthDiscoverDeleteParams, auth_required=True,
    permissions=["sys.admin"], description="Delete a home realm discovery mapping", category="AUTH")
registry.register("AUTH.SOCIAL_LINKED", _auth_social_linked, auth_required=True,
    description="List the current user's linked social providers", category="AUTH")
registry.register("AUTH.SOCIAL_UNLINK", _auth_social_unlink, SocialUnlinkParams, auth_required=True,
    description="Unlink a social provider from the current user's account", category="AUTH")
registry.register("AUTH.EMAIL_CHANGE_REQUEST", _auth_email_change_request, EmailChangeRequestParams, auth_required=True,
    description="Start a verified primary email change flow", category="AUTH")
registry.register("AUTH.EMAIL_CHANGE_VERIFY", _auth_email_change_verify, EmailChangeVerifyParams, auth_required=False,
    description="Verify a pending email change token", category="AUTH")
registry.register("AUTH.EMAIL_CHANGE_CANCEL", _auth_email_change_cancel, auth_required=True,
    description="Cancel the current user's pending email change", category="AUTH")
registry.register("OIDC.ROTATE_SECRET", _oidc_rotate_secret, OidcRotateSecretParams, auth_required=True,
    permissions=["sys.admin"], description="Rotate an OIDC client secret with overlap grace period", category="OIDC")
registry.register("OIDC.LIST_SECRETS", _oidc_list_secrets, OidcListSecretsParams, auth_required=True,
    permissions=["sys.admin"], description="List active and grace-period OIDC client secrets", category="OIDC")
registry.register("SCIM.GROUPS.LIST", _scim_groups_list, ScimGroupsListParams, auth_required=True,
    permissions=["sys.admin"], description="List SCIM groups", category="SCIM")
registry.register("SCIM.GROUPS.CREATE", _scim_groups_create, ScimGroupsCreateParams, auth_required=True,
    permissions=["sys.admin"], description="Create a SCIM group", category="SCIM")
registry.register("SCIM.GROUPS.GET", _scim_groups_get, ScimGroupsGetParams, auth_required=True,
    permissions=["sys.admin"], description="Get a SCIM group", category="SCIM")
registry.register("SCIM.GROUPS.REPLACE", _scim_groups_replace, ScimGroupsReplaceParams, auth_required=True,
    permissions=["sys.admin"], description="Replace a SCIM group", category="SCIM")
registry.register("SCIM.GROUPS.PATCH", _scim_groups_patch, ScimGroupsPatchParams, auth_required=True,
    permissions=["sys.admin"], description="Patch a SCIM group", category="SCIM")
registry.register("SCIM.GROUPS.DELETE", _scim_groups_delete, ScimGroupsDeleteParams, auth_required=True,
    permissions=["sys.admin"], description="Delete a SCIM group", category="SCIM")


# Audit/compliance, webhook queue, and experimentation targets
from schemas.compliance import (
    AuditStreamCreateParams,
    AuditStreamDeleteParams,
    AuditStreamTestParams,
    AuditVerifyIntegrityParams,
    ComplianceSetStatusParams,
    DpaAcceptanceListParams,
    DpaAcceptParams,
    DpaCreateParams,
)
from schemas.consent import ConsentDeleteTypeParams, ConsentHistoryParams, ConsentUpdateTypeParams
from schemas.experiment import (
    ExperimentAssignParams,
    ExperimentCreateParams,
    ExperimentDeleteParams,
    ExperimentResultsParams,
    ExperimentTrackParams,
)
from schemas.webhook import WebhookQueueProcessParams, WebhookQueueStatsParams


async def _audit_verify_integrity(db, user, **params):
    from services.audit import verify_audit_integrity
    return await verify_audit_integrity(db, limit=params.get("limit"))


async def _audit_stream_list(db, user, **params):
    from services.compliance import list_audit_stream_targets
    return {"targets": await list_audit_stream_targets(db)}


async def _audit_stream_create(db, user, **params):
    from services.compliance import create_audit_stream_target
    return await create_audit_stream_target(db, **params)


async def _audit_stream_delete(db, user, **params):
    from services.compliance import delete_audit_stream_target
    return await delete_audit_stream_target(db, params["name"])


async def _audit_stream_test(db, user, **params):
    from services.compliance import test_audit_stream_target
    return await test_audit_stream_target(db, params["name"])


async def _webhook_queue_process(db, user, **params):
    from services.webhook_service import WebhookService
    return await WebhookService.process_queue(db, limit=params.get("limit", 100))


async def _webhook_queue_stats(db, user, **params):
    from services.webhook_service import WebhookService
    return await WebhookService.queue_stats(db)


async def _experiment_create(db, user, **params):
    import services.ab_testing as _exp
    return await _exp.create_experiment(db, **params)


async def _experiment_list(db, user, **params):
    import services.ab_testing as _exp
    return {"experiments": await _exp.list_experiments(db)}


async def _experiment_assign(db, user, **params):
    import services.ab_testing as _exp
    subject = params.get("user_id") or (user.id if user else None)
    return await _exp.assign_variant(db, params["name"], str(subject))


async def _experiment_track(db, user, **params):
    import services.ab_testing as _exp
    subject = params.get("user_id") or (user.id if user else None)
    return await _exp.track_event(
        db,
        params["experiment_name"],
        str(subject),
        params["event_name"],
        params.get("value", 1.0),
    )


async def _experiment_results(db, user, **params):
    import services.ab_testing as _exp
    return await _exp.get_experiment_results(db, params["name"])


async def _experiment_delete(db, user, **params):
    import services.ab_testing as _exp
    return await _exp.delete_experiment(db, params["name"])


async def _consent_update_type(db, user, **params):
    import services.consent as _consent
    code = params.pop("code")
    updated = await _consent.update_consent_type(db, code, **params)
    if not updated:
        from utils.errors import NotFoundError
        raise NotFoundError("ConsentType", code)
    return updated


async def _consent_delete_type(db, user, **params):
    import services.consent as _consent
    deleted = await _consent.delete_consent_type(db, params["code"])
    return {"deleted": deleted, "code": params["code"]}


async def _consent_history(db, user, **params):
    import services.consent as _consent
    target_user_id = params.get("user_id") or user.id
    return {
        "history": await _consent.get_consent_history(
            db,
            target_user_id,
            consent_code=params.get("consent_code"),
            limit=params.get("limit", 50),
        )
    }


async def _dpa_create(db, user, **params):
    from services.compliance import create_dpa
    return await create_dpa(db, created_by=user.id if user else None, **params)


async def _dpa_list(db, user, **params):
    from services.compliance import list_dpa
    return {"agreements": await list_dpa(db)}


async def _dpa_accept(db, user, **params):
    from services.compliance import accept_dpa
    return await accept_dpa(
        db,
        version=params["version"],
        accepted_by_user_id=user.id,
        team_id=params.get("team_id"),
    )


async def _dpa_acceptances(db, user, **params):
    from services.compliance import list_dpa_acceptances
    return {
        "acceptances": await list_dpa_acceptances(
            db,
            team_id=params.get("team_id"),
            user_id=params.get("user_id"),
        )
    }


async def _compliance_get(db, user, **params):
    from services.compliance import get_compliance_status
    return await get_compliance_status(db)


async def _compliance_set(db, user, **params):
    from services.compliance import set_compliance_status
    return await set_compliance_status(db, updated_by=user.id if user else None, **params)


registry.register("AUDIT.VERIFY_INTEGRITY", _audit_verify_integrity, AuditVerifyIntegrityParams, auth_required=True,
    permissions=["audit.read"], description="Verify the audit log hash chain for tamper evidence", category="AUDIT")
registry.register("AUDIT.STREAM_TARGETS.LIST", _audit_stream_list, auth_required=True,
    permissions=["sys.admin"], description="List configured audit/SIEM stream targets", category="AUDIT")
registry.register("AUDIT.STREAM_TARGETS.CREATE", _audit_stream_create, AuditStreamCreateParams, auth_required=True,
    permissions=["sys.admin"], description="Create or update an audit/SIEM stream target", category="AUDIT")
registry.register("AUDIT.STREAM_TARGETS.DELETE", _audit_stream_delete, AuditStreamDeleteParams, auth_required=True,
    permissions=["sys.admin"], description="Delete an audit/SIEM stream target", category="AUDIT")
registry.register("AUDIT.STREAM_TARGETS.TEST", _audit_stream_test, AuditStreamTestParams, auth_required=True,
    permissions=["sys.admin"], description="Send a test payload to an audit/SIEM stream target", category="AUDIT")
registry.register("WEBHOOK.QUEUE.PROCESS", _webhook_queue_process, WebhookQueueProcessParams, auth_required=True,
    permissions=["sys.admin"], description="Process queued webhook deliveries", category="WEBHOOK")
registry.register("WEBHOOK.QUEUE.STATS", _webhook_queue_stats, WebhookQueueStatsParams, auth_required=True,
    permissions=["sys.admin"], description="Inspect queued webhook delivery backlog", category="WEBHOOK")
registry.register("EXPERIMENT.CREATE", _experiment_create, ExperimentCreateParams, auth_required=True,
    permissions=["sys.admin"], description="Create a scheduled experiment with fixed or bandit allocation", category="EXPERIMENT")
registry.register("EXPERIMENT.LIST", _experiment_list, auth_required=True,
    description="List all experiments and their schedule/state", category="EXPERIMENT")
registry.register("EXPERIMENT.ASSIGN", _experiment_assign, ExperimentAssignParams, auth_required=True,
    description="Assign a user to an experiment variant", category="EXPERIMENT")
registry.register("EXPERIMENT.TRACK", _experiment_track, ExperimentTrackParams, auth_required=True,
    description="Track an experiment event for a user", category="EXPERIMENT")
registry.register("EXPERIMENT.RESULTS", _experiment_results, ExperimentResultsParams, auth_required=True,
    description="Get experiment results with significance metrics", category="EXPERIMENT")
registry.register("EXPERIMENT.DELETE", _experiment_delete, ExperimentDeleteParams, auth_required=True,
    permissions=["sys.admin"], description="Delete an experiment and its assignments/events", category="EXPERIMENT")
registry.register("CONSENT.UPDATE_TYPE", _consent_update_type, ConsentUpdateTypeParams, auth_required=True,
    permissions=["sys.admin"], description="Update an existing consent type and version", category="CONSENT")
registry.register("CONSENT.DELETE_TYPE", _consent_delete_type, ConsentDeleteTypeParams, auth_required=True,
    permissions=["sys.admin"], description="Delete a consent type", category="CONSENT")
registry.register("CONSENT.HISTORY", _consent_history, ConsentHistoryParams, auth_required=True,
    description="Get consent decision history for the current or specified user", category="CONSENT")
registry.register("DPA.CREATE", _dpa_create, DpaCreateParams, auth_required=True,
    permissions=["sys.admin"], description="Create or update a data processing agreement", category="DPA")
registry.register("DPA.LIST", _dpa_list, auth_required=True,
    description="List data processing agreements", category="DPA")
registry.register("DPA.ACCEPT", _dpa_accept, DpaAcceptParams, auth_required=True,
    description="Accept the active version of a data processing agreement", category="DPA")
registry.register("DPA.ACCEPTANCES", _dpa_acceptances, DpaAcceptanceListParams, auth_required=True,
    permissions=["sys.admin"], description="List DPA acceptance records", category="DPA")
registry.register("COMPLIANCE.STATUS.GET", _compliance_get, auth_required=True,
    permissions=["sys.admin"], description="Get SOC2 and HIPAA compliance readiness status", category="COMPLIANCE")
registry.register("COMPLIANCE.STATUS.SET", _compliance_set, ComplianceSetStatusParams, auth_required=True,
    permissions=["sys.admin"], description="Update SOC2 or HIPAA readiness status metadata", category="COMPLIANCE")


# ── FGA / ENTITLEMENT explainability (authorization & entitlement debugging) ──
import services.entitlement_explain as _ent_explain_svc
import services.fga_explain as _fga_explain_svc


class FGAExplainParams(BaseModel):
    object_type: str
    object_id: str
    relation: str
    subject_type: str
    subject_id: str
    namespace: str = "default"
    max_depth: int = Field(5, ge=0, le=25)


class EntitlementExplainParams(BaseModel):
    product_id: str
    feature_key: str
    user_id: str | None = None


async def fga_explain(db, user, **params):
    return await _fga_explain_svc.explain_check(db, **{k: v for k, v in params.items() if k in ("object_type", "object_id", "relation", "subject_type", "subject_id", "namespace", "max_depth")})


async def entitlement_explain(db, user, **params):
    uid = params.get("user_id") or str(user.id)
    return await _ent_explain_svc.explain_entitlement(db, uid, params["product_id"], params["feature_key"])


registry.register("FGA.EXPLAIN", fga_explain, FGAExplainParams, auth_required=True, permissions=["sys.admin"], description="Explain why an FGA relation check passes or fails (authorization debugging)", category="FGA")
registry.register("ENTITLEMENT.EXPLAIN", entitlement_explain, EntitlementExplainParams, auth_required=True, permissions=["sys.admin"], description="Explain why a user has or lacks a feature entitlement", category="ENTITLEMENT")


from schemas.account_tools import (
    AuditSearchParams,
    AuditStatsParams,
    DownloadPresignParams,
    InvalidateResetTokensParams,
    MfaRegenerateCodesParams,
    UserExportDataParams,
)
from services.account_tools import (
    audit_search,
    audit_stats,
    download_presign,
    export_user_data,
    invalidate_reset_tokens,
    regenerate_mfa_recovery_codes,
)


async def audit_search_handler(db, user, **params):
    return await audit_search(db, **params)

async def audit_stats_handler(db, user, **params):
    return await audit_stats(db, **params)

async def download_presign_handler(db, user, **params):
    return await download_presign(db, user=user, **params)

async def mfa_regenerate_codes_handler(db, user, **params):
    user_id = _self_or_admin_uid(user, params)
    return await regenerate_mfa_recovery_codes(db, user_id=user_id)

async def user_export_data_handler(db, user, **params):
    user_id = params.get("user_id") or user.id
    if user_id != str(user.id) and not getattr(user, "is_superadmin", False):
        from utils.errors import ForbiddenError
        raise ForbiddenError("Cannot export data for another user")
    return await export_user_data(db, user_id=user_id,
        include_audit=params.get("include_audit", True),
        include_sessions=params.get("include_sessions", True))

async def invalidate_reset_tokens_handler(db, user, **params):
    return await invalidate_reset_tokens(user_id=params["user_id"], jti=params.get("jti"))

registry.register("AUDIT.SEARCH", audit_search_handler, AuditSearchParams, auth_required=True, permissions=["audit.read"], description="Search audit logs by command, result, user, or error text", category="AUDIT")
registry.register("AUDIT.STATS", audit_stats_handler, AuditStatsParams, auth_required=True, permissions=["audit.read"], description="Return audit log aggregate stats", category="AUDIT")
registry.register("DOWNLOAD.PRESIGN", download_presign_handler, DownloadPresignParams, auth_required=True, description="Generate a short-lived presigned download URL", category="DOWNLOAD")
registry.register("MFA.REGENERATE_CODES", mfa_regenerate_codes_handler, MfaRegenerateCodesParams, auth_required=True, description="Regenerate recovery codes for the current user", category="MFA")
registry.register("USER.EXPORT_DATA", user_export_data_handler, UserExportDataParams, auth_required=True, description="Export a user's profile, sessions, and audit data", category="USER")
registry.register("AUTH.INVALIDATE_RESET_TOKENS", invalidate_reset_tokens_handler, InvalidateResetTokensParams, auth_required=True, permissions=["sys.admin"], description="Invalidate outstanding reset tokens for a user", category="AUTH")

# ── HOOK.* command-bus shims (audit P1) ──────────────────────────────────────
# Expose the auth-hooks admin surface (services/auth_hooks.py, also at REST
# /auth-hooks) on the command bus so hosted/hooks.html works like every other
# admin page. Superadmin-gated via permissions=["sys.admin"].
import services.auth_hooks as hooks_svc


class HookListParams(BaseModel):
    trigger: str | None = None


class HookCreateParams(BaseModel):
    name: str
    trigger: str
    url: str
    secret: str | None = None
    timeout_ms: int = 5000
    order: int = 0
    enabled: bool = True


class HookUpdateParams(BaseModel):
    hook_id: str
    name: str | None = None
    trigger: str | None = None
    url: str | None = None
    secret: str | None = None
    timeout_ms: int | None = None
    order: int | None = None
    enabled: bool | None = None


class HookDeleteParams(BaseModel):
    hook_id: str


class HookTestParams(BaseModel):
    hook_id: str
    payload: dict = {}
    trigger: str | None = None


class HookSecretListParams(BaseModel):
    hook_id: str


class HookSecretSetParams(BaseModel):
    hook_id: str
    key: str
    value: str


class HookSecretDeleteParams(BaseModel):
    hook_id: str
    key: str


async def hook_list(db, user, **params):
    hooks = await hooks_svc.list_hooks(db, trigger=params.get("trigger"))
    return {"hooks": hooks, "valid_triggers": sorted(hooks_svc.VALID_TRIGGERS)}


async def hook_create(db, user, **params):
    hook = await hooks_svc.create_hook(
        db, params["name"], params["trigger"], params["url"],
        params.get("secret"), params.get("timeout_ms", 5000), params.get("order", 0),
    )
    if params.get("enabled") is False:
        updated = await hooks_svc.update_hook(db, hook["id"], enabled=False)
        if updated is not None:
            return updated
    return hook


async def hook_update(db, user, **params):
    fields = {k: v for k, v in params.items() if k != "hook_id" and v is not None}
    hook = await hooks_svc.update_hook(db, params["hook_id"], **fields)
    if hook is None:
        raise NotFoundError("Hook", params["hook_id"])
    return hook


async def hook_delete(db, user, **params):
    if not await hooks_svc.delete_hook(db, params["hook_id"]):
        raise NotFoundError("Hook", params["hook_id"])
    return {"deleted": True}


async def hook_test(db, user, **params):
    result = await hooks_svc.test_hook(
        db, params["hook_id"], params.get("payload") or {}, params.get("trigger")
    )
    if result is None:
        raise NotFoundError("Hook", params["hook_id"])
    return result


async def hook_secret_set(db, user, **params):
    return await hooks_svc.set_hook_secret(db, params["hook_id"], params["key"], params["value"])


async def hook_secret_list(db, user, **params):
    return {"secrets": await hooks_svc.list_hook_secrets(db, params["hook_id"])}


async def hook_secret_delete(db, user, **params):
    if not await hooks_svc.delete_hook_secret(db, params["hook_id"], params["key"]):
        raise NotFoundError("HookSecret", params["key"])
    return {"deleted": True}


async def hook_template_list(db, user, **params):
    return {"templates": hooks_svc.get_hook_templates()}


registry.register("HOOK.LIST", hook_list, HookListParams, auth_required=True, permissions=["sys.admin"], description="List auth hooks (optionally filtered by trigger)", category="HOOK")
registry.register("HOOK.CREATE", hook_create, HookCreateParams, auth_required=True, permissions=["sys.admin"], description="Create an auth hook", category="HOOK")
registry.register("HOOK.UPDATE", hook_update, HookUpdateParams, auth_required=True, permissions=["sys.admin"], description="Update an auth hook", category="HOOK")
registry.register("HOOK.DELETE", hook_delete, HookDeleteParams, auth_required=True, permissions=["sys.admin"], description="Delete an auth hook", category="HOOK")
registry.register("HOOK.TEST", hook_test, HookTestParams, auth_required=True, permissions=["sys.admin"], description="Fire a single auth hook with a test payload", category="HOOK")
registry.register("HOOK.SECRET.SET", hook_secret_set, HookSecretSetParams, auth_required=True, permissions=["sys.admin"], description="Set an encrypted secret on an auth hook", category="HOOK")
registry.register("HOOK.SECRET.LIST", hook_secret_list, HookSecretListParams, auth_required=True, permissions=["sys.admin"], description="List secret keys for an auth hook", category="HOOK")
registry.register("HOOK.SECRET.DELETE", hook_secret_delete, HookSecretDeleteParams, auth_required=True, permissions=["sys.admin"], description="Delete a secret from an auth hook", category="HOOK")
registry.register("HOOK.TEMPLATE.LIST", hook_template_list, auth_required=True, permissions=["sys.admin"], description="List available auth hook templates", category="HOOK")




