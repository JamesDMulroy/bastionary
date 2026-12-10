"""REST WebAuthn routes — passkey/FIDO2 registration and authentication."""

from urllib.parse import urlparse

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from config import get_settings
from database import get_db
from middleware.auth import require_user, require_not_impersonating
from models.user import User
# Import the challenge store module at top level so its ORM models
# (WebAuthnChallenge, WebAuthnCredentialDB) register with Base.metadata before
# create_all runs on dev SQLite startup. Prod Postgres gets them via the
# b4d7e91a0c33 Alembic migration.
import services.webauthn_challenges  # noqa: F401
from services.webauthn_service import (
    generate_registration_options,
    verify_registration,
    generate_authentication_options,
    verify_authentication,
    list_user_credentials,
    revoke_credential,
    get_user_credential,
)
from utils.errors import BastionError, error_response, success_response

router = APIRouter(prefix="/auth/webauthn", tags=["webauthn"])


# -- Server-derived RP identity ----------------------------------------------
#
# SECURITY: WebAuthn's RP ID and origin MUST be sourced from server
# configuration, never from the client request body. A client-supplied RP ID
# allows an attacker to register a credential bound to an attacker-controlled
# origin (e.g. evil.com) and later present it to Bastionary, completing an
# identity takeover. All ceremonies below derive RP ID and origin from
# settings.app_url.

def _server_rp_id() -> str:
    """Derive the RP ID (effective domain) from settings.app_url."""
    settings = get_settings()
    hostname = urlparse(settings.app_url).hostname
    if not hostname:
        # Configuration error — refuse to proceed rather than fall back to a
        # client-controllable or insecure default.
        raise HTTPException(
            status_code=500,
            detail="Server WebAuthn config error: BASTION_APP_URL has no hostname",
        )
    return hostname


def _server_rp_origin() -> str:
    """Canonical origin used by the WebAuthn ceremony (matches app_url)."""
    return get_settings().app_url


def _allowed_origins() -> set[str]:
    """Set of origins acceptable in clientDataJSON.origin during verification.

    Built from settings.app_url plus https://hostname and https://www.hostname.
    Optionally extended by an explicit settings.webauthn_allowed_origins list
    if/when that field is added to config.Settings.
    """
    settings = get_settings()
    hostname = _server_rp_id()
    origins: set[str] = {
        settings.app_url,
        f"https://{hostname}",
        f"https://www.{hostname}",
    }
    extra = getattr(settings, "webauthn_allowed_origins", None)
    if extra:
        for o in extra:
            if o:
                origins.add(o)
    return origins


def _validate_assertion_origin(reported_origin: str) -> None:
    """Reject assertion responses whose reported origin is not in the allowlist."""
    if reported_origin not in _allowed_origins():
        raise HTTPException(
            status_code=400,
            detail=f"WebAuthn origin not permitted: {reported_origin!r}",
        )


# -- Schemas ------------------------------------------------------------------
#
# NOTE: rp_id and rp_origin are intentionally NOT accepted from the client.
# They are derived server-side from settings.app_url. Do not re-add them.

class RegisterOptionsRequest(BaseModel):
    rp_name: str = "Bastionary"


class RegisterVerifyRequest(BaseModel):
    challenge_id: str
    response: dict
    device_name: str = ""


class LoginOptionsRequest(BaseModel):
    user_id: str


class LoginVerifyRequest(BaseModel):
    challenge_id: str
    credential_id: str
    response: dict


class RevokeCredentialRequest(BaseModel):
    credential_id: str


# -- Endpoints ----------------------------------------------------------------

@router.post("/register-options")
async def webauthn_register_options(
    body: RegisterOptionsRequest,
    user: User = Depends(require_user),
    _not_imp: User = Depends(require_not_impersonating),
    db: AsyncSession = Depends(get_db),
):
    try:
        options = await generate_registration_options(
            db,
            user_id=user.id,
            user_name=user.username,
            user_display_name=user.display_name or user.username,
            rp_id=_server_rp_id(),
            rp_name=body.rp_name,
        )
        return success_response("WEBAUTHN.REGISTER_OPTIONS", options)
    except BastionError as e:
        return error_response("WEBAUTHN.REGISTER_OPTIONS", e.code, e.message)


