"""REST auth routes — convenience wrappers over the command system."""

import logging

import services.auth as auth_svc
import services.mfa as mfa_svc
from database import get_db
from fastapi import APIRouter, Depends, Request
from fastapi.security import HTTPAuthorizationCredentials
from middleware.auth import bearer_scheme, require_not_impersonating, require_user
from middleware.command_rate_limiter import check_command_rate_limit
from models.user import User
from pydantic import BaseModel
from schemas.auth import (
    ForgotPasswordParams,
    LoginParams,
    MfaCodeParams,
    MfaValidateParams,
    RefreshParams,
    RegisterParams,
    ResetPasswordParams,
    VerifyEmailParams,
)
from schemas.user import UserOut
from services.audit import log_command
from services.captcha import is_captcha_enabled, verify_captcha
from services.risk_engine import RiskEngine
from slowapi import Limiter
from sqlalchemy.ext.asyncio import AsyncSession
from utils.client_ip import get_client_ip
from utils.errors import BastionError, error_response, success_response

router = APIRouter(prefix="/auth", tags=["auth"])
limiter = Limiter(key_func=get_client_ip)
_log = logging.getLogger(__name__)


@router.get("/login-options")
async def login_options():
    """What the sign-in page may offer on this server (public, no secrets)."""
    from config import get_settings as _get_settings
    return {"registration": bool(_get_settings().enable_public_registration)}


@router.post("/register")
async def register(body: RegisterParams, request: Request, db: AsyncSession = Depends(get_db)):
    from config import get_settings as _get_settings
    if not _get_settings().enable_public_registration:
        from utils.errors import error_response as _err
        return _err("AUTH.REGISTER", "REGISTRATION_DISABLED",
                    "Public registration is disabled on this instance. Contact your administrator.")
    ip = get_client_ip(request, default=None)
    try:
        if is_captcha_enabled():
            captcha_result = await verify_captcha(body.captcha_token, ip)
            if not captcha_result["success"]:
                await log_command(db, "AUTH.REGISTER", "captcha_failed", ip_address=ip)
                return error_response("AUTH.REGISTER", "CAPTCHA_FAILED", "CAPTCHA verification failed")
        params = body.model_dump()
        params.pop("captcha_token", None)
        user = await auth_svc.register(db, **params)
        await log_command(db, "AUTH.REGISTER", "success", user_id=str(user.id), ip_address=ip)
        response = success_response("AUTH.REGISTER", UserOut.model_validate(user).model_dump())
        await db.commit()  # covers: BAS-035
        try:
            await auth_svc.send_verification_email(db, user.id)
        except Exception:
            _log.exception("verification_email_failed user=%s", user.id)
        return response
    except BastionError as e:
        await log_command(db, "AUTH.REGISTER", "error", ip_address=ip, error_message=e.message)
        return error_response("AUTH.REGISTER", e.code, e.message)


# In-process login counters, exposed via /metrics
LOGIN_COUNTERS = {"ok": 0, "fail": 0, "mfa_challenge": 0, "blocked": 0}


