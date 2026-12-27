import logging
from datetime import datetime, timezone

from fastapi import Depends, Request, HTTPException
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from database import get_db
from utils.security import decode_token
from services.audit import validate_api_key
from services import api_key_scopes
from models.user import User, Session
from config import get_settings
from utils.client_ip import get_client_ip

logger = logging.getLogger("bastion.auth")
bearer_scheme = HTTPBearer(auto_error=False)


def _is_impersonation_payload(payload: dict) -> bool:
    """Return True if the JWT payload carries any impersonation marker.

    Two markers exist in the codebase:
      - 'impersonating': True   (registry/service path — services.impersonation)
      - 'impersonation': True   (legacy admin route, kept for back-compat decode)
    Either presence of 'impersonation_id' / 'original_user_id' / 'impersonated_by'
    also triggers enforcement.
    """
    if payload.get("impersonating") is True or payload.get("impersonation") is True:
        return True
    if payload.get("impersonation_id"):
        return True
    if payload.get("original_user_id") or payload.get("impersonated_by"):
        return True
    return False


async def _enforce_impersonation_validity(payload: dict, db: AsyncSession, request: Request) -> None:
    """Reject the request if the impersonation session backing this JWT is no
    longer valid (ended_at set, expired, missing row, or jti mismatch).

    Raises HTTPException(401, IMPERSONATION_INVALID) on failure.
    """
    # Local import to avoid an import cycle at module load time.
    from services.impersonation import ImpersonationToken

    impersonation_id = payload.get("impersonation_id")
    if not impersonation_id:
        # Legacy admin route issued tokens with `impersonation: True` but no DB
        # row and no impersonation_id. These tokens cannot be revoked via the
        # registry. Treat them as invalid so we fail closed.
        client = get_client_ip(request)
        logger.warning("impersonation_token_without_id from=%s sub=%s",
                       client, payload.get("sub"))
        raise HTTPException(
            status_code=401,
            detail={"code": "IMPERSONATION_INVALID",
                    "message": "Impersonation token has no session id"},
        )

    result = await db.execute(
        select(ImpersonationToken).where(ImpersonationToken.id == impersonation_id)
    )
    record = result.scalar_one_or_none()
    if not record:
        logger.warning("impersonation_row_missing id=%s", impersonation_id)
        raise HTTPException(
            status_code=401,
            detail={"code": "IMPERSONATION_INVALID",
                    "message": "Impersonation session not found"},
        )

    if record.ended_at is not None:
        logger.info("impersonation_token_rejected_ended id=%s ended_at=%s",
                    impersonation_id, record.ended_at.isoformat())
        raise HTTPException(
            status_code=401,
            detail={"code": "IMPERSONATION_INVALID",
                    "message": "Impersonation session has been ended"},
        )

    now = datetime.now(timezone.utc).replace(tzinfo=None)
    if record.expires_at is not None and record.expires_at < now:
        logger.info("impersonation_token_rejected_expired id=%s expires_at=%s",
                    impersonation_id, record.expires_at.isoformat())
        raise HTTPException(
            status_code=401,
            detail={"code": "IMPERSONATION_INVALID",
                    "message": "Impersonation session has expired"},
        )

    # If both sides carry a jti, they must match. Tokens issued before the jti
    # column existed will have record.jti == None — accept those for back-compat
    # (the ended_at / expires_at checks above still gate them).
    token_jti = payload.get("jti")
    if record.jti and token_jti and record.jti != token_jti:
        logger.warning("impersonation_jti_mismatch id=%s expected=%s got=%s",
                       impersonation_id, record.jti, token_jti)
        raise HTTPException(
            status_code=401,
            detail={"code": "IMPERSONATION_INVALID",
                    "message": "Impersonation token id mismatch"},
        )


