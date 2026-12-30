"""Command execution router — the core API endpoint."""

import json
import logging
from uuid import uuid4

from commands.registry import registry
from database import get_db
from fastapi import APIRouter, Depends, Request
from middleware.auth import (
    MFA_REQUIRED_MESSAGE,
    MFA_SELF_SERVICE_COMMANDS,
    _is_impersonation_payload,
    get_current_user,
    require_user,
    superadmin_needs_mfa,
)
from models.user import User
from pydantic import ValidationError as PydanticValidationError
from schemas.common import CommandRequest, CommandResponse
from services.audit import log_command
from services.permission import check_permission
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncSession
from utils.client_ip import get_client_ip
from utils.errors import BastionError, error_response, success_response
from utils.rate_limit_decorator import rate_limit
from utils.security import decode_token

router = APIRouter()

logger = logging.getLogger("bastion.execute")

# Command codes that mutate the CALLER's own security state (password, MFA,
# caller-owned API keys, email). When the caller is acting through an
# impersonation token, dispatching any of these is forbidden even if the
# impersonator carries the target user's effective sub claim. Admin-level
# operations on OTHER users (e.g. rotating the service JWT signing key at
# KEY.ROTATE, admin user CRUD) are NOT in this set — those are allowed while
# impersonating because the actor is explicitly targeting another identity.
IMPERSONATION_BLOCKED_COMMANDS: frozenset[str] = frozenset({
    "USER.CHANGE_PASSWORD",
    "MFA.SETUP",
    "MFA.VERIFY",
    "MFA.DISABLE",
    "KEY.CREATE",
    "KEY.REVOKE",
})

# In-process per-command execution counters: {command: {ok: int, err: int}}
COMMAND_COUNTERS: dict[str, dict[str, int]] = {}

def _bump(cmd: str, outcome: str) -> None:
    c = COMMAND_COUNTERS.setdefault(cmd, {"ok": 0, "err": 0})
    c[outcome] = c.get(outcome, 0) + 1


# ---------------------------------------------------------------------------
# Idempotency-Key replay store (DB-BACKED; CROSS-WORKER).
# A retried POST /execute carrying the same Idempotency-Key for the same caller
# and command replays the stored response instead of re-dispatching the handler
# -- this prevents double-charges / double-creates (LICENSE.CREATE,
# etc.) on client retry. The backing store
# is the execute_idempotency_keys table (services/idempotency_store.py): a retry
# that lands on a DIFFERENT gunicorn worker still replays, and a concurrent
# duplicate loses the UNIQUE race atomically. idempotency_get / idempotency_store
# are re-exported here so existing call sites + tests resolve them via this module.
# ---------------------------------------------------------------------------

from services.idempotency_store import (
    idempotency_get,
    idempotency_store,
)

# Command-code prefixes that are read-only (GET/LIST/VALIDATE/etc.). Replaying
# these has no side effect, so idempotency caching is skipped for them even when
# an Idempotency-Key header is present. Everything else is treated as mutating.
_READ_ONLY_VERBS: frozenset[str] = frozenset({
    "GET", "LIST", "LIST_ALL", "VALIDATE", "CHECK", "CHECK_LIMIT", "SEARCH",
    "VERIFY", "EXPORT", "DESCRIBE", "INFO", "STATUS", "OPTIONS", "PREVIEW",
    "LIST_PROVIDERS", "LIST_PAUSED", "LIST_ACTIVE_SEATS", "LIST_MACHINES",
})


def _is_mutating_command(command: str) -> bool:
    """Return True when a command can mutate state (so an Idempotency-Key replay
    is meaningful). The action verb is the segment after the last dot."""
    verb = command.rsplit(".", 1)[-1].upper() if "." in command else command.upper()
    return verb not in _READ_ONLY_VERBS


def _request_is_impersonation(request: Request) -> bool:
    """Return True when the Authorization bearer token on this request is an
    impersonation access token. Used to block sensitive self-modifying
    commands at the /execute dispatch layer (mirror of the
    require_not_impersonating FastAPI dependency on REST endpoints).
    """
    auth_header = request.headers.get("authorization") or request.headers.get("Authorization")
    if not auth_header or not auth_header.lower().startswith("bearer "):
        return False
    token = auth_header.split(" ", 1)[1].strip()
    if not token:
        return False
    payload = decode_token(token)
    if not payload or payload.get("type") != "access":
        return False
    return _is_impersonation_payload(payload)


