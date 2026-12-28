"""REST SAML 2.0 SSO routes — SP metadata, login initiation, ACS, SLO, config management."""

from database import get_db
from fastapi import APIRouter, Depends, Request
from fastapi.responses import RedirectResponse, Response
from middleware.auth import require_superadmin, require_user
from models.user import User
from pydantic import BaseModel
from schemas.user import UserOut
from services.saml_auth import (
    SAMLError,
    _db_config_to_saml_config,
    build_login_relay_state,
    build_saml_logout_redirect,
    create_authn_request,
    create_saml_session,
    generate_sp_metadata,
    get_saml_config,
    get_saml_config_for_app,
    parse_saml_response,
    provision_saml_user,
    upsert_saml_config,
    validate_saml_assertion,
)
from sqlalchemy.ext.asyncio import AsyncSession
from utils.client_ip import get_client_ip
from utils.errors import (
    BastionError,
    NotFoundError,
    ValidationError,
    error_response,
    internal_message,
    success_response,
)
from utils.redirect_safety import is_safe_return_url, saml_return_url_allowlist

router = APIRouter(prefix="/auth/saml", tags=["saml"])


# -- Request schemas ----------------------------------------------------------

class SAMLConfigGetRequest(BaseModel):
    app_id: str


class SAMLConfigUpdateRequest(BaseModel):
    app_id: str
    idp_entity_id: str
    idp_sso_url: str
    sp_entity_id: str
    sp_acs_url: str
    idp_slo_url: str = ""
    idp_certificate: str = ""
    sp_slo_url: str = ""
    attribute_mapping: dict[str, str] | None = None
    enabled: bool = True


class SAMLLoginRequest(BaseModel):
    app_id: str
    relay_state: str = ""


class SAMLSLORequest(BaseModel):
    app_id: str
    name_id: str
    session_index: str = ""


class SAMLMetadataRequest(BaseModel):
    app_id: str | None = None


# -- Endpoints ----------------------------------------------------------------

@router.post("/metadata")
async def saml_metadata(
    body: SAMLMetadataRequest,
    db: AsyncSession = Depends(get_db),
):
    """Return SP metadata XML for the given app (or default SP metadata)."""
    try:
        config = None
        if body.app_id:
            cfg = await get_saml_config_for_app(db, body.app_id)
            if cfg:
                config = _db_config_to_saml_config(cfg)
        xml = generate_sp_metadata(config)
        return Response(content=xml, media_type="application/xml")
    except BastionError as e:
        return error_response("SAML.METADATA", e.code, e.message)


@router.post("/login")
async def saml_login(
    body: SAMLLoginRequest,
    db: AsyncSession = Depends(get_db),
):
    """Initiate SAML login — returns redirect URL to the IdP.

    The client should redirect the user's browser to the returned URL.
    """
    try:
        cfg = await get_saml_config_for_app(db, body.app_id)
        if not cfg:
            raise NotFoundError("SAML configuration", body.app_id)
        if not cfg.enabled:
            raise ValidationError("SAML SSO is not enabled for this application")

        config = _db_config_to_saml_config(cfg)
        relay_state = build_login_relay_state(body.app_id, body.relay_state)
        request_id, redirect_url = create_authn_request(config, relay_state=relay_state)
        return success_response("SAML.LOGIN", {
            "request_id": request_id,
            "redirect_url": redirect_url,
        })
    except BastionError as e:
        return error_response("SAML.LOGIN", e.code, e.message)


