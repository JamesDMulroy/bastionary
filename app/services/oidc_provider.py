"""OIDC (OpenID Connect) provider — discovery, JWKS, authorize, token, userinfo.

Implements the Authorization Code flow per OpenID Connect Core 1.0.
Supports RS256/ES256/EdDSA signing, refresh token rotation (RFC 6749 §10.4),
per-client custom claims mapping, and consent gate.
"""

import base64
import hashlib
import secrets
import time
from datetime import UTC, datetime, timedelta

from models.oidc import OIDCAuthorizationCode, OIDCClient, OIDCRefreshToken
from models.oidc_consent import OidcConsentGrant
from models.user import Session, User
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession
from utils.errors import AuthError, BastionError, NotFoundError, ValidationError
from utils.security import create_access_token, decode_token, hash_token

import services.oidc_client_secrets as secret_svc
from config import get_settings


def _get_issuer() -> str:
    s = get_settings()
    return s.app_url.rstrip("/")


def _issue_id_token(user_id: str, claims: dict, expires_minutes: int) -> str:
    """Build + RS256-sign an OIDC id_token. Sets the registered claims (sub, iss,
    iat, exp, auth_time) with correct UTC epochs and merges the caller's claims
    (aud, nonce, email, name, custom). Signed asymmetrically so RPs can verify via
    JWKS (NXT-36 F6: standard `iss` not `iss_url`, auth_time computed from an
    aware UTC datetime — a naive .timestamp() was off by the host's UTC offset; F7:
    RS256 not the symmetric default)."""
    from services.jwt_keys import sign_id_token
    now = datetime.now(UTC)
    payload = {
        "sub": str(user_id),
        "iss": _get_issuer(),
        "type": "id_token",
        "iat": int(now.timestamp()),
        "exp": int((now + timedelta(minutes=expires_minutes)).timestamp()),
    }
    payload.update(claims)
    payload.setdefault("auth_time", int(now.timestamp()))
    return sign_id_token(payload)


def _issue_oidc_access_token(user_id: str, extra: dict, expires_minutes: int | None = None) -> str:
    """Build + RS256-sign an access token for an OIDC client. Relying parties
    (Bastionary Mail, any OIDC library) verify access tokens against JWKS and
    check ``iss``, so these carry the issuer and use the published RSA key,
    never the symmetric first-party default. ``decode_token`` accepts them."""
    from services.jwt_keys import sign_id_token
    minutes = expires_minutes or get_settings().access_token_expire_minutes
    now = datetime.now(UTC)
    payload = {
        "sub": str(user_id),
        "iss": _get_issuer(),
        "type": "access",
        "iat": int(now.timestamp()),
        "exp": int((now + timedelta(minutes=minutes)).timestamp()),
    }
    payload.update(extra)
    return sign_id_token(payload)