@router.post("/register-verify")
async def webauthn_register_verify(
    body: RegisterVerifyRequest,
    user: User = Depends(require_user),
    _not_imp: User = Depends(require_not_impersonating),
    db: AsyncSession = Depends(get_db),
):
    try:
        # Server-side origin validation against the allowlist before handing
        # off to the ceremony verifier (which strictly compares against the
        # canonical rp_origin).
        client_data = body.response.get("response", {}) if isinstance(body.response, dict) else {}
        # We can't decode clientDataJSON here without duplicating the service
        # logic; the service already enforces an exact-origin match against
        # the rp_origin we pass in (the canonical one). The allowlist is
        # primarily relevant for assertion responses (login). Registration
        # requires the strict canonical origin.
        _ = client_data  # reserved for future cross-origin allowlist usage

        resp = dict(body.response)
        if body.device_name:
            resp["device_name"] = body.device_name
        credential = await verify_registration(
            db,
            challenge_id=body.challenge_id,
            response=resp,
            rp_id=_server_rp_id(),
            rp_origin=_server_rp_origin(),
        )
        return success_response("WEBAUTHN.REGISTER_VERIFY", {
            "credential_id": credential.credential_id,
            "device_name": credential.device_name,
            "created_at": credential.created_at.isoformat(),
        })
    except BastionError as e:
        return error_response("WEBAUTHN.REGISTER_VERIFY", e.code, e.message)


@router.post("/login-options")
async def webauthn_login_options(
    body: LoginOptionsRequest,
    db: AsyncSession = Depends(get_db),
):
    try:
        credentials = await list_user_credentials(db, body.user_id)
        if not credentials:
            return error_response("WEBAUTHN.LOGIN_OPTIONS", "NO_CREDENTIALS",
                                  "No WebAuthn credentials registered for this user")
        options = await generate_authentication_options(
            db,
            user_id=body.user_id,
            credentials=credentials,
            rp_id=_server_rp_id(),
        )
        return success_response("WEBAUTHN.LOGIN_OPTIONS", options)
    except BastionError as e:
        return error_response("WEBAUTHN.LOGIN_OPTIONS", e.code, e.message)


@router.post("/login-verify")
async def webauthn_login_verify(
    body: LoginVerifyRequest,
    db: AsyncSession = Depends(get_db),
):
    try:
        # Locate the credential from the DB-backed store. The assertion must
        # carry response.user_id so we can scope the lookup to that user.
        login_user_id = body.response.get("user_id", "") if isinstance(body.response, dict) else ""
        if not login_user_id:
            return error_response("WEBAUTHN.LOGIN_VERIFY", "MISSING_USER_ID",
                                  "response.user_id is required to locate the credential")
        cred = await get_user_credential(db, login_user_id, body.credential_id)
        if not cred:
            return error_response("WEBAUTHN.LOGIN_VERIFY", "CREDENTIAL_NOT_FOUND",
                                  "Credential not found")

        # Validate the assertion's reported origin against the server-side
        # allowlist BEFORE invoking the ceremony verifier. This rejects
        # assertions whose clientDataJSON.origin is not one of the origins we
        # actually serve, defending against credentials that may have been
        # provisioned under a foreign origin.
        import base64 as _b64
        import json as _json
        try:
            client_data_b64 = body.response.get("response", {}).get("clientDataJSON", "")
            padding = 4 - len(client_data_b64) % 4
            if padding != 4:
                client_data_b64 = client_data_b64 + ("=" * padding)
            client_data_bytes = _b64.urlsafe_b64decode(client_data_b64)
            client_data = _json.loads(client_data_bytes)
            reported_origin = client_data.get("origin", "")
        except Exception:
            reported_origin = ""
        _validate_assertion_origin(reported_origin)

        await verify_authentication(
            db,
            challenge_id=body.challenge_id,
            response=body.response,
            credential=cred,
            rp_id=_server_rp_id(),
            rp_origin=reported_origin,  # already validated to be in allowlist
        )
        return success_response("WEBAUTHN.LOGIN_VERIFY", {
            "verified": True,
            "user_id": cred["user_id"],
            "credential_id": cred["credential_id"],
        })
    except BastionError as e:
        return error_response("WEBAUTHN.LOGIN_VERIFY", e.code, e.message)


@router.get("/credentials")
async def webauthn_list_credentials(
    user: User = Depends(require_user),
    db: AsyncSession = Depends(get_db),
):
    credentials = await list_user_credentials(db, user.id)
    return success_response("WEBAUTHN.LIST_CREDENTIALS", {
        "credentials": [
            {
                "credential_id": c["credential_id"],
                "device_name": c["device_name"],
                "aaguid": c["aaguid"],
                "sign_count": c["sign_count"],
                "created_at": c["created_at"],
            }
            for c in credentials
        ]
    })


@router.post("/revoke")
async def webauthn_revoke_credential(
    body: RevokeCredentialRequest,
    user: User = Depends(require_user),
    _not_imp: User = Depends(require_not_impersonating),
    db: AsyncSession = Depends(get_db),
):
    removed = await revoke_credential(db, user.id, body.credential_id)
    if not removed:
        return error_response("WEBAUTHN.REVOKE", "NOT_FOUND", "Credential not found")
    return success_response("WEBAUTHN.REVOKE", {"revoked": True, "credential_id": body.credential_id})
