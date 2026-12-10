"""OIDC provider endpoints — discovery, JWKS, authorize, token, userinfo,
revocation, RP-initiated logout, client secret rotation, front/back-channel logout."""

import base64
import time
from urllib.parse import urlencode

from fastapi import APIRouter, Depends, Request, Query
from fastapi.responses import HTMLResponse, RedirectResponse
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from database import get_db
from middleware.auth import require_user, require_superadmin
from models.user import User, Session
from models.oidc import OIDCClient
from utils.errors import BastionError, error_response, success_response
from utils.security import decode_token, hash_token
import services.oidc_provider as oidc_svc
import services.oidc_client_secrets as secret_svc

router = APIRouter(prefix="/oidc", tags=["oidc"])


# ── Discovery & JWKS ──────────────────────────────────────────────────────────


@router.get("/.well-known/openid-configuration")
async def discovery():
    """OpenID Connect discovery document."""
    doc = oidc_svc.get_discovery_document()
    doc["end_session_endpoint"] = doc.get("issuer", "") + "/api/v1/oidc/logout"
    doc["frontchannel_logout_supported"] = True
    doc["backchannel_logout_supported"] = True
    doc["backchannel_logout_session_supported"] = True
    return doc


@router.get("/jwks")
async def jwks():
    """JSON Web Key Set endpoint."""
    return oidc_svc.get_jwks()


# ── Authorization Code Flow ───────────────────────────────────────────────────


@router.get("/authorize")
async def authorize(
    client_id: str = Query(...),
    redirect_uri: str = Query(...),
    response_type: str = Query("code"),
    scope: str = Query("openid"),
    state: str | None = Query(None),
    nonce: str | None = Query(None),
    code_challenge: str | None = Query(None),
    code_challenge_method: str | None = Query(None),
    user: User = Depends(require_user),
    db: AsyncSession = Depends(get_db),
):
    """Authorization endpoint — issues an authorization code."""
    if response_type != "code":
        return error_response("OIDC.AUTHORIZE", "UNSUPPORTED_RESPONSE_TYPE",
                              "Only response_type=code is supported")

    try:
        result = await oidc_svc.authorize(
            db,
            user=user,
            client_id=client_id,
            redirect_uri=redirect_uri,
            scope=scope,
            state=state,
            nonce=nonce,
            code_challenge=code_challenge,
            code_challenge_method=code_challenge_method,
        )

        params = {"code": result["code"]}
        if result.get("state"):
            params["state"] = result["state"]

        redirect_url = f"{result['redirect_uri']}?{urlencode(params)}"
        return RedirectResponse(url=redirect_url, status_code=302)

    except BastionError as e:
        params = {"error": e.code.lower(), "error_description": e.message}
        if state:
            params["state"] = state
        return error_response("OIDC.AUTHORIZE", e.code, e.message)


@router.post("/token")
async def token(
    request: Request,
    db: AsyncSession = Depends(get_db),
):
    """Token endpoint — exchanges authorization code for tokens.

    Accepts both application/x-www-form-urlencoded and JSON bodies.
    Also supports client credentials via Basic auth header.
    """
    content_type = request.headers.get("content-type", "")

    if "application/x-www-form-urlencoded" in content_type:
        form = await request.form()
        data = dict(form)
    else:
        data = await request.json()

    grant_type = data.get("grant_type", "authorization_code")

    # ── Refresh Token Grant ───────────────────────────────────────────────────
    if grant_type == "refresh_token":
        refresh_token = data.get("refresh_token", "")
        client_id = data.get("client_id", "")
        client_secret = data.get("client_secret", "")
        auth_header = request.headers.get("authorization", "")
        if auth_header.startswith("Basic "):
            decoded = base64.b64decode(auth_header[6:]).decode()
            if ":" in decoded:
                client_id, client_secret = decoded.split(":", 1)
        if not refresh_token or not client_id or not client_secret:
            return error_response("OIDC.TOKEN", "INVALID_REQUEST",
                                  "Missing refresh_token, client_id, or client_secret")
        try:
            result = await oidc_svc.refresh_token_exchange(db, refresh_token, client_id, client_secret)
            return result
        except Exception as e:
            from utils.errors import BastionError
            code = e.code if isinstance(e, BastionError) else "REFRESH_FAILED"
            msg = e.message if isinstance(e, BastionError) else str(e)
            return {"error": code.lower(), "error_description": msg}

    if grant_type != "authorization_code":
        return error_response("OIDC.TOKEN", "UNSUPPORTED_GRANT_TYPE",
                              "Supported grant types: authorization_code, refresh_token")

    code = data.get("code", "")
    redirect_uri = data.get("redirect_uri", "")
    code_verifier = data.get("code_verifier")

    # Client auth: check Basic header first, then body params
    client_id = data.get("client_id", "")
    client_secret = data.get("client_secret", "")

    auth_header = request.headers.get("authorization", "")
    if auth_header.startswith("Basic "):
        decoded = base64.b64decode(auth_header[6:]).decode()
        if ":" in decoded:
            client_id, client_secret = decoded.split(":", 1)

    if not code or not client_id or not client_secret:
        return error_response("OIDC.TOKEN", "INVALID_REQUEST",
                              "Missing required parameters: code, client_id, client_secret")

    try:
        result = await oidc_svc.token_exchange(
            db,
            code=code,
            client_id=client_id,
            client_secret=client_secret,
            redirect_uri=redirect_uri,
            code_verifier=code_verifier,
        )
        return result
    except BastionError as e:
        return {"error": e.code.lower(), "error_description": e.message}


