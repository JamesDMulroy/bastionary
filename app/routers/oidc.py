"""OIDC provider endpoints — discovery, JWKS, authorize, token, userinfo,
revocation, RP-initiated logout, client secret rotation, front/back-channel logout."""

import base64
import logging
import time
from urllib.parse import quote, urlencode

import services.oidc_client_secrets as secret_svc
import services.oidc_provider as oidc_svc
from database import get_db
from fastapi import APIRouter, Depends, Query, Request
from fastapi.responses import HTMLResponse, JSONResponse, RedirectResponse
from middleware.auth import get_current_user, require_superadmin, require_user
from models.oidc import OIDCClient, OIDCRefreshToken
from models.user import Session, User
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession
from utils.errors import BastionError, error_response, success_response
from utils.security import decode_token, hash_token

_log = logging.getLogger(__name__)

router = APIRouter(prefix="/oidc", tags=["oidc"])


# ── Discovery & JWKS ──────────────────────────────────────────────────────────


@router.get("/.well-known/openid-configuration")
async def discovery():
    """OpenID Connect discovery document."""
    doc = oidc_svc.get_discovery_document()
    doc["frontchannel_logout_supported"] = True
    doc["backchannel_logout_supported"] = True
    doc["backchannel_logout_session_supported"] = True
    return doc


@router.get("/jwks")
async def jwks():
    """JSON Web Key Set endpoint."""
    return oidc_svc.get_jwks()


# ── Client Registration ───────────────────────────────────────────────────────


@router.post("/register")
async def register_client(
    request: Request,
    user: User = Depends(require_superadmin),
    db: AsyncSession = Depends(get_db),
):
    """Register a new OIDC client (NXT-36 F5; superadmin-only, so not advertised in discovery).

    Superadmin-gated (controlled IdP, not open RFC 7591 dynamic registration).
    Body: {client_name, redirect_uris: [..]|str, scopes?, require_consent?,
    token_endpoint_auth_method?}. "none" registers a public client (no
    secret, S256 PKCE required). Otherwise returns client_id + client_secret
    (the secret is shown only once).
    """
    try:
        body = await request.json()
    except Exception:
        body = {}
    try:
        result = await oidc_svc.create_client(
            db,
            client_name=body.get("client_name", ""),
            redirect_uris=body.get("redirect_uris", []),
            scopes=body.get("scopes", "openid email profile"),
            require_consent=bool(body.get("require_consent", True)),
            public=body.get("token_endpoint_auth_method") == "none",
        )
        return JSONResponse(status_code=201, content=success_response("OIDC.REGISTER", result))
    except BastionError as e:
        return JSONResponse(status_code=e.status, content=error_response("OIDC.REGISTER", e.code, e.message))


# ── Authorization Code Flow ───────────────────────────────────────────────────


def _consent_query(params: dict) -> str:
    return urlencode({k: v for k, v in {"prompt": "oidc", **params}.items() if v})