def get_discovery_document() -> dict:
    """Return the OpenID Connect discovery document (.well-known/openid-configuration).

    Every URL listed here must be a real route (tests/auto/test_discovery_endpoints_resolve.py).
    No registration_endpoint: client registration is superadmin-only, not open
    RFC 7591 dynamic registration, so it is not advertised to clients.
    """
    s = get_settings()
    issuer = _get_issuer()
    return {
        "issuer": issuer,
        "authorization_endpoint": f"{issuer}/api/oidc/authorize",
        "token_endpoint": f"{issuer}/api/oidc/token",
        "userinfo_endpoint": f"{issuer}/api/oidc/userinfo",
        "jwks_uri": f"{issuer}/api/oidc/jwks",
        "revocation_endpoint": f"{issuer}/api/oidc/revoke",
        "introspection_endpoint": f"{issuer}/api/oidc/introspect",
        "end_session_endpoint": f"{issuer}/api/oidc/logout",
        "response_types_supported": ["code"],
        "grant_types_supported": ["authorization_code", "refresh_token", "client_credentials"],
        "subject_types_supported": ["public"],
        "id_token_signing_alg_values_supported": ["RS256", "ES256", "EdDSA", s.jwt_algorithm],
        "scopes_supported": ["openid", "email", "profile", "offline_access"],
        "token_endpoint_auth_methods_supported": ["client_secret_basic", "client_secret_post", "none"],
        "claims_supported": [
            "sub", "iss", "aud", "exp", "iat", "name", "email", "email_verified",
            "preferred_username", "picture", "nonce", "auth_time",
        ],
        "code_challenge_methods_supported": ["S256"],
        "pushed_authorization_request_endpoint": f"{issuer}/api/oauth/par",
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

        # Only bearer access tokens are introspectable. Refresh, reset, step-up,
        # MFA-challenge and other single-purpose tokens must never read as active.
        if payload.get("type") not in ("access", "m2m"):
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


# ── Client registration ────────────────────────────────────────────────────────


async def create_client(
    db: AsyncSession,
    client_name: str,
    redirect_uris: list[str] | str,
    scopes: str = "openid email profile",
    require_consent: bool = True,
    public: bool = False,
) -> dict:
    """Register a new OIDC client and return its credentials (NXT-36 F5).

    A public client (public=True) gets no secret and must use S256 PKCE; it is
    for apps that cannot keep a secret, such as a phone app.
    The plaintext client_secret is returned ONCE — only its hash is stored. The
    route gates it to superadmins (controlled IdP, not open dynamic
    registration), so the discovery document does not advertise it.
    """
    if not client_name or not client_name.strip():
        raise ValidationError("client_name is required")
    if isinstance(redirect_uris, str):
        uris = [u.strip() for u in redirect_uris.splitlines() if u.strip()]
    else:
        uris = [u.strip() for u in redirect_uris if u and u.strip()]
    if not uris:
        raise ValidationError("at least one redirect_uri is required")

    client_id = secrets.token_urlsafe(24)
    raw_secret = None if public else secrets.token_urlsafe(32)
    method = "none" if public else "client_secret_post"
    client = OIDCClient(
        client_id=client_id,
        client_secret_hash="" if public else hash_token(raw_secret),
        token_endpoint_auth_method=method,
        client_name=client_name.strip(),
        redirect_uris="\n".join(uris),
        scopes=scopes or "openid email profile",
        enabled=True,
        require_consent=require_consent,
    )
    db.add(client)
    await db.flush()
    out = {
        "client_id": client_id,
        "client_name": client.client_name,
        "redirect_uris": uris,
        "scopes": client.scopes,
        "require_consent": client.require_consent,
        "token_endpoint_auth_method": method,
    }
    if raw_secret is not None:
        out["client_secret"] = raw_secret  # shown once
    return out


def is_public_client(client: OIDCClient) -> bool:
    return (client.token_endpoint_auth_method or "") == "none"


async def authenticate_client(
    db: AsyncSession,
    client_id: str,
    client_secret: str | None,
    *,
    allow_public: bool,
    message: str = "Invalid client credentials",
) -> OIDCClient:
    """Check a client at the token endpoint (RFC 6749 §2.3, OAuth 2.1 §2.4).

    A confidential client must present its current secret, or a rotated one
    still inside its grace period. A public client presents no secret, and only
    the grants that allow_public permits may use it.
    """
    client = await get_client(db, client_id)
    if is_public_client(client):
        if not allow_public or client_secret:
            raise AuthError(message)
        return client
    if not client_secret or not await secret_svc.validate_client_secret_with_rotation(
        db, client_id, client_secret
    ):
        raise AuthError(message)
    return client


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
        raise ValidationError("redirect_uri not registered for client")


# A client's custom claims may add to a token but never replace these.
_RESERVED_CLAIMS = frozenset({
    "iss", "sub", "aud", "exp", "iat", "nbf", "jti", "type", "nonce", "auth_time",
    "azp", "scope", "at_hash", "c_hash", "sid", "acr", "amr",
})


def _validate_scopes(requested: str, allowed: str) -> str:
    """Return the intersection of requested and allowed scopes."""
    req = set(requested.split()) if requested else {"openid"}
    ok = set(allowed.split())
    granted = req & ok
    if "openid" not in granted:
        granted.add("openid")
    return " ".join(sorted(granted))


# ── Client Credentials Grant (RFC 6749 §4.4) ──────────────────────────────────


async def client_credentials_grant(
    db: AsyncSession,
    client_id: str,
    client_secret: str,
    scope: str = "openid",
) -> dict:
    """OAuth2 Client Credentials Grant — issues a short-lived M2M access token.

    No user context; sub = client_id. No refresh token issued.
    """
    client = await authenticate_client(db, client_id, client_secret, allow_public=False)

    granted_scope = _validate_scopes(scope or "openid", client.scopes)
    token = create_access_token(
        user_id=client_id,
        extra={"client_id": client_id, "scope": granted_scope},
        token_type="m2m",
        expires_minutes=60,
    )
    return {
        "access_token": token,
        "token_type": "bearer",
        "expires_in": 3600,
        "scope": granted_scope,
    }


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
    if is_public_client(client) and not code_challenge:
        raise ValidationError("code_challenge is required for public clients (PKCE)")

    # Consent gate — check if user has previously approved this client+scope
    if client.require_consent:
        requested_scopes = set(granted_scope.split())
        consent_result = await db.execute(
            select(OidcConsentGrant).where(
                OidcConsentGrant.user_id == user.id,
                OidcConsentGrant.client_id == client_id,
            )
        )
        grant = consent_result.scalar_one_or_none()
        consented_scopes = set(grant.scopes.split()) if grant else set()
        if not requested_scopes.issubset(consented_scopes):
            # The router sends the browser to the consent page on this code.
            raise BastionError("CONSENT_REQUIRED",
                               "Approve this application to continue", 403)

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
        expires_at=(datetime.now(UTC) + timedelta(minutes=5)).replace(tzinfo=None),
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
    client = await authenticate_client(db, client_id, client_secret, allow_public=True)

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

    if datetime.now(UTC) > auth_code.expires_at.replace(tzinfo=UTC):
        auth_code.used = True
        await db.flush()
        raise AuthError("Authorization code expired")

    if auth_code.redirect_uri != redirect_uri:
        raise AuthError("redirect_uri mismatch")

    # PKCE verification. A public client has no secret, so PKCE is its only
    # proof that it started this flow.
    if is_public_client(client) and not auth_code.code_challenge:
        raise AuthError("PKCE is required for public clients")
    if auth_code.code_challenge:
        if not code_verifier:
            raise AuthError("code_verifier required (PKCE)")
        challenge = base64.urlsafe_b64encode(
            hashlib.sha256(code_verifier.encode()).digest()
        ).rstrip(b"=").decode()
        if challenge != auth_code.code_challenge:
            raise AuthError("PKCE verification failed")

    # Mark code as used. The conditional UPDATE is the atomic claim: two
    # concurrent redemptions of one code cannot both pass it.
    claim = await db.execute(
        update(OIDCAuthorizationCode)
        .where(
            OIDCAuthorizationCode.code == code,
            OIDCAuthorizationCode.client_id == client_id,
            OIDCAuthorizationCode.used == False,
        )
        .values(used=True)
    )
    await db.flush()
    if claim.rowcount != 1:
        raise AuthError("Invalid or expired authorization code")

    # Fetch user
    user_result = await db.execute(select(User).where(User.id == auth_code.user_id))
    user = user_result.scalar_one_or_none()
    if not user or not user.is_active:
        raise AuthError("User account inactive")

    s = get_settings()

    # Build ID token claims (registered claims iss/iat/exp/auth_time are set by
    # _issue_id_token; here we add aud + scope-gated profile claims).
    id_token_claims: dict = {"aud": client_id}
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
            if val is not None and claim_name not in _RESERVED_CLAIMS:
                id_token_claims[claim_name] = val

    # Both tokens are RS256-signed with the JWKS key and carry iss, so the
    # client can verify either one.
    id_token = _issue_id_token(user.id, id_token_claims, s.access_token_expire_minutes)
    access_token = _issue_oidc_access_token(
        user.id,
        {"aud": client_id, "scope": auth_code.scope},
        s.access_token_expire_minutes,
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
            expires_at=(datetime.now(UTC) + timedelta(days=s.refresh_token_expire_days)).replace(tzinfo=None),
        )
        db.add(refresh_obj)
        await db.flush()
        response["refresh_token"] = raw_refresh

    # covers: BAS-037
    from services.security_alerts import enqueue_privileged_stateless_signin
    await enqueue_privileged_stateless_signin(db, str(user.id), str(auth_code.id), "oidc_code")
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
    client = await authenticate_client(db, client_id, client_secret, allow_public=True)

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

    if datetime.now(UTC) > stored.expires_at.replace(tzinfo=UTC):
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

    id_token_claims: dict = {"aud": client_id}
    scopes = set(stored.scope.split())
    if "email" in scopes:
        id_token_claims["email"] = user.email
        id_token_claims["email_verified"] = user.email_verified
    if "profile" in scopes:
        id_token_claims["name"] = user.display_name or user.username

    if client.custom_claims:
        for claim_name, user_field in client.custom_claims.items():
            val = getattr(user, user_field, None)
            if val is not None and claim_name not in _RESERVED_CLAIMS:
                id_token_claims[claim_name] = val

    id_token = _issue_id_token(user.id, id_token_claims, s.access_token_expire_minutes)
    access_token = _issue_oidc_access_token(user.id,
                                            {"aud": client_id, "scope": stored.scope},
                                            s.access_token_expire_minutes)

    # Issue new refresh token in same family
    raw_new = secrets.token_urlsafe(48)
    new_rt = OIDCRefreshToken(
        token_hash=hash_token(raw_new),
        client_id=client_id,
        user_id=user.id,
        scope=stored.scope,
        family_id=stored.family_id,
        expires_at=(datetime.now(UTC) + timedelta(days=s.refresh_token_expire_days)).replace(tzinfo=None),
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
    client = await get_client(db, client_id)
    scopes = _validate_scopes(scopes, client.scopes)
    result = await db.execute(
        select(OidcConsentGrant).where(
            OidcConsentGrant.user_id == user_id,
            OidcConsentGrant.client_id == client_id,
        )
    )
    existing = result.scalar_one_or_none()
    if existing:
        # Merge new scopes with existing
        merged = set(existing.scopes.split()) | set(scopes.split())
        existing.scopes = " ".join(sorted(merged))
    else:
        db.add(OidcConsentGrant(user_id=user_id, client_id=client_id, scopes=scopes))
    await db.flush()
    return {"ok": True, "client_id": client_id, "scopes": scopes}


async def revoke_consent(db: AsyncSession, user_id: str, client_id: str) -> bool:
    """Remove a user's consent grant for a client."""
    result = await db.execute(
        select(OidcConsentGrant).where(
            OidcConsentGrant.user_id == user_id,
            OidcConsentGrant.client_id == client_id,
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
        select(OidcConsentGrant).where(OidcConsentGrant.user_id == user_id)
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


# ── RFC 8693 Token Exchange ─────────────────────────────────────────────────

_TOKEN_TYPE_ACCESS = "urn:ietf:params:oauth:token-type:access_token"
_TOKEN_TYPE_JWT = "urn:ietf:params:oauth:token-type:jwt"
_SUPPORTED_SUBJECT_TYPES = {_TOKEN_TYPE_ACCESS, _TOKEN_TYPE_JWT}


async def rfc8693_token_exchange(
    db: AsyncSession,
    client_id: str,
    client_secret: str,
    subject_token: str,
    subject_token_type: str,
    requested_token_type: str | None = None,
    audience: str | None = None,
    scope: str | None = None,
    actor_token: str | None = None,
) -> dict:
    """RFC 8693 OAuth 2.0 Token Exchange — delegation and impersonation.

    Validates the subject_token, then issues a new access token scoped to
    the requested audience. The issued token carries an `act` (actor) claim
    if actor_token is provided, enabling delegation chains.

    Returns the standard token exchange response per §2.2.1.
    """
    if subject_token_type not in _SUPPORTED_SUBJECT_TYPES:
        raise ValidationError(
            f"unsupported_subject_token_type: {subject_token_type}. "
            f"Supported: {', '.join(_SUPPORTED_SUBJECT_TYPES)}"
        )

    # Validate OIDC client
    client = await authenticate_client(
        db, client_id, client_secret, allow_public=False,
        message="invalid_client: client authentication failed",
    )

    # Decode and validate the subject token
    payload = decode_token(subject_token)
    if payload is None:
        raise AuthError("invalid_grant: subject_token is invalid or expired")

    user_id = payload.get("sub")
    if not user_id:
        raise AuthError("invalid_grant: subject_token missing sub claim")

    # Only a bearer access token can be exchanged. Refresh, password-reset,
    # step-up, MFA-challenge, impersonation and machine tokens are refused, so
    # none of them can be laundered into an access token here.
    from middleware.auth import _is_impersonation_payload
    if payload.get("type") != "access" or _is_impersonation_payload(payload):
        raise AuthError("invalid_grant: subject_token is not an exchangeable access token")

    subject_aud = payload.get("aud")
    subject_sid = payload.get("sid")
    if subject_aud:
        # A token issued to an OIDC client: only that same client may exchange it.
        audiences = subject_aud if isinstance(subject_aud, list) else [subject_aud]
        if client.client_id not in audiences:
            raise AuthError("invalid_grant: subject_token was not issued to this client")
    else:
        # A first-party token: it must belong to a live, unrevoked session.
        if not subject_sid:
            raise AuthError("invalid_grant: subject_token is not session-bound")
        sess_result = await db.execute(
            select(Session).where(Session.id == subject_sid, Session.user_id == str(user_id))
        )
        sess = sess_result.scalar_one_or_none()
        if (
            sess is None
            or sess.revoked
            or sess.expires_at.replace(tzinfo=UTC) < datetime.now(UTC)
        ):
            raise AuthError("invalid_grant: subject_token session is not active")

    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()
    if not user or not user.is_active:
        raise AuthError("invalid_grant: subject user not found or inactive")

    # Resolve actor claims for delegation chain. A supplied actor token that does
    # not verify is an error, never silently dropped.
    act_claim: dict | None = None
    if actor_token:
        actor_payload = decode_token(actor_token)
        if not actor_payload or actor_payload.get("type") not in ("access", "m2m"):
            raise AuthError("invalid_grant: actor_token is invalid or expired")
        act_claim = {"sub": actor_payload.get("sub", "")}

    # Determine issued token type
    issued_type = requested_token_type or _TOKEN_TYPE_ACCESS

    settings = get_settings()
    expires_in = settings.access_token_expire_minutes * 60

    # The issued token is always audience-bound to the requesting client, so it
    # is never a first-party API token (those carry no aud). A different
    # audience cannot be requested.
    if audience and audience != client.client_id:
        raise ValidationError("invalid_target: audience must be the requesting client")
    extra_claims: dict = {"aud": client.client_id, "scope": scope or "openid"}
    if act_claim:
        extra_claims["act"] = act_claim

    access_token = _issue_oidc_access_token(str(user.id), extra_claims)

    return {
        "access_token": access_token,
        "issued_token_type": issued_type,
        "token_type": "Bearer",
        "expires_in": expires_in,
        "scope": scope or "openid",
    }