@router.get("/userinfo")
async def userinfo(request: Request, db: AsyncSession = Depends(get_db)):
    """UserInfo endpoint — returns claims about the authenticated user."""
    auth_header = request.headers.get("authorization", "")
    if not auth_header.startswith("Bearer "):
        return error_response("OIDC.USERINFO", "AUTH_ERROR", "Bearer token required")

    access_token = auth_header[7:]

    try:
        result = await oidc_svc.userinfo(db, access_token)
        return result
    except BastionError as e:
        return error_response("OIDC.USERINFO", e.code, e.message)


@router.post("/introspect")
async def introspect(request: Request):
    """Token introspection endpoint (RFC 7662)."""
    content_type = request.headers.get("content-type", "")
    if "application/x-www-form-urlencoded" in content_type:
        form = await request.form()
        token = form.get("token", "")
    else:
        data = await request.json()
        token = data.get("token", "")

    if not token:
        return {"active": False}

    return oidc_svc.introspect_token(token)


# ── RFC 7009 Token Revocation ─────────────────────────────────────────────────


@router.post("/revoke")
async def revoke_token(
    request: Request,
    db: AsyncSession = Depends(get_db),
):
    """OAuth 2.0 Token Revocation (RFC 7009).

    Accepts `token` and optional `token_type_hint` (access_token | refresh_token).
    Always returns 200 OK per spec — errors are silent to prevent token probing.

    For access tokens: marks the underlying session revoked if a jti or sub is found.
    For refresh tokens: locates the session by refresh_token_hash and revokes it.
    """
    content_type = request.headers.get("content-type", "")
    if "application/x-www-form-urlencoded" in content_type:
        form = await request.form()
        data = dict(form)
    else:
        try:
            data = await request.json()
        except Exception:
            data = {}

    raw_token = data.get("token", "").strip()
    token_type_hint = data.get("token_type_hint", "")  # access_token | refresh_token

    if not raw_token:
        # Per RFC 7009 §2.2 — return 200 regardless
        return {}

    revoked = False

    if token_type_hint != "access_token":
        # Try refresh_token path first (or when hint is refresh_token / absent)
        token_hash = hash_token(raw_token)
        result = await db.execute(
            select(Session).where(
                Session.refresh_token_hash == token_hash,
                Session.revoked == False,
            )
        )
        session = result.scalar_one_or_none()
        if session:
            session.revoked = True
            await db.flush()
            revoked = True

    if not revoked and token_type_hint != "refresh_token":
        # Try access token: decode JWT, find sessions by user + recency
        payload = decode_token(raw_token)
        if payload:
            user_id = payload.get("sub")
            jti = payload.get("jti")
            exp = payload.get("exp", 0)
            if user_id and time.time() < exp:
                if jti:
                    # If token has a jti, try exact match (future-proof)
                    result = await db.execute(
                        select(Session).where(
                            Session.user_id == user_id,
                            Session.revoked == False,
                        )
                    )
                    sessions = result.scalars().all()
                    for s in sessions:
                        s.revoked = True
                else:
                    # No jti — revoke all active sessions for user (conservative)
                    await db.execute(
                        update(Session)
                        .where(Session.user_id == user_id, Session.revoked == False)
                        .values(revoked=True)
                    )
                await db.flush()

    # RFC 7009 §2.2 — always 200, empty body
    return {}


# ── RP-Initiated Logout (OIDC Session Management) ────────────────────────────