@router.post("/execute", response_model=CommandResponse)
@rate_limit(requests=120, window=60)  # 120 req/min per IP — enough for desktop apps, blocks brute force
async def execute_command(
    body: CommandRequest,
    request: Request,
    db: AsyncSession = Depends(get_db),
    user: User | None = Depends(get_current_user),
):
    cmd = registry.get(body.command)
    if not cmd:
        _bump(body.command, "err")
        return error_response(body.command, "UNKNOWN_COMMAND", f"Unknown command: {body.command}")

    # Per-command rate limit for sensitive commands (login/MFA/reset/etc.).
    # This is in ADDITION to the coarse per-IP/per-tenant RateLimitMiddleware
    # (which counts ALL requests); this layer counts only the specific sensitive
    # command, keyed per-identity. Only commands with a configured limit pay any
    # cost. Anonymous callers key on client IP — the previous null user_id key
    # meant anon login/reset/MFA-validate were never limited. (Audit S6)
    from middleware.command_rate_limiter import check_command_rate_limit, get_command_limit
    if get_command_limit(body.command) is not None:
        identity = user.id if user is not None else ("ip:" + (get_client_ip(request, default=None) or "unknown"))
        allowed, _remaining, _reset_at = await check_command_rate_limit(identity, None, body.command)
        if not allowed:
            _bump(body.command, "err")
            return error_response(body.command, "RATE_LIMITED", "Too many requests for this command. Try again later.")

    # Disabled/suspended accounts must not act even with an otherwise-valid token.
    # This endpoint depends on get_current_user (the OPTIONAL variant), which does
    # not check is_active; require_user does, but /execute does not use it. Fail closed.
    if user is not None and not user.is_active:
        return error_response(body.command, "AUTH_ERROR", "Account disabled")

    if cmd.auth_required and user is None:
        return error_response(body.command, "AUTH_ERROR", "Authentication required")

    # A superadmin with no second factor may run only self-service commands
    # (sign out, enrol MFA or a passkey, manage own sessions). Covers: BS1.
    if superadmin_needs_mfa(user) and body.command not in MFA_SELF_SERVICE_COMMANDS:
        logger.warning("admin_mfa_blocked user_id=%s command=%s", user.id, body.command)
        return error_response(body.command, "MFA_REQUIRED", MFA_REQUIRED_MESSAGE)

    # A restricted API key (W9) may run only the commands its scopes grant.
    key_caps = getattr(request.state, "api_key_capabilities", None)
    if key_caps is not None:
        from services.api_key_scopes import command_capability
        need = command_capability(body.command)
        if need is None or need not in key_caps:
            _bump(body.command, "err")
            return error_response(body.command, "FORBIDDEN", "API key scope does not allow this command")

    # Block caller-self security mutations when acting through an impersonation
    # token. Mirrors require_not_impersonating on the equivalent REST endpoints.
    if body.command in IMPERSONATION_BLOCKED_COMMANDS and _request_is_impersonation(request):
        client = get_client_ip(request)
        logger.warning(
            "impersonation_blocked_sensitive_command from=%s user=%s command=%s",
            client, user.id if user else None, body.command,
        )
        _bump(body.command, "err")
        try:
            await log_command(db, body.command, "forbidden",
                              user_id=user.id if user else None,
                              params=body.params,
                              error_message="impersonation_forbidden")
        except Exception:
            logger.debug("ignored error", exc_info=True)
        return error_response(
            body.command,
            "IMPERSONATION_FORBIDDEN",
            "This operation is not permitted while impersonating another user",
        )

    # A command that declares permissions ALWAYS requires an authenticated user,
    # even if auth_required is False — otherwise an anonymous caller skips the
    # permission loop entirely (the old `if user and ...` guard was the bypass).
    if cmd.permissions and user is None:
        return error_response(body.command, "AUTH_ERROR", "Authentication required")
    for perm in cmd.permissions:
        if not user.is_superadmin:
            has_perm = await check_permission(db, user.id, perm)
            if not has_perm:
                try:
                    await log_command(db, body.command, "forbidden",
                                      user_id=user.id if user else None,
                                      params=body.params)
                except Exception:
                    logger.debug("ignored error", exc_info=True)
                return error_response(body.command, "FORBIDDEN", f"Permission required: {perm}")

    params = body.params
    if cmd.params_model:
        try:
            validated = cmd.params_model(**params)
            params = validated.model_dump()
        except PydanticValidationError as e:
            # Sanitized: report field locations + error types only.
            # Never echo str(e) — it embeds the submitted input values.
            details = "; ".join(
                f"{'.'.join(str(p) for p in err['loc'])}: {err['type']}"
                for err in e.errors()
            )
            return error_response(body.command, "VALIDATION_ERROR",
                                  f"Invalid parameters: {details}")

    if cmd.inject_client_ip:
        params = {**params, "client_ip": get_client_ip(request, default=None)}
    # Idempotency-Key replay: if the caller supplied an Idempotency-Key header and
    # this is a mutating command, replay a previously stored response for the same
    # (key, caller-scope, command) instead of re-dispatching the handler. This
    # protects against double-charges / double-creates on client retry. The replay
    # check runs AFTER auth/permission/validation so a cached success can never be
    # served to an unauthorized caller. (Audit: execute-idempotency)
    idem_key = request.headers.get("idempotency-key") or request.headers.get("Idempotency-Key")
    idem_scope = None
    if idem_key and _is_mutating_command(body.command):
        idem_scope = str(user.id) if user is not None else ("ip:" + (get_client_ip(request, default=None) or "unknown"))
        replayed = await idempotency_get(db, idem_key, idem_scope, body.command)
        if replayed is not None:
            _bump(body.command, "ok")
            return replayed

    # A rollback expires ORM attributes; retain the actor without implicit I/O.
    actor_user_id = user.id if user is not None else None  # covers: BAS-022
    try:
        result = await cmd.handler(db, user, **params)
    except BastionError as e:
        _bump(body.command, "err")
        # A failed handler can leave the DB transaction aborted (PostgreSQL aborts
        # the whole txn on any failed statement), which would make the audit write
        # below fail silently. Roll back first so the error is actually recorded.
        try:
            await db.rollback()
        except Exception:
            logger.debug("ignored error", exc_info=True)
        try:
            await log_command(db, body.command,
                              "captcha_failed" if e.code == "CAPTCHA_FAILED" else "error",
                              user_id=actor_user_id,
                              params=body.params, error_message=e.message,
                              ip_address=get_client_ip(request, default=None),
                              user_agent=request.headers.get("user-agent"))
        except Exception:
            logger.debug("ignored error", exc_info=True)
        return error_response(body.command, e.code, e.message)
    except Exception as e:
        _bump(body.command, "err")
        # Reuse the server-generated ID already exposed by security middleware;
        # never accept a correlation value from a request header or body.
        error_reference = getattr(request.state, "security_request_id", None) or uuid4().hex  # covers: BAS-022
        error_category = ("database_integrity" if isinstance(e, IntegrityError) else
                          "database" if isinstance(e, SQLAlchemyError) else "unexpected")
        # Exception text and tracebacks can embed SQL parameters or secrets.
        # Keep a fixed-size reference in the existing 1024-character column.
        import logging as _logging
        _logging.getLogger("bastion.execute").error(json.dumps({
            "event": "command_error", "command": body.command,
            "error_code": "INTERNAL_ERROR", "category": error_category,
            "reference": error_reference,
            "exception_type": f"{type(e).__module__}.{type(e).__qualname__}",
        }, separators=(",", ":"), sort_keys=True))
        # Roll back the possibly-aborted txn so the error audit row persists.
        try:
            await db.rollback()
        except Exception:
            logger.debug("ignored error", exc_info=True)
        try:
            await log_command(db, body.command, "error",
                              user_id=actor_user_id,
                              params=body.params,
                              error_message="Internal command failure; reference " + error_reference)
        except Exception:
            logger.debug("ignored error", exc_info=True)
        return error_response(body.command, "INTERNAL_ERROR", "An internal error occurred")

    _bump(body.command, "ok")

    try:
        await log_command(
            db, body.command, "success",
            user_id=actor_user_id,
            params=body.params,
            ip_address=get_client_ip(request, default=None),
            user_agent=request.headers.get("user-agent"),
        )
    except Exception:
        if body.command == "AUTH.REGISTER":
            raise  # covers: BAS-035

    response = success_response(body.command, result)

    # Persist the successful response for Idempotency-Key replay (24h TTL). Only
    # mutating commands with a supplied key are cached (idem_scope is set above
    # exactly in that case). A subsequent retry with the same key replays this.
    if idem_key and idem_scope is not None:
        try:
            await idempotency_store(db, idem_key, idem_scope, body.command, response)
        except Exception:
            if body.command == "AUTH.REGISTER":
                raise  # covers: BAS-035

    if body.command == "AUTH.REGISTER":
        await db.commit()  # covers: BAS-035

    return response


@router.get("/commands")
async def list_commands(_user: User = Depends(require_user)):
    return {"commands": registry.list_commands()}