async def _enforce_session_binding(payload: dict, db: AsyncSession, request: Request) -> None:
    """Reject access tokens whose backing Session row is missing, revoked,
    expired, or owned by a different user.

    Behaviour around the `sid` claim:
      - Present: full lookup. Mismatch / missing / revoked / expired => 401
        with code SESSION_REVOKED.
      - Absent: rejected with SESSION_REVOKED (the default). Only
        BASTION_REQUIRE_SESSION_BOUND_TOKENS=false lets it through, with a
        warning.

    Impersonation tokens are validated separately by _enforce_impersonation_validity
    and do not currently carry a `sid` claim, so they are skipped here.

    Raises HTTPException(401) on rejection. Returns None on pass.
    """
    if _is_impersonation_payload(payload):
        return  # handled by _enforce_impersonation_validity

    settings = get_settings()
    client_ip = get_client_ip(request)
    sid = payload.get("sid")

    if not sid:
        if settings.require_session_bound_tokens:
            logger.warning(
                "sidless_token_rejected sub=%s ip=%s",
                payload.get("sub"), client_ip,
            )
            raise HTTPException(
                status_code=401,
                detail={"code": "SESSION_REVOKED",
                        "message": "Token is not bound to a session. Re-login required."},
            )
        logger.warning(
            "sidless_token_allowed sub=%s ip=%s (legacy token, pre-session-binding)",
            payload.get("sub"), client_ip,
        )
        return

    result = await db.execute(select(Session).where(Session.id == sid))
    session = result.scalar_one_or_none()
    if session is None:
        logger.warning(
            "session_not_found sid=%s sub=%s ip=%s",
            sid, payload.get("sub"), client_ip,
        )
        raise HTTPException(
            status_code=401,
            detail={"code": "SESSION_REVOKED",
                    "message": "Session no longer exists."},
        )
    if session.revoked:
        logger.warning(
            "session_revoked sid=%s sub=%s ip=%s",
            sid, payload.get("sub"), client_ip,
        )
        raise HTTPException(
            status_code=401,
            detail={"code": "SESSION_REVOKED",
                    "message": "Session has been revoked."},
        )
    # Session.expires_at is a naive UTC datetime (see models/user.py).
    now_naive = datetime.now(timezone.utc).replace(tzinfo=None)
    if session.expires_at and session.expires_at < now_naive:
        logger.warning(
            "session_expired sid=%s sub=%s ip=%s",
            sid, payload.get("sub"), client_ip,
        )
        raise HTTPException(
            status_code=401,
            detail={"code": "SESSION_REVOKED",
                    "message": "Session expired."},
        )
    # Defence-in-depth: token sub must match session.user_id, otherwise an
    # attacker who somehow got a valid sid couldn't pivot to another user.
    if session.user_id != payload.get("sub"):
        logger.warning(
            "session_user_mismatch sid=%s token_sub=%s session_user=%s ip=%s",
            sid, payload.get("sub"), session.user_id, client_ip,
        )
        raise HTTPException(
            status_code=401,
            detail={"code": "SESSION_REVOKED",
                    "message": "Session/user mismatch."},
        )


def _enforce_api_key_scopes(request: Request, scopes) -> None:
    """Refuse a restricted API key on any route its scopes do not grant (W9).

    Unscoped and legacy-scoped keys pass untouched. On /api/v1/execute the
    command is not known yet, so the key's capabilities are left on
    request.state for execute_command to check against the command.
    """
    if not api_key_scopes.is_restricted(scopes):
        return
    caps = api_key_scopes.capabilities_for(scopes)
    path = request.url.path.rstrip('/')
    if request.method.upper() == 'POST' and path == api_key_scopes.EXECUTE_PATH:
        request.state.api_key_capabilities = caps
        return
    need = api_key_scopes.route_capability(request.method, path)
    if need is None or need not in caps:
        raise HTTPException(403, 'API key scope does not allow this endpoint')


