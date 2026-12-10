"""OIDC (OpenID Connect) provider — discovery, JWKS, authorize, token, userinfo.

Implements the Authorization Code flow per OpenID Connect Core 1.0.
Supports RS256/ES256/EdDSA signing, refresh token rotation (RFC 6749 §10.4),
per-client custom claims mapping, and consent gate.
"""

import base64
import hashlib
import json
import secrets
import time
from datetime import datetime, timedelta, timezone

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from config import get_settings
from models.oidc import OIDCClient, OIDCAuthorizationCode, OIDCRefreshToken
from models.user import User
from models.oauth_consent import OAuthConsentGrant
from utils.security import create_access_token, decode_token, hash_token
from utils.errors import AuthError, NotFoundError, ValidationError


def _get_issuer() -> str:
    s = get_settings()
    base = s.cors_origins[0] if s.cors_origins and s.cors_origins[0] != "*" else "https://auth.bastionary.dev"
    return base


def get_discovery_document() -> dict:
    """Return the OpenID Connect discovery document (.well-known/openid-configuration)."""
    s = get_settings()
    issuer = _get_issuer()
    return {
        "issuer": issuer,
        "authorization_endpoint": f"{issuer}/api/v1/oidc/authorize",
        "token_endpoint": f"{issuer}/api/v1/oidc/token",
        "userinfo_endpoint": f"{issuer}/api/v1/oidc/userinfo",
        "jwks_uri": f"{issuer}/api/v1/oidc/jwks",
        "registration_endpoint": f"{issuer}/api/v1/oidc/register",
        "revocation_endpoint": f"{issuer}/api/v1/oidc/revoke",
        "introspection_endpoint": f"{issuer}/api/v1/oidc/introspect",
        "response_types_supported": ["code"],
        "grant_types_supported": ["authorization_code", "refresh_token"],
        "subject_types_supported": ["public"],
        "id_token_signing_alg_values_supported": ["RS256", "ES256", "EdDSA", s.jwt_algorithm],
        "scopes_supported": ["openid", "email", "profile", "offline_access"],
        "token_endpoint_auth_methods_supported": ["client_secret_basic", "client_secret_post"],
        "claims_supported": [
            "sub", "iss", "aud", "exp", "iat", "name", "email", "email_verified",
            "preferred_username", "picture", "nonce", "auth_time",
        ],
        "code_challenge_methods_supported": ["S256"],
        "pushed_authorization_request_endpoint": f"{issuer}/api/v1/par/create",
        "require_pushed_authorization_requests": False,
    }


def get_jwks() -> dict:
    """Return the JSON Web Key Set for token verification.

    For RS256: returns RSA public key components (n, e) so clients can
    verify tokens locally without calling introspection.
    For HS256: returns a key identifier (no secret exposed).
    """
    from services.jwt_keys import get_jwks_document
    return get_jwks_document()


def introspect_token(access_token: str) -> dict:
    """Check if an access token is valid. Returns RFC 7662 introspection response.

    Uses proper JWT signature verification instead of raw base64 decode.
    """
    try:
        # Verify signature using the configured algorithm and key
        payload = decode_token(access_token)
        if not payload:
            return {"active": False}

        exp = payload.get("exp", 0)
        if time.time() > exp:
            return {"active": False}

        return {
            "active": True,
            "scope": payload.get("scope", "openid email profile"),
            "client_id": payload.get("aud", payload.get("app_id", "bastion")),
            "username": payload.get("email", ""),
            "sub": str(payload.get("sub", payload.get("user_id", ""))),
            "aud": payload.get("aud", "bastion"),
            "iss": _get_issuer(),
            "exp": exp,
            "iat": payload.get("iat", 0),
            "token_type": "Bearer",
        }
    except Exception:
        return {"active": False}


# ── Client validation ─────────────────────────────────────────────────────────


async def get_client(db: AsyncSession, client_id: str) -> OIDCClient:
    """Fetch and validate an OIDC client by client_id."""
    result = await db.execute(
        select(OIDCClient).where(OIDCClient.client_id == client_id, OIDCClient.enabled == True)
    )
    client = result.scalar_one_or_none()
    if not client:
        raise NotFoundError("OIDC Client", client_id)
    return client


