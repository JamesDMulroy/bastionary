# SAML wrapper service using python3-saml if available, falling back to internal saml_auth.
from __future__ import annotations

from typing import Optional, Tuple
from fastapi import Request
from sqlalchemy.ext.asyncio import AsyncSession

from utils.client_ip import get_client_ip

try:
    # Optional dependency
    HAVE_PYTHON3_SAML = True
except Exception:
    HAVE_PYTHON3_SAML = False

from services.saml_auth import (
    SAMLConfig,
    SAMLError,
    _db_config_to_saml_config,
    get_saml_config_for_app,
    generate_sp_metadata,
    create_authn_request,
    parse_saml_response,
    validate_saml_assertion,
    provision_saml_user,
    create_saml_session,
    build_login_relay_state,
)


async def _load_cfg(db: AsyncSession, app_id: str) -> SAMLConfig:
    cfg = await get_saml_config_for_app(db, app_id)
    if not cfg:
        raise SAMLError(f"No SAML configuration for app: {app_id}")
    if not cfg.enabled:
        raise SAMLError("SAML SSO is disabled for this application")
    return _db_config_to_saml_config(cfg)


async def get_metadata(db: AsyncSession, app_id: Optional[str] = None) -> str:
    # For now, reuse internal generator. If python3-saml is present, we could
    # render via OneLogin settings, but internal covers our needs.
    if app_id:
        cfg = await get_saml_config_for_app(db, app_id)
        if cfg:
            return generate_sp_metadata(_db_config_to_saml_config(cfg))
    return generate_sp_metadata(None)


async def initiate_login(db: AsyncSession, app_id: str, relay_state: str = "") -> Tuple[str, str]:
    config = await _load_cfg(db, app_id)
    return create_authn_request(config, relay_state=build_login_relay_state(app_id, relay_state))


async def process_acs(db: AsyncSession, request: Request) -> dict:
    form = await request.form()
    saml_response_b64 = form.get("SAMLResponse")
    relay_state = form.get("RelayState", "")
    if not saml_response_b64:
        raise SAMLError("Missing SAMLResponse in POST body")

    # Determine app_id from relay_state convention: "app_id:return_url" or just app_id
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

    if not app_id:
        # Fallback: if exactly one config exists and enabled, use it
        from sqlalchemy import select as sa_select
        from models.saml import SAMLConfiguration
        result = await db.execute(
            sa_select(SAMLConfiguration).where(SAMLConfiguration.enabled == True)
        )
        configs = result.scalars().all()
        if len(configs) == 1:
            app_id = configs[0].app_id
        elif len(configs) == 0:
            raise SAMLError("No SAML configurations found")
        else:
            raise SAMLError("Multiple SAML configurations exist - include app_id in RelayState")

    config = await _load_cfg(db, app_id)

    # Parse, validate, and provision user using internal logic
    assertion = parse_saml_response(str(saml_response_b64), config)
    validate_saml_assertion(assertion, config)

    db_cfg = await get_saml_config_for_app(db, app_id)
    attribute_mapping = (db_cfg.attribute_mapping if db_cfg and db_cfg.attribute_mapping else config.attribute_mapping)

    user = await provision_saml_user(db, assertion, attribute_mapping)
    ip = get_client_ip(request, default=None)
    session_result = await create_saml_session(db, user, ip=ip)
    session_result["return_url"] = return_url
    return session_result