async def get_current_user(request: Request, credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme), db: AsyncSession = Depends(get_db)) -> User | None:
    if credentials and credentials.scheme == "Bearer":
        payload = decode_token(credentials.credentials)
        # First-party tokens never carry `aud`; an aud-bearing token was minted
        # for an OIDC/M2M client and is only valid at that client's endpoints
        # (userinfo, introspect), never as a Bastionary bearer token.
        if payload and payload.get('type') == 'access' and 'aud' not in payload:
            # If this JWT claims to be an impersonation token, validate the
            # backing ImpersonationToken row BEFORE returning a user. This is
            # what closes the session-revocation hole: ending the session in
            # the DB now immediately invalidates the JWT on the next request.
            if _is_impersonation_payload(payload):
                await _enforce_impersonation_validity(payload, db, request)
            else:
                # Non-impersonation access tokens: enforce that the bound
                # Session row is still alive. Closes the parallel revocation
                # hole for normal user sessions (role downgrades, admin-forced
                # logout, password reset, etc.).
                await _enforce_session_binding(payload, db, request)
            user = await db.execute(select(User).where(User.id == payload['sub']))
            authenticated_user = user.scalar_one_or_none()
            if authenticated_user is not None:
                request.state.security_actor_user_id = str(authenticated_user.id)  # covers: BAS-033
            return authenticated_user
        # Log failed token attempts for security auditing
        if credentials.credentials:
            logger.warning("invalid_token attempt from %s", get_client_ip(request))
    key = request.headers.get('X-API-Key')
    if key:
        result = await validate_api_key(db, key)
        if result:
            _enforce_api_key_scopes(request, result.get('scopes'))
            request.state.api_key_id = result.get('key_id')
            user = await db.execute(select(User).where(User.id == result['user_id']))
            authenticated_user = user.scalar_one_or_none()
            if authenticated_user is not None:
                request.state.security_actor_user_id = str(authenticated_user.id)  # covers: BAS-033
            return authenticated_user
    return None

async def require_user(user: User | None = Depends(get_current_user)) -> User:
    if not user:
        raise HTTPException(401, 'Authentication required')
    if not user.is_active:
        raise HTTPException(403, 'Account disabled')
    return user

async def require_superadmin(user: User = Depends(require_user)) -> User:
    if not user.is_superadmin:
        raise HTTPException(403, 'Superadmin required')
    return user

def require_permission(permission_code: str):
    async def permission_dependency(user=Depends(require_user), db=Depends(get_db)):
        if user.is_superadmin:
            return user
        from services.permission import check_permission
        if not await check_permission(db, user.id, permission_code):
            raise HTTPException(403, f'Permission required: {permission_code}')
        return user
    return permission_dependency


async def require_not_impersonating(
    request: Request,
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    user: User = Depends(require_user),
) -> User:
    """Block sensitive operations (password change, MFA enrollment, API-key
    rotation, email change, etc.) when the caller is acting through an
    impersonation token. Apply alongside `require_user` on those endpoints.
    """
    if credentials and credentials.scheme == "Bearer":
        payload = decode_token(credentials.credentials)
        if payload and _is_impersonation_payload(payload):
            client = get_client_ip(request)
            logger.warning(
                "impersonation_blocked_sensitive_op from=%s sub=%s path=%s",
                client, payload.get("sub"), request.url.path,
            )
            raise HTTPException(
                status_code=403,
                detail={
                    "code": "IMPERSONATION_FORBIDDEN",
                    "message": "This operation is not permitted while impersonating another user",
                },
            )
    return user


async def require_step_up(
    request: Request,
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    db: AsyncSession = Depends(get_db),
) -> User:
    """Require a valid step-up token (type=step_up) for sensitive operations."""
    if credentials and credentials.scheme == "Bearer":
        payload = decode_token(credentials.credentials)
        if payload and payload.get("type") == "step_up":
            # A step-up token is only as good as the session it was issued in:
            # it dies with a logout or revocation, and never comes from an
            # impersonation session.
            if _is_impersonation_payload(payload):
                raise HTTPException(403, "Step-up authentication required")
            await _enforce_session_binding(payload, db, request)
            result = await db.execute(select(User).where(User.id == payload["sub"]))
            user = result.scalar_one_or_none()
            if user and user.is_active:
                return user
    raise HTTPException(403, "Step-up authentication required")
