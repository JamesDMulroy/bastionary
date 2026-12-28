"""Auth service — register, login, logout, refresh, password reset, email verification."""

import logging
import secrets
import time
from datetime import UTC, datetime, timedelta

from models.user import Session, User
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession
from utils.errors import AuthError, BastionError, ConflictError, NotFoundError, ValidationError
from utils.security import (
    create_access_token,
    create_refresh_token,
    decode_token,
    hash_password,
    hash_token,
    verify_password,
)

from config import get_settings

# Maximum concurrent active sessions per user (oldest evicted when limit reached)
MAX_SESSIONS_PER_USER = 10


logger = logging.getLogger("bastion.auth")

# Fixed dummy bcrypt hash used to equalize work on the unknown-user login path
# so that response timing/behavior does not reveal whether an account exists
# (user enumeration defense — Audit C6/S-login-enum). Computed once at import.
_DUMMY_PASSWORD_HASH = hash_password("bastionary-enumeration-defense-dummy")

async def _run_hooks(db: AsyncSession, trigger: str, payload: dict) -> dict | None:
    """Run auth hooks for a trigger. Returns result or None on error."""
    try:
        from services.auth_hooks import execute_hooks
        return await execute_hooks(db, trigger, payload)
    except Exception:
        logger.exception("auth_hook_error trigger=%s", trigger)
        return None


async def _enforce_session_cap(db: AsyncSession, user_id: str) -> None:
    """Enforce MAX_SESSIONS_PER_USER concurrent ACTIVE (non-revoked) sessions.

    Call BEFORE inserting a new Session so that afterwards the user has at most
    MAX_SESSIONS_PER_USER active sessions. The oldest over-cap sessions are
    REVOKED (revoked=True), not hard-deleted: Session rows are audit-bearing and
    refresh-token reuse detection (Audit C2) keys off the revoked flag, so the
    rows must survive eviction. (Audit C8)
    """
    from sqlalchemy import update as sql_update
    active_session_ids = (await db.execute(
        select(Session.id)
        .where(Session.user_id == user_id, Session.revoked == False)
        .order_by(Session.created_at.asc())
    )).scalars().all()
    if len(active_session_ids) >= MAX_SESSIONS_PER_USER:
        evict_count = len(active_session_ids) - MAX_SESSIONS_PER_USER + 1
        await db.execute(
            sql_update(Session)
            .where(Session.id.in_(active_session_ids[:evict_count]))
            .values(revoked=True)
        )


async def register(db: AsyncSession, email: str, username: str, password: str,
                   display_name: str | None = None) -> User:
    email = email.strip().lower()
    username = username.strip()
    result = await db.execute(select(User).where(User.email == email))
    if result.scalar_one_or_none():
        raise ConflictError(f"User with email '{email}' already exists")

    result = await db.execute(select(User).where(User.username == username))
    if result.scalar_one_or_none():
        raise ConflictError(f"User with username '{username}' already exists")

    if len(password) < 8:
        raise ValidationError("Password must be at least 8 characters")

    # Pre-register hook
    hook_result = await _run_hooks(db, "pre_register", {
        "email": email, "username": username,
    })
    if hook_result and not hook_result.get("allow", True):
        raise AuthError(hook_result.get("reason", "Registration blocked by hook"))

    user = User(
        email=email, username=username,
        password_hash=hash_password(password),
        display_name=display_name or username,
        # Self-service registration does NOT prove mailbox ownership, so the
        # email starts unverified. Admin/SSO provisioning paths set this flag
        # explicitly via their own code paths. (Audit S8)
        email_verified=False,
    )
    # users.email / users.username are unique. The SELECT pre-checks above catch
    # the common case, but a concurrent registration can win the race after the
    # check; the losing insert must surface as a clean 409, not an uncaught
    # IntegrityError -> generic INTERNAL_ERROR (NXT-39). Savepoint rolls back only
    # the failed insert, keeping the outer txn alive.
    try:
        async with db.begin_nested():
            db.add(user)
            await db.flush()
    except IntegrityError:
        raise ConflictError(f"User with email '{email}' or username '{username}' already exists")
    await db.refresh(user)

    # Post-register hook (fire-and-forget)
    await _run_hooks(db, "post_register", {
        "user_id": user.id, "email": email, "username": username,
    })

    # covers: BAS-035
    from config import get_settings
    from services.mail_delivery import enqueue_welcome
    # Producer shares the registration transaction; never await provider I/O.
    provider = (get_settings().email_provider or "smtp").lower()
    await enqueue_welcome(db, user.id, provider)

    return user