def _validate_redirect_uri(client: OIDCClient, redirect_uri: str) -> None:
    """Ensure redirect_uri is registered for this client."""
    allowed = [u.strip() for u in client.redirect_uris.split("\n") if u.strip()]
    if redirect_uri not in allowed:
        raise ValidationError(f"redirect_uri not registered for client")


def _validate_scopes(requested: str, allowed: str) -> str:
    """Return the intersection of requested and allowed scopes."""
    req = set(requested.split()) if requested else {"openid"}
    ok = set(allowed.split())
    granted = req & ok
    if "openid" not in granted:
        granted.add("openid")
    return " ".join(sorted(granted))


# ── Authorization Code ─────────────────────────────────────────────────────────


async def authorize(
    db: AsyncSession,
    user: User,
    client_id: str,
    redirect_uri: str,
    scope: str = "openid",
    state: str | None = None,
    nonce: str | None = None,
    code_challenge: str | None = None,
    code_challenge_method: str | None = None,
) -> dict:
    """Validate the authorization request and issue an authorization code.

    Returns dict with 'code', 'state', and 'redirect_uri' for the caller to
    build the redirect response.
    """
    client = await get_client(db, client_id)
    _validate_redirect_uri(client, redirect_uri)
    granted_scope = _validate_scopes(scope, client.scopes)

    if code_challenge_method and code_challenge_method != "S256":
        raise ValidationError("Only S256 code_challenge_method is supported")

    # Consent gate — check if user has previously approved this client+scope
    if client.require_consent:
        requested_scopes = set(granted_scope.split())
        consent_result = await db.execute(
            select(OAuthConsentGrant).where(
                OAuthConsentGrant.user_id == user.id,
                OAuthConsentGrant.client_id == client_id,
            )
        )
        grant = consent_result.scalar_one_or_none()
        consented_scopes = set(grant.scopes.split()) if grant else set()
        if not requested_scopes.issubset(consented_scopes):
            raise ValidationError(
                "CONSENT_REQUIRED",
                extra={
                    "client_id": client_id,
                    "client_name": client.client_name,
                    "requested_scopes": list(requested_scopes - consented_scopes),
                }
            )

    code = secrets.token_urlsafe(48)

    auth_code = OIDCAuthorizationCode(
        code=code,
        client_id=client_id,
        user_id=user.id,
        redirect_uri=redirect_uri,
        scope=granted_scope,
        nonce=nonce,
        code_challenge=code_challenge,
        code_challenge_method=code_challenge_method,
        expires_at=(datetime.now(timezone.utc) + timedelta(minutes=5)).replace(tzinfo=None),
    )
    db.add(auth_code)
    await db.flush()

    return {
        "code": code,
        "state": state,
        "redirect_uri": redirect_uri,
    }


# ── Token Exchange ─────────────────────────────────────────────────────────────