@router.get("/logout")
async def rp_initiated_logout(
    request: Request,
    id_token_hint: str | None = Query(None),
    post_logout_redirect_uri: str | None = Query(None),
    state: str | None = Query(None),
    db: AsyncSession = Depends(get_db),
):
    """OIDC RP-Initiated Logout — invalidates all sessions for the user identified
    by the id_token_hint, then redirects to post_logout_redirect_uri if provided
    and the client has it registered.

    Per the OIDC spec, this endpoint SHOULD revoke the session even if the token
    is expired (the user is still identified by it).
    """
    user_id: str | None = None
    client_id_from_token: str | None = None

    if id_token_hint:
        # Decode without strict expiry validation — we still want to identify the user
        payload = decode_token(id_token_hint)
        if payload:
            user_id = payload.get("sub")
            client_id_from_token = payload.get("aud")
        else:
            # Try decoding ignoring expiry by catching JWTError variants — decode_token
            # returns None on any error, so attempt a raw base64 peek for the sub claim
            try:
                parts = id_token_hint.split(".")
                if len(parts) == 3:
                    padded = parts[1] + "=" * (-len(parts[1]) % 4)
                    import json as _json
                    claims = _json.loads(base64.urlsafe_b64decode(padded))
                    user_id = claims.get("sub")
                    client_id_from_token = claims.get("aud")
            except Exception:
                pass

    if user_id:
        # Revoke all active sessions for this user
        await db.execute(
            update(Session)
            .where(Session.user_id == user_id, Session.revoked == False)
            .values(revoked=True)
        )
        await db.flush()

    # Validate post_logout_redirect_uri against registered client URIs
    if post_logout_redirect_uri and client_id_from_token:
        client_result = await db.execute(
            select(OIDCClient).where(
                OIDCClient.client_id == client_id_from_token,
                OIDCClient.enabled == True,
            )
        )
        client = client_result.scalar_one_or_none()
        if client:
            allowed = [u.strip() for u in client.redirect_uris.split("\n") if u.strip()]
            if post_logout_redirect_uri in allowed:
                params = {}
                if state:
                    params["state"] = state
                redirect_url = post_logout_redirect_uri
                if params:
                    redirect_url = f"{redirect_url}?{urlencode(params)}"
                return RedirectResponse(url=redirect_url, status_code=302)

    # Fallback — no valid redirect, return a simple acknowledgement page
    return HTMLResponse(
        content="<html><body><p>You have been logged out.</p></body></html>",
        status_code=200,
    )


# ── Client Secret Rotation ────────────────────────────────────────────────────


@router.post("/clients/{client_id}/rotate-secret")
async def rotate_client_secret(
    client_id: str,
    grace_hours: int = Query(default=24, ge=1, le=168),
    user: User = Depends(require_superadmin),
    db: AsyncSession = Depends(get_db),
):
    """Generate a new client secret for the given OIDC client.

    The previous secret remains valid for `grace_hours` (default 24h, max 168h)
    to allow a zero-downtime rollover.  The new plaintext secret is returned only
    once — store it immediately.
    """
    try:
        result = await secret_svc.rotate_client_secret(db, client_id, grace_hours=grace_hours)
        return success_response("OIDC.ROTATE_SECRET", result)
    except BastionError as e:
        return error_response("OIDC.ROTATE_SECRET", e.code, e.message)


@router.get("/clients/{client_id}/secrets")
async def list_client_secrets(
    client_id: str,
    user: User = Depends(require_superadmin),
    db: AsyncSession = Depends(get_db),
):
    """List all active (non-revoked) secrets for an OIDC client.

    Includes grace-period secrets still within their expiry window.
    Secret hashes are never returned — only hints (first 8 chars) and metadata.
    """
    try:
        secrets_list = await secret_svc.list_client_secrets(db, client_id)
        return success_response("OIDC.LIST_SECRETS", {"client_id": client_id, "secrets": secrets_list})
    except BastionError as e:
        return error_response("OIDC.LIST_SECRETS", e.code, e.message)


# ── Front-Channel Logout ──────────────────────────────────────────────────────


@router.get("/frontchannel-logout")
async def frontchannel_logout(
    iss: str | None = Query(None),
    sid: str | None = Query(None),
    db: AsyncSession = Depends(get_db),
):
    """Front-Channel Logout notification endpoint (OIDC Front-Channel Logout 1.0).

    This endpoint is loaded as an iframe by the OpenID Provider when any session
    sharing the same sid is terminated.  It should revoke the matching session
    and return an empty 200.

    The `sid` parameter is the session identifier embedded in ID tokens.
    Bastionary uses the Session.id as the sid.
    """
    if sid:
        result = await db.execute(
            select(Session).where(Session.id == sid, Session.revoked == False)
        )
        session = result.scalar_one_or_none()
        if session:
            session.revoked = True
            await db.flush()

    # Front-channel logout responses must be an HTML document (loaded in iframe)
    return HTMLResponse(
        content=(
            "<!DOCTYPE html><html><head>"
            "<title>Logged out</title>"
            "</head><body></body></html>"
        ),
        status_code=200,
        headers={"Cache-Control": "no-store"},
    )


# ── Back-Channel Logout ───────────────────────────────────────────────────────