async def login(db: AsyncSession, email: str, password: str,
                ip: str | None = None, device: str | None = None) -> dict:
    from services.account_lockout import check_lockout, clear_lockout, record_failed_attempt_committed

    email = email.strip().lower()
    result = await db.execute(select(User).where(User.email == email))
    user = result.scalar_one_or_none()
    if not user:
        # Constant-work path: perform a dummy bcrypt verify so an unknown email
        # costs the same as a known one with a wrong password. Without this, the
        # early return skips the bcrypt op and leaks account existence via timing
        # (Audit C6/S-login-enum). The result is intentionally discarded.
        verify_password(password, _DUMMY_PASSWORD_HASH)
        raise AuthError("Invalid credentials")

    # Organization/domain-level SSO enforcement blocks password login before
    # password verification so enterprise users are routed to the correct IdP.
    try:
        from services.enterprise_connections import resolve_sso_policy_for_email

        sso_policy = await resolve_sso_policy_for_email(db, email)
        if sso_policy.get("require_sso"):
            message = "Password login is disabled for this organization. Please use SSO."
            if sso_policy.get("redirect_url"):
                message += f" Continue with: {sso_policy['redirect_url']}"
            raise AuthError(message)
    except AuthError:
        raise
    except Exception:
        logger.exception("sso_enforcement_lookup_failed email=%s", email)

    # Check account lockout
    is_locked, reason = await check_lockout(db, user.id)
    if is_locked:
        raise AuthError(reason or "Account temporarily locked")

    if not verify_password(password, user.password_hash):
        # Persist the failed-attempt increment on an INDEPENDENT committed session
        # so it survives the /execute handler's `except BastionError: db.rollback()`
        # (Audit: lockout-via-execute). A request-session write would be discarded
        # by that rollback, so lockout never accumulated via /execute.
        await record_failed_attempt_committed(user.id)
        raise AuthError("Invalid credentials")

    # Successful login — clear any lockout state
    await clear_lockout(db, user.id)

    if not user.is_active:
        raise AuthError("Account disabled")

    # Check password expiry
    try:
        from services.password_expiry import check_password_expiry
        expiry = await check_password_expiry(db, user.id)
        if expiry.get("expired"):
            raise AuthError("Password expired. Please reset your password.")
    except AuthError:
        raise
    except Exception:
        logger.exception("password_expiry_check_failed user=%s", user.id)

    return await post_authentication_pipeline(
        db, user, ip=ip, device=device, login_method="password",
    )


async def passwordless_login(db: AsyncSession, user: User, login_method: str,
                             ip: str | None = None, device: str | None = None) -> dict:
    """Finish a sign-in that proved control of the mailbox instead of the
    password (magic link, email code, guest conversion).

    It applies the same policy as a password login: an organisation that
    requires SSO cannot be entered this way, and lockout, hooks, risk, flows
    and MFA all run before a session-bound token pair is issued. The result is
    either the token dict or the ``mfa_required`` challenge.
    """
    try:
        from services.enterprise_connections import resolve_sso_policy_for_email

        sso_policy = await resolve_sso_policy_for_email(db, user.email)
    except Exception:
        logger.exception("sso_enforcement_lookup_failed user=%s", user.id)
        sso_policy = {}
    if sso_policy.get("require_sso"):
        raise AuthError("This sign-in method is disabled for this organization. Please use SSO.")
    return await post_authentication_pipeline(db, user, ip=ip, device=device, login_method=login_method)