async def _authorize_target(db: AsyncSession, user: User, params: dict) -> str:
    """Run the authorization request for a signed-in user.

    Returns the client's redirect URL with the code, or the consent page when
    the user has not yet approved this client. Raises BastionError otherwise.
    """
    try:
        result = await oidc_svc.authorize(
            db,
            user=user,
            client_id=params["client_id"],
            redirect_uri=params["redirect_uri"],
            scope=params["scope"],
            state=params.get("state"),
            nonce=params.get("nonce"),
            code_challenge=params.get("code_challenge"),
            code_challenge_method=params.get("code_challenge_method"),
        )
    except BastionError as e:
        if e.code == "CONSENT_REQUIRED":
            return f"/consent?{_consent_query(params)}"
        raise
    out = {"code": result["code"]}
    if result.get("state"):
        out["state"] = result["state"]
    sep = "&" if "?" in result["redirect_uri"] else "?"
    return f"{result['redirect_uri']}{sep}{urlencode(out)}"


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
    user: User | None = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Authorization endpoint — issues an authorization code.

    A browser arriving from another app carries no Bastionary token (sign-in
    lives in the tab, not in cookies), so it is sent to the login page; the
    consent page then finishes the request with POST /authorize.
    """
    if response_type != "code":
        return error_response("OIDC.AUTHORIZE", "UNSUPPORTED_RESPONSE_TYPE",
                              "Only response_type=code is supported")
    params = {
        "client_id": client_id, "redirect_uri": redirect_uri, "scope": scope,
        "state": state, "nonce": nonce, "code_challenge": code_challenge,
        "code_challenge_method": code_challenge_method, "response_type": response_type,
    }
    if user is not None and not user.is_active:
        return error_response("OIDC.AUTHORIZE", "ACCOUNT_DISABLED", "Account disabled")
    if user is None:
        nxt = quote(f"/consent?{_consent_query(params)}", safe="")
        return RedirectResponse(url=f"/login?next={nxt}", status_code=302)
    try:
        return RedirectResponse(url=await _authorize_target(db, user, params), status_code=302)
    except BastionError as e:
        return error_response("OIDC.AUTHORIZE", e.code, e.message)


@router.post("/authorize")
async def authorize_continue(
    request: Request,
    user: User = Depends(require_user),
    db: AsyncSession = Depends(get_db),
):
    """Finish an authorization request from the signed-in browser.

    Same parameters as GET /authorize, as JSON. Returns {"redirect_to": url,
    "consent_required": bool}: the client's redirect with the code, or the
    consent page when this client still needs the user's approval.
    """
    body = await request.json()
    params = {k: (str(body[k]) if body.get(k) is not None else None) for k in (
        "client_id", "redirect_uri", "scope", "state", "nonce",
        "code_challenge", "code_challenge_method", "response_type")}
    params["scope"] = params["scope"] or "openid"
    if (params["response_type"] or "code") != "code":
        return error_response("OIDC.AUTHORIZE", "UNSUPPORTED_RESPONSE_TYPE",
                              "Only response_type=code is supported")
    if not params["client_id"] or not params["redirect_uri"]:
        return error_response("OIDC.AUTHORIZE", "INVALID_REQUEST",
                              "client_id and redirect_uri are required")
    try:
        target = await _authorize_target(db, user, params)
        data = {"redirect_to": target, "consent_required": target.startswith("/consent?")}
        if data["consent_required"]:
            # Name the app on the consent screen; the request is already known valid.
            client = (await db.execute(select(OIDCClient).where(
                OIDCClient.client_id == params["client_id"]))).scalar_one_or_none()
            data["client_name"] = client.client_name if client else None
        return success_response("OIDC.AUTHORIZE", data)
    except BastionError as e:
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
        # client_secret may be absent: public clients have none, and the
        # service refuses a confidential client that leaves it out.
        if not refresh_token or not client_id:
            return error_response("OIDC.TOKEN", "INVALID_REQUEST",
                                  "Missing refresh_token or client_id")
        try:
            result = await oidc_svc.refresh_token_exchange(db, refresh_token, client_id, client_secret)
            return result
        except Exception as e:
            # BastionError is imported at module level (line 17); a function-local
            # re-import here made it local to the WHOLE function, so the other
            # grants' `except BastionError` raised UnboundLocalError → 500.
            code = e.code if isinstance(e, BastionError) else "REFRESH_FAILED"
            if not isinstance(e, BastionError):
                _log.exception("oidc_refresh_grant_failed")
            msg = e.message if isinstance(e, BastionError) else "The refresh token could not be used"
            return {"error": code.lower(), "error_description": msg}

    # ── Client Credentials Grant ──────────────────────────────────────────────
    if grant_type == "client_credentials":
        client_id = data.get("client_id", "")
        client_secret = data.get("client_secret", "")
        auth_header = request.headers.get("authorization", "")
        if auth_header.startswith("Basic "):
            decoded = base64.b64decode(auth_header[6:]).decode()
            if ":" in decoded:
                client_id, client_secret = decoded.split(":", 1)
        if not client_id or not client_secret:
            return error_response("OIDC.TOKEN", "INVALID_REQUEST",
                                  "Missing client_id or client_secret")
        try:
            result = await oidc_svc.client_credentials_grant(
                db,
                client_id=client_id,
                client_secret=client_secret,
                scope=data.get("scope", "openid"),
            )
            return result
        except BastionError as e:
            return {"error": e.code.lower(), "error_description": e.message}
        except Exception:
            _log.exception("oidc_token_endpoint_failed")
            return {"error": "server_error", "error_description": "The request could not be completed"}

    # ── RFC 8693 Token Exchange ───────────────────────────────────────────────
    if grant_type == "urn:ietf:params:oauth:grant-type:token-exchange":
        client_id = data.get("client_id", "")
        client_secret = data.get("client_secret", "")
        auth_header = request.headers.get("authorization", "")
        if auth_header.startswith("Basic "):
            decoded = base64.b64decode(auth_header[6:]).decode()
            if ":" in decoded:
                client_id, client_secret = decoded.split(":", 1)
        subject_token = data.get("subject_token", "")
        subject_token_type = data.get("subject_token_type", "")
        if not subject_token or not subject_token_type:
            return {"error": "invalid_request", "error_description": "Missing subject_token or subject_token_type"}
        try:
            result = await oidc_svc.rfc8693_token_exchange(
                db,
                client_id=client_id,
                client_secret=client_secret,
                subject_token=subject_token,
                subject_token_type=subject_token_type,
                requested_token_type=data.get("requested_token_type"),
                audience=data.get("audience"),
                scope=data.get("scope"),
                actor_token=data.get("actor_token"),
            )
            return result
        except BastionError as e:
            return {"error": e.code.lower(), "error_description": e.message}
        except Exception:
            _log.exception("oidc_token_endpoint_failed")
            return {"error": "server_error", "error_description": "The request could not be completed"}

    if grant_type != "authorization_code":
        return error_response("OIDC.TOKEN", "UNSUPPORTED_GRANT_TYPE",
                              "Supported grant types: authorization_code, refresh_token, client_credentials, urn:ietf:params:oauth:grant-type:token-exchange")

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

    # client_secret may be absent for a public client; the service decides.
    if not code or not client_id:
        return error_response("OIDC.TOKEN", "INVALID_REQUEST",
                              "Missing required parameters: code, client_id")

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
async def introspect(request: Request, db: AsyncSession = Depends(get_db)):
    content_type = request.headers.get("content-type", "")
    if "application/x-www-form-urlencoded" in content_type:
        form = await request.form()
        token = form.get("token", "")
        client_id = form.get("client_id", "")
        client_secret = form.get("client_secret", "")
    else:
        data = await request.json()
        token = data.get("token", "")
        client_id = data.get("client_id", "")
        client_secret = data.get("client_secret", "")

    auth_header = request.headers.get("authorization", "")
    if auth_header.startswith("Basic "):
        import base64
        decoded = base64.b64decode(auth_header[6:]).decode()
        if ":" in decoded:
            client_id, client_secret = decoded.split(":", 1)

    if not client_id or not client_secret:
        return JSONResponse(
            status_code=401,
            content={"error": "unauthorized_client", "error_description": "Client authentication required"},
        )

    # RFC 7662 §2.1: authenticate the client against the registry before disclosing
    # any token state (previously any non-empty client_id/secret was accepted — an
    # unauthenticated token oracle).
    try:
        client = await oidc_svc.authenticate_client(db, client_id, client_secret, allow_public=False)
    except Exception:
        client = None
    if client is None:
        return JSONResponse(
            status_code=401,
            content={"error": "invalid_client", "error_description": "Client authentication failed"},
        )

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
        else:
            # An OIDC refresh token: revoke its whole rotation family.
            oidc_result = await db.execute(
                select(OIDCRefreshToken).where(OIDCRefreshToken.token_hash == token_hash)
            )
            oidc_rt = oidc_result.scalar_one_or_none()
            if oidc_rt:
                await db.execute(
                    update(OIDCRefreshToken)
                    .where(OIDCRefreshToken.family_id == oidc_rt.family_id)
                    .values(revoked=True)
                )
                await db.flush()
                revoked = True

    if not revoked and token_type_hint != "refresh_token":
        # Access token: revoke only the one session the token itself is bound
        # to. This endpoint has no client authentication, so a presented token
        # must never reach further than its own session; revoking every session
        # of the user let any holder of one token log the user out everywhere.
        payload = decode_token(raw_token)
        if payload:
            user_id = payload.get("sub")
            sid = payload.get("sid")
            if user_id and sid and payload.get("type") == "access":
                await db.execute(
                    update(Session)
                    .where(
                        Session.id == sid,
                        Session.user_id == str(user_id),
                        Session.revoked == False,
                    )
                    .values(revoked=True)
                )
                await db.flush()

    # RFC 7009 §2.2 — always 200, empty body
    return {}


# ── RP-Initiated Logout (OIDC Session Management) ────────────────────────────


_LOGOUT_HINT_MAX_AGE_SECONDS = 7 * 24 * 3600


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
        # The id_token_hint MUST verify against Bastionary's own signing keys —
        # there is no legitimate scenario where a forged/unsigned token should be
        # honored here. Per OIDC Session Management 1.0 we DO accept an otherwise
        # valid hint that has merely expired (the user logs out hours later), so
        # we relax exp but keep full signature/alg verification.
        payload = decode_token(id_token_hint, verify_exp=False)
        if not payload:
            return error_response(
                "OIDC.LOGOUT",
                "INVALID_TOKEN",
                "id_token_hint failed signature verification",
            )
        client_id_from_token = payload.get("aud")
        # An expired hint is accepted (the user logs out hours later), but not
        # an arbitrarily old one: a leaked id_token must not stay a permanent
        # way to sign the user out everywhere.
        issued_at = payload.get("iat") or 0
        try:
            hint_fresh = (time.time() - float(issued_at)) <= _LOGOUT_HINT_MAX_AGE_SECONDS
        except (TypeError, ValueError):
            hint_fresh = False
        if hint_fresh:
            user_id = payload.get("sub")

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

    # Decode and validate the logout token. Per OIDC Back-Channel Logout 1.0 §2.4
    # the logout_token MUST be a signed JWT and MUST have a fresh exp claim — an
    # unsigned or expired token is invalid by definition. Reject on any failure.
    payload = decode_token(logout_token_raw)
    if not payload:
        return error_response("OIDC.BACKCHANNEL_LOGOUT", "INVALID_TOKEN",
                              "logout_token failed signature or expiry verification")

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


@router.get("/consent/deny")
async def deny_consent(
    client_id: str = Query(...),
    redirect_uri: str = Query(...),
    state: str | None = Query(None),
    db: AsyncSession = Depends(get_db),
):
    """Send the user back to the client with error=access_denied.

    The redirect target is used only when it exactly matches a redirect URI
    registered for the client, so this can never be used as an open redirect.
    """
    client_result = await db.execute(
        select(OIDCClient).where(
            OIDCClient.client_id == client_id,
            OIDCClient.enabled == True,
        )
    )
    client = client_result.scalar_one_or_none()
    allowed = []
    if client and client.redirect_uris:
        allowed = [u.strip() for u in client.redirect_uris.split("\n") if u.strip()]
    if redirect_uri not in allowed:
        return JSONResponse(status_code=400, content=error_response(
            "OIDC.CONSENT_DENY", "INVALID_REDIRECT_URI",
            "redirect_uri is not registered for this client"))
    params = {"error": "access_denied", "error_description": "User denied access"}
    if state:
        params["state"] = state
    sep = "&" if "?" in redirect_uri else "?"
    return RedirectResponse(url=f"{redirect_uri}{sep}{urlencode(params)}", status_code=302)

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
    # "scope" is the OAuth spelling the consent page sends; "scopes" is kept for older callers.
    scopes = body.get("scope") or body.get("scopes") or "openid"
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