@router.post("/login")
async def login(body: LoginParams, request: Request, db: AsyncSession = Depends(get_db)):
    ip = get_client_ip(request, default=None)
    try:
        if is_captcha_enabled():
            captcha_result = await verify_captcha(body.captcha_token, ip)
            if not captcha_result["success"]:
                LOGIN_COUNTERS["blocked"] += 1
                await log_command(db, "AUTH.LOGIN", "captcha_failed", ip_address=ip)
                return error_response("AUTH.LOGIN", "CAPTCHA_FAILED", "CAPTCHA verification failed")
        params = body.model_dump()
        params.pop("captcha_token", None)
        result = await auth_svc.login(db, ip=ip, **params)
        # MFA flow: password OK but TOTP still required
        if result.get("mfa_required"):
            LOGIN_COUNTERS["mfa_challenge"] += 1
            await log_command(db, "AUTH.LOGIN", "mfa_required", ip_address=ip)
            return success_response("AUTH.LOGIN", result)

        # Adaptive MFA: assess risk after successful credential validation
        user_obj = result.get("user")
        if user_obj:
            try:
                from database import engine as _engine
                from sqlalchemy import text as _text
                async with _engine.connect() as _conn:
                    mfa_count_row = await _conn.execute(
                        _text("SELECT COUNT(*) FROM totp_credentials WHERE user_id=:uid AND active=true "
                              "UNION ALL SELECT COUNT(*) FROM webauthn_credentials WHERE user_id=:uid AND active=true"),
                        {"uid": str(user_obj.id)}
                    )
                    mfa_enrolled = any(r[0] > 0 for r in mfa_count_row.fetchall())
            except Exception:
                mfa_enrolled = getattr(user_obj, 'totp_enabled', False)

            risk_data = {
                "is_new_user": not getattr(user_obj, 'email_verified', True),
                "email_verified": getattr(user_obj, 'email_verified', True),
                "mfa_enabled": mfa_enrolled,
            }
            engine = RiskEngine(risk_data)
            risk_score = engine.assess_risk()
            if risk_score >= 70 and not mfa_enrolled:
                LOGIN_COUNTERS["blocked"] += 1
                await log_command(db, "AUTH.LOGIN", "adaptive_mfa_blocked", ip_address=ip,
                                  user_id=str(user_obj.id))
                return error_response("AUTH.LOGIN", "RISK_TOO_HIGH",
                                      "Login blocked due to high risk. Please contact support or enroll MFA.")
            if risk_score >= 40 and not mfa_enrolled:
                LOGIN_COUNTERS["mfa_challenge"] += 1
                await log_command(db, "AUTH.LOGIN", "adaptive_mfa_required", ip_address=ip,
                                  user_id=str(user_obj.id))
                return success_response("AUTH.LOGIN", {
                    "adaptive_mfa_required": True,
                    "risk_score": risk_score,
                    "message": "Step-up authentication required due to elevated risk. Please enroll MFA.",
                })

        # Impossible travel detection — flag suspicious cross-location logins
        if ip and user_obj:
            try:
                from services.impossible_travel import check_impossible_travel
                travel_result = await check_impossible_travel(db, str(user_obj.id), ip)
                if travel_result.get("detected"):
                    await log_command(db, "AUTH.LOGIN", "impossible_travel_flagged",
                                      user_id=str(user_obj.id), ip_address=ip,
                                      params={"speed_kmh": travel_result.get("speed_kmh")})
                    result["security_warning"] = {
                        "type": "impossible_travel",
                        "message": "Login detected from an unusual location.",
                        "speed_kmh": travel_result.get("speed_kmh"),
                    }
            except Exception:
                _log.debug("ignored error", exc_info=True)

        LOGIN_COUNTERS["ok"] += 1
        user_id = str(result["user"].id) if hasattr(result["user"], "id") else None
        await log_command(db, "AUTH.LOGIN", "success", user_id=user_id, ip_address=ip)
        result["user"] = UserOut.model_validate(result["user"]).model_dump()
        return success_response("AUTH.LOGIN", result)
    except BastionError as e:
        LOGIN_COUNTERS["fail"] += 1
        await log_command(db, "AUTH.LOGIN", "error", ip_address=ip, error_message=e.message)
        return error_response("AUTH.LOGIN", e.code, e.message)


class LogoutParams(BaseModel):
    refresh_token: str | None = None


@router.post("/logout")
async def logout(body: LogoutParams | None = None,
                 request: Request = None,
                 user: User = Depends(require_user),
                 db: AsyncSession = Depends(get_db)):
    ip = get_client_ip(request, default=None) if request else None
    try:
        # The client must send the refresh_token to revoke the session.
        # Access tokens cannot be used to look up sessions.
        if body and body.refresh_token:
            await auth_svc.logout(db, user.id, body.refresh_token)
        else:
            _log.warning('{"event": "logout_no_refresh_token", "user_id": "%s"}', str(user.id))
        await log_command(db, "AUTH.LOGOUT", "success", user_id=str(user.id), ip_address=ip)
        # Commit revocation before the next request can observe logout success.
        await db.commit()  # covers: BAS-001
        return success_response("AUTH.LOGOUT", {"logged_out": True})
    except BastionError as e:
        await log_command(db, "AUTH.LOGOUT", "error", user_id=str(user.id), ip_address=ip, error_message=e.message)
        return error_response("AUTH.LOGOUT", e.code, e.message)


class StepUpParams(BaseModel):
    password: str


@router.post("/step-up")
async def step_up(
    body: StepUpParams,
    user: User = Depends(require_not_impersonating),
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    db: AsyncSession = Depends(get_db),
):
    """Issue a short-lived step-up token after re-verifying the user's password.

    The returned token (type=step_up, 5-minute expiry) can be used to access
    endpoints protected by require_step_up for sensitive operations.
    """
    try:
        from utils.security import create_access_token, decode_token, verify_password
        if not verify_password(body.password, user.password_hash):
            raise BastionError("AUTH.STEP_UP_DENIED", "Invalid password")
        # Bind the step-up token to the caller's session so it is revoked with it.
        caller = decode_token(credentials.credentials) if credentials else None
        sid = (caller or {}).get("sid")
        if not sid:
            # An API-key caller has no session to bind to, and an unbound
            # step-up token would be refused by require_step_up anyway.
            raise BastionError("AUTH.STEP_UP_NEEDS_SESSION", "Step-up requires a signed-in session")
        token = create_access_token(
            user.id, extra={"sid": sid}, token_type="step_up", expires_minutes=5
        )
        return success_response("AUTH.STEP_UP", {"step_up_token": token, "expires_in": 300})
    except BastionError as e:
        return error_response("AUTH.STEP_UP", e.code, e.message)