async def token_exchange(
    db: AsyncSession,
    code: str,
    client_id: str,
    client_secret: str,
    redirect_uri: str,
    code_verifier: str | None = None,
) -> dict:
    """Exchange an authorization code for ID token + access token.

    Returns dict with access_token, id_token, token_type, expires_in, scope.
    """
    # Validate client credentials
    client = await get_client(db, client_id)
    if hash_token(client_secret) != client.client_secret_hash:
        raise AuthError("Invalid client credentials")

    # Fetch and validate the authorization code
    result = await db.execute(
        select(OIDCAuthorizationCode).where(
            OIDCAuthorizationCode.code == code,
            OIDCAuthorizationCode.client_id == client_id,
            OIDCAuthorizationCode.used == False,
        )
    )
    auth_code = result.scalar_one_or_none()
    if not auth_code:
        raise AuthError("Invalid or expired authorization code")

    if datetime.now(timezone.utc) > auth_code.expires_at.replace(tzinfo=timezone.utc):
        auth_code.used = True
        await db.flush()
        raise AuthError("Authorization code expired")

    if auth_code.redirect_uri != redirect_uri:
        raise AuthError("redirect_uri mismatch")

    # PKCE verification
    if auth_code.code_challenge:
        if not code_verifier:
            raise AuthError("code_verifier required (PKCE)")
        challenge = base64.urlsafe_b64encode(
            hashlib.sha256(code_verifier.encode()).digest()
        ).rstrip(b"=").decode()
        if challenge != auth_code.code_challenge:
            raise AuthError("PKCE verification failed")

    # Mark code as used
    auth_code.used = True
    await db.flush()

    # Fetch user
    user_result = await db.execute(select(User).where(User.id == auth_code.user_id))
    user = user_result.scalar_one_or_none()
    if not user or not user.is_active:
        raise AuthError("User account inactive")

    s = get_settings()
    issuer = _get_issuer()

    # Build ID token claims
    now = datetime.now(timezone.utc).replace(tzinfo=None)
    id_token_claims = {
        "aud": client_id,
        "iss_url": issuer,
        "auth_time": int(now.timestamp()),
    }
    if auth_code.nonce:
        id_token_claims["nonce"] = auth_code.nonce

    # Add profile/email claims based on scope
    scopes = set(auth_code.scope.split())
    if "email" in scopes:
        id_token_claims["email"] = user.email
        id_token_claims["email_verified"] = user.email_verified
    if "profile" in scopes:
        id_token_claims["name"] = user.display_name or user.username

    # Apply per-client custom claims mapping
    if client.custom_claims:
        for claim_name, user_field in client.custom_claims.items():
            val = getattr(user, user_field, None)
            if val is not None:
                id_token_claims[claim_name] = val

    # Create tokens using existing infrastructure
    id_token = create_access_token(
        user.id,
        extra=id_token_claims,
        token_type="id_token",
        expires_minutes=s.access_token_expire_minutes,
    )
    access_token = create_access_token(
        user.id,
        extra={"aud": client_id, "scope": auth_code.scope},
        token_type="access",
        expires_minutes=s.access_token_expire_minutes,
    )

    response: dict = {
        "access_token": access_token,
        "id_token": id_token,
        "token_type": "Bearer",
        "expires_in": s.access_token_expire_minutes * 60,
        "scope": auth_code.scope,
    }

    # Issue refresh token if offline_access scope was granted
    if "offline_access" in set(auth_code.scope.split()):
        raw_refresh = secrets.token_urlsafe(48)
        refresh_obj = OIDCRefreshToken(
            token_hash=hash_token(raw_refresh),
            client_id=client_id,
            user_id=user.id,
            scope=auth_code.scope,
            expires_at=(datetime.now(timezone.utc) + timedelta(days=s.refresh_token_expire_days)).replace(tzinfo=None),
        )
        db.add(refresh_obj)
        await db.flush()
        response["refresh_token"] = raw_refresh

    return response


# ── UserInfo ───────────────────────────────────────────────────────────────────


async def userinfo(db: AsyncSession, access_token: str) -> dict:
    """Decode the access token and return OIDC UserInfo claims.

    Returns standard OIDC userinfo response based on the token's scope.
    """
    payload = decode_token(access_token)
    if not payload:
        raise AuthError("Invalid access token")

    token_type = payload.get("type", "")
    if token_type not in ("access",):
        raise AuthError("Invalid token type for userinfo")

    user_id = payload.get("sub")
    if not user_id:
        raise AuthError("Invalid access token")

    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()
    if not user or not user.is_active:
        raise AuthError("User not found or inactive")

    scopes = set(payload.get("scope", "openid").split())

    claims: dict = {"sub": user.id}

    if "email" in scopes:
        claims["email"] = user.email
        claims["email_verified"] = user.email_verified

    if "profile" in scopes:
        claims["name"] = user.display_name or user.username
        claims["preferred_username"] = user.username
        if user.avatar_url:
            claims["picture"] = user.avatar_url

    return claims