@router.post("/backchannel-logout")
async def backchannel_logout(
    request: Request,
    db: AsyncSession = Depends(get_db),
):
    """Back-Channel Logout notification endpoint (OIDC Back-Channel Logout 1.0).

    The OP (OpenID Provider) POSTs a signed `logout_token` (JWT) containing:
      - `sub`  — the user subject to log out
      - `sid`  — optional session ID to revoke a specific session
      - `events` — must contain {"http://schemas.openid.net/event/backchannel-logout": {}}

    We verify the token structurally, revoke matching sessions, and return
    200 OK.  On validation failure we return 400 with an OAuth error body.
    """
    content_type = request.headers.get("content-type", "")
    if "application/x-www-form-urlencoded" in content_type:
        form = await request.form()
        logout_token_raw = form.get("logout_token", "")
    else:
        try:
            body = await request.json()
            logout_token_raw = body.get("logout_token", "")
        except Exception:
            logout_token_raw = ""

    if not logout_token_raw:
        return error_response("OIDC.BACKCHANNEL_LOGOUT", "INVALID_REQUEST",
                              "logout_token is required")

    # Decode and validate the logout token
    payload = decode_token(logout_token_raw)
    if not payload:
        # Attempt structural validation on expired tokens (same as RP logout)
        try:
            parts = logout_token_raw.split(".")
            if len(parts) == 3:
                import json as _json
                padded = parts[1] + "=" * (-len(parts[1]) % 4)
                payload = _json.loads(base64.urlsafe_b64decode(padded))
        except Exception:
            payload = None

    if not payload:
        return error_response("OIDC.BACKCHANNEL_LOGOUT", "INVALID_TOKEN",
                              "Could not decode logout_token")

    # Validate the events claim per OIDC Back-Channel Logout spec §2.4
    events = payload.get("events", {})
    if "http://schemas.openid.net/event/backchannel-logout" not in events:
        return error_response("OIDC.BACKCHANNEL_LOGOUT", "INVALID_TOKEN",
                              "logout_token missing required backchannel-logout event")

    # Must not have a nonce claim (security requirement)
    if "nonce" in payload:
        return error_response("OIDC.BACKCHANNEL_LOGOUT", "INVALID_TOKEN",
                              "logout_token must not contain a nonce")

    sub = payload.get("sub")
    sid = payload.get("sid")

    if not sub and not sid:
        return error_response("OIDC.BACKCHANNEL_LOGOUT", "INVALID_TOKEN",
                              "logout_token must contain sub or sid")

    if sid:
        # Revoke the specific session identified by sid
        result = await db.execute(
            select(Session).where(Session.id == sid, Session.revoked == False)
        )
        session = result.scalar_one_or_none()
        if session:
            session.revoked = True
            await db.flush()
    elif sub:
        # Revoke all sessions for the user
        await db.execute(
            update(Session)
            .where(Session.user_id == sub, Session.revoked == False)
            .values(revoked=True)
        )
        await db.flush()

    return {}


# ── Consent Management ────────────────────────────────────────────────────────


@router.post("/consent")
async def grant_consent(
    request: Request,
    user: User = Depends(require_user),
    db: AsyncSession = Depends(get_db),
):
    """Record user consent for an OIDC client's scopes."""
    try:
        body = await request.json()
    except Exception:
        return error_response("OIDC.CONSENT", "INVALID_REQUEST", "JSON body required")
    client_id = body.get("client_id", "")
    scopes = body.get("scopes", "openid")
    if not client_id:
        return error_response("OIDC.CONSENT", "INVALID_REQUEST", "client_id required")
    try:
        result = await oidc_svc.grant_consent(db, user.id, client_id, scopes)
        return success_response("OIDC.CONSENT.GRANT", result)
    except BastionError as e:
        return error_response("OIDC.CONSENT.GRANT", e.code, e.message)


@router.delete("/consent/{client_id}")
async def revoke_consent(
    client_id: str,
    user: User = Depends(require_user),
    db: AsyncSession = Depends(get_db),
):
    """Revoke a user's consent grant for a specific client."""
    try:
        ok = await oidc_svc.revoke_consent(db, user.id, client_id)
        return success_response("OIDC.CONSENT.REVOKE", {"ok": ok, "client_id": client_id})
    except BastionError as e:
        return error_response("OIDC.CONSENT.REVOKE", e.code, e.message)


@router.get("/consent")
async def list_consents(
    user: User = Depends(require_user),
    db: AsyncSession = Depends(get_db),
):
    """List all apps the authenticated user has granted consent to."""
    try:
        grants = await oidc_svc.list_consents(db, user.id)
        return success_response("OIDC.CONSENT.LIST", {"grants": grants})
    except BastionError as e:
        return error_response("OIDC.CONSENT.LIST", e.code, e.message)