@router.post("/refresh")
async def refresh(body: RefreshParams, db: AsyncSession = Depends(get_db)):
    try:
        result = await auth_svc.refresh(db, body.refresh_token)
        result["user"] = UserOut.model_validate(result["user"]).model_dump()
        return success_response("AUTH.REFRESH", result)
    except BastionError as e:
        return error_response("AUTH.REFRESH", e.code, e.message)


@router.post("/forgot-password")
async def forgot_password(request: Request, body: ForgotPasswordParams, db: AsyncSession = Depends(get_db)):
    try:
        allowed, _, _ = await check_command_rate_limit(
            "ip:" + (get_client_ip(request) or "unknown"), None, "AUTH.FORGOT_PASSWORD"
        )
        if not allowed:
            raise BastionError("RATE_LIMITED", "Too many requests. Try again shortly.")
        result = await auth_svc.forgot_password(db, **body.model_dump())
        return success_response("AUTH.FORGOT_PASSWORD", result)
    except BastionError as e:
        return error_response("AUTH.FORGOT_PASSWORD", e.code, e.message)


@router.post("/reset-password")
async def reset_password(request: Request, body: ResetPasswordParams, db: AsyncSession = Depends(get_db)):
    try:
        allowed, _, _ = await check_command_rate_limit(
            "ip:" + (get_client_ip(request) or "unknown"), None, "AUTH.RESET_PASSWORD"
        )
        if not allowed:
            raise BastionError("RATE_LIMITED", "Too many requests. Try again shortly.")
        await auth_svc.reset_password(db, **body.model_dump())
        return success_response("AUTH.RESET_PASSWORD", {"reset": True})
    except BastionError as e:
        return error_response("AUTH.RESET_PASSWORD", e.code, e.message)


@router.post("/verify-email")
async def verify_email(body: VerifyEmailParams, db: AsyncSession = Depends(get_db)):
    try:
        result = await auth_svc.verify_email(db, body.token)
        return success_response("AUTH.VERIFY_EMAIL", result)
    except BastionError as e:
        return error_response("AUTH.VERIFY_EMAIL", e.code, e.message)


@router.post("/send-verification")
async def send_verification(user: User = Depends(require_user),
                            db: AsyncSession = Depends(get_db)):
    """Email the authenticated user a fresh /verify-email link (token never returned)."""
    try:
        await auth_svc.send_verification_email(db, user.id)
        return success_response("AUTH.SEND_VERIFICATION", {"sent": True})
    except BastionError as e:
        return error_response("AUTH.SEND_VERIFICATION", e.code, e.message)


@router.get("/captcha-config")
async def captcha_config():
    """Get CAPTCHA configuration for the frontend (site key, provider)."""
    from services.captcha import get_captcha_config
    config = await get_captcha_config()
    return success_response("AUTH.CAPTCHA_CONFIG", config)


# ── MFA Endpoints ──────────────────────────────────────────────────────────────


@router.post("/mfa/setup")
async def mfa_setup(user: User = Depends(require_not_impersonating),
                    db: AsyncSession = Depends(get_db)):
    """Generate TOTP secret + QR code. Does not enable MFA until verified."""
    try:
        result = await mfa_svc.setup_mfa(db, user)
        return success_response("AUTH.MFA_SETUP", result)
    except BastionError as e:
        return error_response("AUTH.MFA_SETUP", e.code, e.message)


@router.post("/mfa/verify")
async def mfa_verify(body: MfaCodeParams, user: User = Depends(require_not_impersonating),
                     db: AsyncSession = Depends(get_db)):
    """Verify a TOTP code to enable MFA on the account."""
    try:
        result = await mfa_svc.verify_mfa(db, user, body.code)
        return success_response("AUTH.MFA_VERIFY", result)
    except BastionError as e:
        return error_response("AUTH.MFA_VERIFY", e.code, e.message)


@router.post("/mfa/disable")
async def mfa_disable(body: MfaCodeParams, user: User = Depends(require_not_impersonating),
                      db: AsyncSession = Depends(get_db)):
    """Disable MFA. Requires a valid TOTP code."""
    try:
        result = await mfa_svc.disable_mfa(db, user, body.code)
        return success_response("AUTH.MFA_DISABLE", result)
    except BastionError as e:
        return error_response("AUTH.MFA_DISABLE", e.code, e.message)


@router.post("/mfa/validate")
async def mfa_validate(body: MfaValidateParams, request: Request,
                       db: AsyncSession = Depends(get_db)):
    """Complete MFA login: exchange mfa_token + TOTP code for a real JWT session."""
    try:
        user = await mfa_svc.validate_mfa(db, body.mfa_token, body.code)
        ip = get_client_ip(request, default=None)
        result = await auth_svc.create_login_session(db, user, ip=ip)
        result["user"] = UserOut.model_validate(result["user"]).model_dump()
        return success_response("AUTH.MFA_VALIDATE", result)
    except BastionError as e:
        return error_response("AUTH.MFA_VALIDATE", e.code, e.message)