async def refresh_token_exchange(
    db: AsyncSession,
    refresh_token: str,
    client_id: str,
    client_secret: str,
) -> dict:
    """Rotate a refresh token: revoke old, issue new (RFC 6749 §10.4).

    If the presented token is already revoked, the entire token family is
    revoked (reuse detection). Returns same shape as token_exchange().
    """
    client = await get_client(db, client_id)
    if hash_token(client_secret) != client.client_secret_hash:
        raise AuthError("Invalid client credentials")

    token_hash = hash_token(refresh_token)
    result = await db.execute(
        select(OIDCRefreshToken).where(OIDCRefreshToken.token_hash == token_hash)
    )
    stored = result.scalar_one_or_none()

    if not stored or stored.client_id != client_id:
        raise AuthError("Invalid refresh token")

    if stored.revoked:
        # Reuse detected — revoke entire family
        await db.execute(
            update(OIDCRefreshToken)
            .where(OIDCRefreshToken.family_id == stored.family_id)
            .values(revoked=True)
        )
        await db.flush()
        raise AuthError("Refresh token reuse detected — all sessions revoked")

    if datetime.now(timezone.utc) > stored.expires_at.replace(tzinfo=timezone.utc):
        stored.revoked = True
        await db.flush()
        raise AuthError("Refresh token expired")

    # Revoke the used token
    stored.revoked = True
    await db.flush()

    # Fetch user
    user_result = await db.execute(select(User).where(User.id == stored.user_id))
    user = user_result.scalar_one_or_none()
    if not user or not user.is_active:
        raise AuthError("User account inactive")

    s = get_settings()
    issuer = _get_issuer()

    now = datetime.now(timezone.utc).replace(tzinfo=None)
    id_token_claims: dict = {"aud": client_id, "iss_url": issuer, "auth_time": int(now.timestamp())}
    scopes = set(stored.scope.split())
    if "email" in scopes:
        id_token_claims["email"] = user.email
        id_token_claims["email_verified"] = user.email_verified
    if "profile" in scopes:
        id_token_claims["name"] = user.display_name or user.username

    if client.custom_claims:
        for claim_name, user_field in client.custom_claims.items():
            val = getattr(user, user_field, None)
            if val is not None:
                id_token_claims[claim_name] = val

    id_token = create_access_token(user.id, extra=id_token_claims, token_type="id_token",
                                   expires_minutes=s.access_token_expire_minutes)
    access_token = create_access_token(user.id,
                                       extra={"aud": client_id, "scope": stored.scope},
                                       token_type="access",
                                       expires_minutes=s.access_token_expire_minutes)

    # Issue new refresh token in same family
    raw_new = secrets.token_urlsafe(48)
    new_rt = OIDCRefreshToken(
        token_hash=hash_token(raw_new),
        client_id=client_id,
        user_id=user.id,
        scope=stored.scope,
        family_id=stored.family_id,
        expires_at=(datetime.now(timezone.utc) + timedelta(days=s.refresh_token_expire_days)).replace(tzinfo=None),
    )
    db.add(new_rt)
    await db.flush()

    return {
        "access_token": access_token,
        "id_token": id_token,
        "refresh_token": raw_new,
        "token_type": "Bearer",
        "expires_in": s.access_token_expire_minutes * 60,
        "scope": stored.scope,
    }


async def grant_consent(db: AsyncSession, user_id: str, client_id: str, scopes: str) -> dict:
    """Record that a user approved scopes for a client."""
    result = await db.execute(
        select(OAuthConsentGrant).where(
            OAuthConsentGrant.user_id == user_id,
            OAuthConsentGrant.client_id == client_id,
        )
    )
    existing = result.scalar_one_or_none()
    if existing:
        # Merge new scopes with existing
        merged = set(existing.scopes.split()) | set(scopes.split())
        existing.scopes = " ".join(sorted(merged))
    else:
        db.add(OAuthConsentGrant(user_id=user_id, client_id=client_id, scopes=scopes))
    await db.flush()
    return {"ok": True, "client_id": client_id, "scopes": scopes}


async def revoke_consent(db: AsyncSession, user_id: str, client_id: str) -> bool:
    """Remove a user's consent grant for a client."""
    result = await db.execute(
        select(OAuthConsentGrant).where(
            OAuthConsentGrant.user_id == user_id,
            OAuthConsentGrant.client_id == client_id,
        )
    )
    grant = result.scalar_one_or_none()
    if not grant:
        return False
    await db.delete(grant)
    await db.flush()
    return True


async def list_consents(db: AsyncSession, user_id: str) -> list[dict]:
    """List all consent grants for a user."""
    result = await db.execute(
        select(OAuthConsentGrant).where(OAuthConsentGrant.user_id == user_id)
    )
    return [
        {
            "client_id": g.client_id,
            "scopes": g.scopes,
            "granted_at": g.remembered_at.isoformat() if g.remembered_at else None,
        }
        for g in result.scalars().all()
    ]


def get_userinfo(user_data: dict) -> dict:
    """Format user data as an OIDC UserInfo response (legacy helper).

    Args:
        user_data: Dict with id, email, display_name fields (from Bastionary User model).
    """
    return {
        "sub": str(user_data.get("id", "")),
        "name": user_data.get("display_name", ""),
        "email": user_data.get("email", ""),
        "email_verified": True,
    }