@router.post("/acs")
async def saml_acs(
    request: Request,
    db: AsyncSession = Depends(get_db),
):
    """Assertion Consumer Service — receives the SAML Response POST from the IdP.

    This endpoint receives form-encoded SAMLResponse (base64) and optional
    RelayState. It validates the response, provisions/updates the user, issues
    a Bastionary JWT, and either redirects (if RelayState is a URL) or returns JSON.
    """
    try:
        form = await request.form()
        saml_response_b64 = form.get("SAMLResponse")
        relay_state = form.get("RelayState", "")

        if not saml_response_b64:
            raise SAMLError("Missing SAMLResponse in POST body")

        # We need to determine which app this is for. The RelayState may contain
        # the app_id, or we can parse the response's Destination/InResponseTo.
        # Convention: RelayState format is "app_id:return_url" or just "app_id"
        app_id = ""
        return_url = ""
        if relay_state:
            if ":" in relay_state and not relay_state.startswith("http"):
                parts = relay_state.split(":", 1)
                app_id = parts[0]
                return_url = parts[1] if len(parts) > 1 else ""
            elif relay_state.startswith("http"):
                return_url = relay_state
            else:
                app_id = relay_state

        # If no app_id from RelayState, try to find by matching Destination URL
        # across all SAML configs. For now, require app_id in relay state.
        if not app_id:
            # Try to find a SAML config that matches — check all enabled configs
            from models.saml import SAMLConfiguration
            from sqlalchemy import select as sa_select
            result = await db.execute(
                sa_select(SAMLConfiguration).where(SAMLConfiguration.enabled == True)
            )
            configs = result.scalars().all()
            if len(configs) == 1:
                app_id = configs[0].app_id
            elif len(configs) == 0:
                raise SAMLError("No SAML configurations found")
            else:
                raise SAMLError(
                    "Multiple SAML configurations exist — include app_id in RelayState"
                )

        cfg = await get_saml_config_for_app(db, app_id)
        if not cfg:
            raise SAMLError(f"No SAML configuration for app: {app_id}")
        if not cfg.enabled:
            raise SAMLError("SAML SSO is disabled for this application")

        config = _db_config_to_saml_config(cfg)

        # Parse and validate the SAML response (includes signature verification)
        assertion = parse_saml_response(str(saml_response_b64), config)

        validate_saml_assertion(assertion, config)

        # Provision/update user
        user = await provision_saml_user(
            db, assertion, cfg.attribute_mapping or config.attribute_mapping
        )

        # Create JWT session
        ip = get_client_ip(request, default=None)
        session_result = await create_saml_session(db, user, ip=ip)

        # If return_url is provided, redirect with tokens in the URL fragment.
        # Fragments are never sent to servers or logged in access/Referer logs,
        # unlike query params which leak credentials.
        if return_url:
            if not is_safe_return_url(return_url, saml_return_url_allowlist(cfg)):
                raise SAMLError("RelayState return_url is not an allowed redirect target")
            base = return_url.split("#", 1)[0]
            redirect_target = (
                f"{base}#"
                f"access_token={session_result['access_token']}"
                f"&refresh_token={session_result['refresh_token']}"
            )
            return RedirectResponse(url=redirect_target, status_code=302)

        # Otherwise return JSON
        user_data = UserOut.model_validate(session_result["user"]).model_dump()
        return success_response("SAML.ACS", {
            "access_token": session_result["access_token"],
            "refresh_token": session_result["refresh_token"],
            "token_type": "bearer",
            "user": user_data,
        })
    except SAMLError as e:
        return error_response("SAML.ACS", e.code, e.message)
    except BastionError as e:
        return error_response("SAML.ACS", e.code, e.message)
    except Exception as e:
        return error_response("SAML.ACS", "SAML_ERROR", internal_message("SAML.ACS", e))


@router.post("/slo")
async def saml_slo(
    body: SAMLSLORequest,
    user: User = Depends(require_user),
    db: AsyncSession = Depends(get_db),
):
    """Initiate Single Logout — returns redirect URL to the IdP SLO endpoint."""
    try:
        cfg = await get_saml_config_for_app(db, body.app_id)
        if not cfg:
            raise NotFoundError("SAML configuration", body.app_id)
        config = _db_config_to_saml_config(cfg)

        redirect_url = build_saml_logout_redirect(
            config,
            name_id=body.name_id,
            session_index=body.session_index,
        )
        return success_response("SAML.SLO", {
            "redirect_url": redirect_url,
        })
    except BastionError as e:
        return error_response("SAML.SLO", e.code, e.message)


@router.get("/config")
async def saml_config_get(
    app_id: str,
    user: User = Depends(require_superadmin),
    db: AsyncSession = Depends(get_db),
):
    """Get SAML configuration for an app (superadmin only)."""
    try:
        config = await get_saml_config(db, app_id)
        return success_response("SAML.CONFIG_GET", config)
    except BastionError as e:
        return error_response("SAML.CONFIG_GET", e.code, e.message)


@router.put("/config")
async def saml_config_update(
    body: SAMLConfigUpdateRequest,
    user: User = Depends(require_superadmin),
    db: AsyncSession = Depends(get_db),
):
    """Create or update SAML configuration for an app (superadmin only)."""
    try:
        result = await upsert_saml_config(
            db,
            app_id=body.app_id,
            idp_entity_id=body.idp_entity_id,
            idp_sso_url=body.idp_sso_url,
            idp_slo_url=body.idp_slo_url,
            idp_certificate=body.idp_certificate,
            sp_entity_id=body.sp_entity_id,
            sp_acs_url=body.sp_acs_url,
            sp_slo_url=body.sp_slo_url,
            attribute_mapping=body.attribute_mapping,
            enabled=body.enabled,
        )
        return success_response("SAML.CONFIG_UPDATE", result)
    except BastionError as e:
        return error_response("SAML.CONFIG_UPDATE", e.code, e.message)