async def post_authentication_pipeline(
    db: AsyncSession,
    user: User,
    ip: str | None = None,
    device: str | None = None,
    login_method: str = "password",
) -> dict:
    """Shared post-authentication pipeline.

    Runs hooks, risk engine, flow engine, MFA gating, and finally creates a
    Session row with paired access/refresh tokens. Used by:
      • password login (after credential verification)
      • social/OAuth login (after provider-side identity confirmation)
      • any future identity flow that has already proven *who* the user is

    The caller MUST have already verified the user's identity by the time this
    is called. This function never re-checks credentials — it only enforces
    post-identity policy (lockout state, MFA, risk, flows, session creation).
    """
    from services.account_lockout import check_lockout, record_failed_attempt_committed

    email = user.email

    # Re-check lockout — social-login paths skip the password-side lockout
    # check, so we enforce it here before issuing any tokens.
    is_locked, reason = await check_lockout(db, user.id)
    if is_locked:
        raise AuthError(reason or "Account temporarily locked")

    if not user.is_active:
        raise AuthError("Account disabled")

    # Pre-login hook
    hook_result = await _run_hooks(db, "pre_login", {
        "user_id": user.id, "email": email, "ip": ip or "",
        "login_method": login_method,
    })
    if hook_result and not hook_result.get("allow", True):
        raise AuthError(hook_result.get("reason", "Login blocked by hook"))

    # ── Adaptive risk scoring (SP5) ──────────────────────────────────────────
    risk_score = 0
    risk_band = "low"
    risk_reasons: list[str] = []
    try:
        from services.anomaly_detection import check_login_anomaly
        from services.risk_engine import RiskEngine
        anomaly = await check_login_anomaly(user.id, ip or "0.0.0.0", device or "", db=db)
        signals = {
            "is_new_user": not bool(getattr(user, "email_verified", True)),
            "login_attempts": int(anomaly.get("score", 0) // 20),
            "is_from_untrusted_location": "geo_anomaly" in (anomaly.get("reasons") or []),
            "mfa_enabled": bool(user.mfa_enabled),
            "is_new_device": "new_device" in (anomaly.get("reasons") or []) or "new_fingerprint" in (anomaly.get("reasons") or []),
            "email_verified": bool(getattr(user, "email_verified", True)),
        }
        engine = RiskEngine(signals)
        risk_score = engine.assess_risk()
        risk_reasons = engine.get_reasons()
        if risk_score >= 70:
            risk_band = "critical"
        elif risk_score >= 40:
            risk_band = "high"
        elif risk_score >= 20:
            risk_band = "medium"
        if risk_band == "critical":
            await record_failed_attempt_committed(user.id)
            raise AuthError("Login blocked by risk policy. Contact support.")
    except AuthError:
        raise
    except Exception:
        logger.exception("risk_assessment_failed user=%s", user.id)

    # ── Flow engine (SP6) — configured flow overrides hardcoded logic ──
    flow_require_mfa = False
    try:
        from services.flow_runner import run_trigger as _flow_run_trigger
        flow_ctx = {
            "user": {
                "id": user.id,
                "email": user.email,
                "email_verified": bool(getattr(user, "email_verified", True)),
                "mfa_enabled": bool(user.mfa_enabled),
                "is_superadmin": bool(getattr(user, "is_superadmin", False)),
            },
            "ip": ip or "",
            "device": device or "",
            "login_method": login_method,
        }
        verdict = await _flow_run_trigger(
            db, "login", flow_ctx,
            risk_score=risk_score, risk_band=risk_band,
        )
        if verdict is not None:
            if verdict.get("outcome") == "deny":
                await record_failed_attempt_committed(user.id)
                raise AuthError(verdict.get("reason") or "Login blocked by flow")
            flow_require_mfa = bool(verdict.get("require_mfa"))
    except AuthError:
        raise
    except Exception:
        logger.exception("flow_engine_failed user=%s", user.id)

    # SMS MFA gate: if user has SMS MFA enrolled and no OTP code was provided, challenge
    try:
        from services.auth_sms_mfa_patch import check_sms_mfa
        sms_challenge = await check_sms_mfa(user, None)
        if sms_challenge:
            return sms_challenge
    except Exception:
        logger.exception("sms_mfa_check_failed user=%s", user.id)

    # If MFA is enabled OR risk is high OR a flow demanded it, return a short-lived mfa_token
    if user.mfa_enabled or risk_band == "high" or flow_require_mfa:
        from services.mfa import create_mfa_token
        return {
            "mfa_required": True,
            "mfa_token": create_mfa_token(user.id),
            "risk_score": risk_score,
            "risk_band": risk_band,
            "risk_reasons": risk_reasons,
            "step_up_reason": "high_risk" if (not user.mfa_enabled and risk_band == "high") else None,
            "login_method": login_method,
        }

    session_result = await _create_session_tokens(db, user, ip, device)
    session_result["risk_score"] = risk_score
    session_result["risk_band"] = risk_band
    session_result["risk_reasons"] = risk_reasons
    session_result["login_method"] = login_method

    # Post-login hook (fire-and-forget)
    await _run_hooks(db, "post_login", {
        "user_id": user.id, "email": email, "ip": ip or "",
        "login_method": login_method,
    })

    # Anomaly detection
    try:
        from services.anomaly_detection import check_login_anomaly
        anomaly = await check_login_anomaly(
            user.id, ip or "127.0.0.1", device or "", db=db,
        )
        if anomaly.get("anomalous"):
            session_result["anomaly"] = anomaly
    except Exception:
        logger.exception("anomaly_check_failed user=%s", user.id)

    return session_result


async def create_login_session(db: AsyncSession, user: User,
                               ip: str | None = None,
                               device: str | None = None) -> dict:
    """Create a full login session for a user (used after MFA validation)."""
    return await _create_session_tokens(db, user, ip, device)


async def _create_session_tokens(db: AsyncSession, user: User,
                                 ip: str | None = None,
                                 device: str | None = None) -> dict:
    from services.session_guard import lock_active_user
    await lock_active_user(db, str(user.id))  # covers: BAS-032
    import uuid as _uuid

    # Inject custom claims into access token
    extra_claims: dict = {}
    try:
        from services.custom_claims import get_public_claims_for_token
        extra_claims = await get_public_claims_for_token(db, user.id)
    except Exception:
        logger.exception("custom_claims_load_failed user=%s", user.id)

    # Enforce session concurrency: revoke oldest active sessions if over limit.
    await _enforce_session_cap(db, user.id)

    # Pre-generate the Session.id so we can bind the access token to it
    # via a `sid` claim. This lets get_current_user reject tokens whose
    # session has been revoked or deleted.
    session_id = str(_uuid.uuid4())
    refresh_tok = create_refresh_token(user.id)

    bound_claims = dict(extra_claims or {})
    bound_claims["sid"] = session_id
    access_token = create_access_token(user.id, extra=bound_claims)

    session = Session(
        id=session_id,
        user_id=user.id,
        refresh_token_hash=hash_token(refresh_tok),
        ip_address=ip,
        device_info=device,
        expires_at=(datetime.now(UTC) + timedelta(days=30)).replace(tzinfo=None),
    )
    db.add(session)
    await db.flush()
    # covers: BAS-037
    from services.security_alerts import enqueue_privileged_signin
    await enqueue_privileged_signin(db, str(user.id), str(session.id))
    await db.refresh(user)

    return {
        "access_token": access_token,
        "refresh_token": refresh_tok,
        "token_type": "bearer",
        "user": user,
    }


async def logout(db: AsyncSession, user_id: str, refresh_token: str) -> None:
    # Pre-logout hook
    await _run_hooks(db, "pre_logout", {"user_id": user_id})

    # No refresh token supplied (the common bearer-only logout): nothing to revoke
    # server-side — succeed cleanly rather than hashing an empty string.
    if not refresh_token:
        logger.info("logout_no_refresh_token user_id=%s", user_id)
        return

    token_hash = hash_token(refresh_token)
    result = await db.execute(
        select(Session).where(
            Session.user_id == user_id,
            Session.refresh_token_hash == token_hash,
            Session.revoked == False,
        )
    )
    session = result.scalar_one_or_none()
    if session:
        session.revoked = True
        await db.flush()
        # Best-effort fan-out: notify Keep / other subscribers that a session
        # was revoked. Failures in the hub must not block logout.
        try:
            from services.revocation_hub import publish_session_revoked
            await publish_session_revoked(session.id, session.user_id)
        except Exception:
            logger.debug("ignored error", exc_info=True)

    # Post-logout hook
    await _run_hooks(db, "post_logout", {"user_id": user_id})


async def _revoke_session_family(user_id: str) -> None:
    """Revoke ALL of a user's active sessions on an independent, committed
    session so the revoke survives the request-transaction rollback that the
    /execute handler performs after refresh() raises AuthError (Audit C2)."""
    from database import async_session
    from sqlalchemy import update as sql_update

    async with async_session() as side:
        await side.execute(
            sql_update(Session)
            .where(Session.user_id == user_id, Session.revoked == False)
            .values(revoked=True)
        )
        await side.commit()


async def _revoke_single_session(session_id: str) -> None:
    """Revoke a single session on an independent, committed session (same
    rollback-survival rationale as _revoke_session_family) — used for the
    expired-session branch of refresh() (Audit C2)."""
    from database import async_session
    from sqlalchemy import update as sql_update

    async with async_session() as side:
        await side.execute(
            sql_update(Session)
            .where(Session.id == session_id, Session.revoked == False)
            .values(revoked=True)
        )
        await side.commit()


async def refresh(db: AsyncSession, refresh_token: str) -> dict:
    # covers: BAS-033
    try:
        return await _refresh_impl(db, refresh_token)
    except BastionError as error:
        from services.security_audit import record_event
        payload = decode_token(refresh_token)
        subject = payload.get("sub") if payload and payload.get("type") == "refresh" else None
        await record_event(
            "token.refresh.refused", subject_user_id=subject,
            reason_code=error.code,
        )
        raise


async def _refresh_impl(db: AsyncSession, refresh_token: str) -> dict:
    payload = decode_token(refresh_token)
    if not payload or payload.get("type") != "refresh":
        raise AuthError("Invalid refresh token")

    token_hash = hash_token(refresh_token)
    # Look up the session bound to this refresh token REGARDLESS of revoked
    # state so we can distinguish a never-seen token from a replayed (already
    # rotated) one. (Audit C2)
    result = await db.execute(
        select(Session).where(Session.refresh_token_hash == token_hash)
    )
    old_session = result.scalar_one_or_none()
    if old_session is None:
        raise AuthError("Invalid refresh token")

    user_id = payload["sub"]
    now = datetime.now(UTC).replace(tzinfo=None)

    # Reuse detection: a refresh token whose session was already revoked is
    # being replayed (token theft / rotation reuse). Revoke the entire family
    # (all of the user's sessions) and refuse.
    #
    # The revoke MUST be committed on a SEPARATE session (Audit C2). The primary
    # /execute handler does `except BastionError: await db.rollback()` after a
    # handler raises, which would erase a revoke written on the request session
    # `db` — so reuse detection silently did nothing on the /execute path.
    # Mirroring the B4 audit-log-on-separate-connection pattern, we commit the
    # family-revoke out-of-band so it survives the request rollback that follows
    # the AuthError below.
    if old_session.revoked:
        await _revoke_session_family(old_session.user_id)
        logger.warning("refresh_token_reuse_detected user=%s session=%s", old_session.user_id, old_session.id)
        raise AuthError("Invalid refresh token")

    # Expiry enforcement: an expired (but not-yet-revoked) session must not mint
    # new tokens. Revoke it and refuse. Committed on a separate session for the
    # same reason as the reuse-revoke above (Audit C2).
    session_exp = old_session.expires_at
    if session_exp is not None and session_exp.tzinfo is not None:
        session_exp = session_exp.replace(tzinfo=None)
    if session_exp is not None and session_exp <= now:
        await _revoke_single_session(old_session.id)
        raise AuthError("Invalid refresh token")

    # Rotate: revoke the consumed session.
    from services.session_guard import lock_active_user
    await lock_active_user(db, str(payload['sub']))  # covers: BAS-032
    old_session.revoked = True

    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()
    if not user or not user.is_active:
        raise AuthError("Account disabled")

    # Inject custom claims on refresh too
    extra_claims: dict = {}
    try:
        from services.custom_claims import get_public_claims_for_token
        extra_claims = await get_public_claims_for_token(db, user.id)
    except Exception:
        logger.exception("custom_claims_load_failed user=%s", user.id)

    settings = get_settings()
    if settings.refresh_token_sliding_window:
        new_refresh_expires = now + timedelta(days=settings.refresh_token_sliding_window_days)
    else:
        new_refresh_expires = now + timedelta(days=settings.refresh_token_expire_days)
    new_refresh = create_refresh_token(user.id, expires_at=new_refresh_expires)

    # Pre-generate the new Session.id so the rotated access token can carry
    # a `sid` claim bound to it (matches _create_session_tokens behaviour).
    import uuid as _uuid
    new_session_id = str(_uuid.uuid4())
    bound_claims = dict(extra_claims or {})
    bound_claims["sid"] = new_session_id
    access_token = create_access_token(user.id, extra=bound_claims)

    # Enforce the same concurrency cap as login. The consumed old_session was
    # just marked revoked above, so it no longer counts as active. Without this,
    # repeated refreshes could grow a user's active-session count unbounded
    # because only login previously enforced the cap. (Audit C8)
    await _enforce_session_cap(db, user.id)

    new_session = Session(
        id=new_session_id,
        user_id=user.id,
        refresh_token_hash=hash_token(new_refresh),
        expires_at=new_refresh_expires,
    )
    db.add(new_session)
    await db.flush()

    return {
        "access_token": access_token,
        "refresh_token": new_refresh,
        "token_type": "bearer",
        "user": user,
    }


async def forgot_password(db: AsyncSession, email: str) -> dict:
    from config import get_settings as _get_settings
    email = email.strip().lower()
    result = await db.execute(select(User).where(User.email == email))
    user = result.scalar_one_or_none()
    if not user:
        # Return same shape regardless to prevent email enumeration
        return {"sent": True}

    # Use a random jti so the reset token is single-use (consumed jtis are tracked
    # in the shared DB-backed reset_token_store; see reset_password).
    jti = secrets.token_urlsafe(16)
    token = create_access_token(
        user.id,
        extra={"jti": jti},
        token_type="reset",
        expires_minutes=60,
    )
    # Send password reset email (logs only if BASTION_SMTP_ENABLED=false)
    try:
        from services.email_service import send_password_reset_email
        await send_password_reset_email(user.email, password_reset_url(token))
    except Exception:
        import logging as _logging
        _logging.getLogger("bastion.auth").exception("failed_to_send_password_reset_email user=%s", user.id)

    response: dict = {"sent": True}
    # Only include token in debug mode for testing
    if _get_settings().debug:
        response["reset_token"] = token
    return response


async def reset_password(db: AsyncSession, token: str, new_password: str) -> None:
    from sqlalchemy import update as sql_update

    payload = decode_token(token)
    if not payload or payload.get("type") != "reset":
        raise AuthError("Invalid reset token")

    jti = payload.get("jti")
    if not jti:
        raise AuthError("Reset token missing jti — refuse legacy tokens")

    if len(new_password) < 8:
        raise ValidationError("Password must be at least 8 characters")

    result = await db.execute(select(User).where(User.id == payload["sub"]))
    user = result.scalar_one_or_none()
    if not user:
        raise NotFoundError("User", payload["sub"])

    # Single-use enforcement via a SHARED, PERSISTENT, ATOMIC store (DB table with
    # a unique jti primary key). The previous in-process `_used_reset_jti` set was
    # per-worker and lost on restart, so a reset token was replayable across the
    # 2 Gunicorn workers (Audit B5/S-reset). Claiming the jti BEFORE applying the
    # password change makes the unique constraint the concurrency gate: a second
    # consumption (concurrent or sequential, any worker) gets False and is rejected.
    from services.reset_token_store import mark_reset_token_used

    now = time.time()
    # Pin slightly past the natural 60-min expiry so clock skew can't be exploited.
    claimed = await mark_reset_token_used(db, jti, now + (60 * 60) + 60)
    if not claimed:
        raise AuthError("Reset token already used")

    user.password_hash = hash_password(new_password)

    # Revoke all existing sessions — password reset invalidates everything
    await db.execute(
        sql_update(Session)
        .where(Session.user_id == user.id, Session.revoked == False)
        .values(revoked=True)
    )

    # Record password change for expiry tracking
    try:
        from services.password_expiry import record_password_change
        await record_password_change(db, user.id)
    except Exception:
        logger.exception("password_change_record_failed user=%s", user.id)

    await db.flush()


async def create_verification_token(db: AsyncSession, user_id: str) -> str:
    """Generate an email verification token for a user.

    Returns the JWT token. The caller is responsible for delivering it
    (e.g., via email with a link containing the token).
    """
    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()
    if not user:
        raise NotFoundError("User", user_id)
    if user.email_verified:
        raise ValidationError("Email already verified")
    # 24-hour expiry for verification tokens
    token = create_access_token(user.id, token_type="email_verify", expires_minutes=1440)
    return token


def password_reset_url(token: str) -> str:
    """The one canonical link for password-reset emails: the hosted /reset-password page.

    Like email_verification_url, the token rides in the URL fragment, which browsers
    never send to the server, so it stays out of access logs, proxy logs and Referer.
    """
    from config import get_settings as _get_settings
    return f"{_get_settings().app_url.rstrip('/')}/reset-password#token={token}"


def email_verification_url(token: str) -> str:
    """The one canonical link for verification emails: the hosted /verify-email page.

    The token rides in the URL fragment, which browsers never send to the server,
    so it cannot land in access logs, proxy logs or Referer headers.
    """
    from config import get_settings as _get_settings
    return f"{_get_settings().app_url.rstrip('/')}/verify-email#token={token}"


async def send_verification_email(db: AsyncSession, user_id: str) -> dict:
    """Create a verification token and email the /verify-email link to the user."""
    token = await create_verification_token(db, user_id)
    user = (await db.execute(select(User).where(User.id == user_id))).scalar_one()
    from services.email_service import send_email_verification_email
    sent = await send_email_verification_email(user.email, email_verification_url(token))
    return {"sent": bool(sent)}


async def verify_email(db: AsyncSession, token: str) -> dict:
    """Verify a user's email address using a verification token.

    Returns dict with verified status.
    """
    payload = decode_token(token)
    if not payload or payload.get("type") != "email_verify":
        raise AuthError("Invalid verification token")

    user_id = payload["sub"]
    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()
    if not user:
        raise NotFoundError("User", user_id)

    if user.email_verified:
        return {"verified": True, "already_verified": True}

    user.email_verified = True
    await db.flush()
    return {"verified": True, "already_verified": False}
