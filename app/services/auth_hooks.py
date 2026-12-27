"""Auth hooks — pre/post-login, pre/post-register webhooks.

Allows administrators to register custom webhook URLs that fire before or
after authentication events.  Hooks can optionally block the action (pre-*
hooks returning {"allow": false} cause the event to be rejected).

Mirrors Auth0 Actions and Cognito Lambda Triggers conceptually.
"""

import json
import logging
import uuid
from datetime import datetime, timezone

import httpx
from sqlalchemy import Column, String, Boolean, DateTime, Integer, Text, ForeignKey, select
from sqlalchemy.ext.asyncio import AsyncSession

from database import Base

logger = logging.getLogger("bastion.auth_hooks")


# ── DB Model ──────────────────────────────────────────────────────────────────

class AuthHook(Base):
    __tablename__ = "auth_hooks"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    name = Column(String(128), nullable=False)
    trigger = Column(String(64), nullable=False, index=True)  # pre_login, post_login, pre_register, post_register
    url = Column(String(1024), nullable=False)
    secret = Column(String(256), nullable=True)  # HMAC signing secret
    enabled = Column(Boolean, default=True)
    timeout_ms = Column(Integer, default=5000)
    order = Column(Integer, default=0)  # execution order
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc).replace(tzinfo=None))
    updated_at = Column(DateTime, default=lambda: datetime.now(timezone.utc).replace(tzinfo=None), onupdate=lambda: datetime.now(timezone.utc).replace(tzinfo=None))


VALID_TRIGGERS = {
    # Auth lifecycle
    "pre_login", "post_login",
    "pre_register", "post_register",
    "pre_logout", "post_logout",
    "pre_mfa", "post_mfa",
    # Token & credential events
    "pre_token_issue", "post_token_issue",
    "pre_password_change", "post_password_change",
    # MFA enrollment
    "pre_mfa_enroll", "post_mfa_enroll",
    # Email & social
    "pre_email_verify", "post_email_verify",
    "pre_social_login", "post_social_login",
    # API key events
    "pre_api_key_create", "post_api_key_create",
}


class HookSecret(Base):
    """Encrypted per-hook secrets — accessible as event.secrets in webhook payload."""
    __tablename__ = "hook_secrets"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    hook_id = Column(String(36), ForeignKey("auth_hooks.id", ondelete="CASCADE"), index=True)
    key = Column(String(128), nullable=False)   # secret name, e.g. "SLACK_WEBHOOK_URL"
    encrypted_value = Column(Text, nullable=False)  # Fernet-encrypted
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc).replace(tzinfo=None))


# Pre-built hook templates — instantiable via HOOK.TEMPLATE.CREATE
HOOK_TEMPLATES = [
    {
        "id": "block_country",
        "name": "Block Login by Country",
        "trigger": "pre_login",
        "description": "Deny logins from specific countries based on geo data in event.ip_country.",
        "sample_url": "https://your-server.com/hooks/block-country",
        "sample_payload": {"event": {"ip_country": "XX", "email": "user@example.com"}},
    },
    {
        "id": "require_mfa_after_days",
        "name": "Require MFA Re-enroll After N Days",
        "trigger": "pre_login",
        "description": "Force MFA if user last enrolled more than N days ago.",
        "sample_url": "https://your-server.com/hooks/mfa-expiry",
        "sample_payload": {"event": {"user_id": "u_123", "mfa_enrolled_at": "2025-01-01T00:00:00Z"}},
    },
    {
        "id": "sync_to_crm",
        "name": "Sync New User to CRM",
        "trigger": "post_register",
        "description": "POST new user data to your CRM on registration.",
        "sample_url": "https://your-crm.com/webhooks/new-user",
        "sample_payload": {"event": {"user_id": "u_123", "email": "new@example.com", "username": "newuser"}},
    },
    {
        "id": "slack_admin_alert",
        "name": "Slack Alert on Superadmin Login",
        "trigger": "post_login",
        "description": "Send a Slack message whenever a superadmin account logs in.",
        "sample_url": "https://hooks.slack.com/services/YOUR/SLACK/WEBHOOK",
        "sample_payload": {"event": {"user_id": "u_123", "role": "superadmin", "ip": "1.2.3.4"}},
    },
    {
        "id": "audit_password_change",
        "name": "External Audit on Password Change",
        "trigger": "post_password_change",
        "description": "Notify external SIEM/audit system whenever a password changes.",
        "sample_url": "https://your-siem.com/events",
        "sample_payload": {"event": {"user_id": "u_123", "email": "user@example.com", "changed_at": "2026-04-14T12:00:00Z"}},
    },
]


# ── CRUD ──────────────────────────────────────────────────────────────────────

async def create_hook(db: AsyncSession, name: str, trigger: str, url: str,
                      secret: str | None = None, timeout_ms: int = 5000,
                      order: int = 0) -> dict:
    """Register a new auth hook."""
    if trigger not in VALID_TRIGGERS:
        raise ValueError(f"Invalid trigger: {trigger}. Must be one of {VALID_TRIGGERS}")

    hook = AuthHook(
        name=name,
        trigger=trigger,
        url=url,
        secret=secret,
        timeout_ms=timeout_ms,
        order=order,
    )
    db.add(hook)
    await db.flush()
    await db.refresh(hook)
    return _hook_to_dict(hook)


async def list_hooks(db: AsyncSession, trigger: str | None = None) -> list[dict]:
    """List all hooks, optionally filtered by trigger."""
    q = select(AuthHook).order_by(AuthHook.order, AuthHook.created_at)
    if trigger:
        q = q.where(AuthHook.trigger == trigger)
    result = await db.execute(q)
    return [_hook_to_dict(h) for h in result.scalars().all()]


async def get_hook(db: AsyncSession, hook_id: str) -> dict | None:
    """Get a single hook by ID."""
    result = await db.execute(select(AuthHook).where(AuthHook.id == hook_id))
    hook = result.scalar_one_or_none()
    return _hook_to_dict(hook) if hook else None


async def update_hook(db: AsyncSession, hook_id: str, **kwargs) -> dict | None:
    """Update a hook's fields."""
    result = await db.execute(select(AuthHook).where(AuthHook.id == hook_id))
    hook = result.scalar_one_or_none()
    if not hook:
        return None

    allowed = {"name", "trigger", "url", "secret", "enabled", "timeout_ms", "order"}
    for key, value in kwargs.items():
        if key in allowed and value is not None:
            if key == "trigger" and value not in VALID_TRIGGERS:
                raise ValueError(f"Invalid trigger: {value}")
            setattr(hook, key, value)

    hook.updated_at = datetime.now(timezone.utc).replace(tzinfo=None)
    await db.flush()
    await db.refresh(hook)
    return _hook_to_dict(hook)


async def delete_hook(db: AsyncSession, hook_id: str) -> bool:
    """Delete a hook. Returns True if found and deleted."""
    result = await db.execute(select(AuthHook).where(AuthHook.id == hook_id))
    hook = result.scalar_one_or_none()
    if not hook:
        return False
    await db.delete(hook)
    await db.flush()
    return True


# ── Execution ─────────────────────────────────────────────────────────────────

async def execute_hooks(db: AsyncSession, trigger: str, payload: dict) -> dict:
    """Execute all enabled hooks for the given trigger.

    For pre_* triggers: if any hook returns {"allow": false}, the entire
    result is {"allow": False, "reason": "..."}.  Otherwise {"allow": True}.

    For post_* triggers: hooks are fire-and-forget (failures logged, not blocking).

    Returns {"allow": bool, "reason": str | None, "results": list[dict]}.
    """
    q = (
        select(AuthHook)
        .where(AuthHook.trigger == trigger, AuthHook.enabled == True)
        .order_by(AuthHook.order, AuthHook.created_at)
    )
    result = await db.execute(q)
    hooks = result.scalars().all()

    if not hooks:
        return {"allow": True, "reason": None, "results": []}

    is_pre = trigger.startswith("pre_")
    results = []

    for hook in hooks:
        hook_result = await _call_hook(hook, payload, db)
        results.append(hook_result)

        # For pre-hooks, check if the hook wants to block
        if is_pre and not hook_result.get("allow", True):
            return {
                "allow": False,
                "reason": hook_result.get("reason", f"Blocked by hook '{hook.name}'"),
                "results": results,
            }

    return {"allow": True, "reason": None, "results": results}


def _unreachable_allows() -> bool:
    """Whether a pre-hook that cannot give a decision (network error, non-2xx)
    lets the request through. Fails closed by default; an operator whose hook
    is down can set BASTION_AUTH_HOOKS_FAIL_OPEN=true to restore sign-in."""
    from config import get_settings
    return get_settings().auth_hooks_fail_open


async def _call_hook(hook: AuthHook, payload: dict, db: AsyncSession | None = None) -> dict:
    """Call a single webhook URL with the given payload."""
    import hmac
    import hashlib

    # Inject encrypted secrets into event payload if any are configured
    enriched = dict(payload)
    if db is not None:
        try:
            hook_secrets = await _load_hook_secrets(db, hook.id)
            if hook_secrets:
                enriched.setdefault("event", {})
                enriched["event"]["secrets"] = hook_secrets
        except Exception:
            pass

    headers = {"Content-Type": "application/json", "X-Bastion-Hook": hook.trigger}
    body = json.dumps(enriched, default=str)

    if hook.secret:
        sig = hmac.new(hook.secret.encode(), body.encode(), hashlib.sha256).hexdigest()
        headers["X-Bastion-Signature"] = f"sha256={sig}"

    timeout = hook.timeout_ms / 1000.0

    # SSRF guard: hook.url is admin-supplied and HOOK.TEST lets a sys.admin fire
    # it on demand, so an attacker-controlled URL could reach link-local/metadata
    # (169.254.169.254) or loopback. Validate before any outbound POST — same
    # guard webhook_service uses.
    # The connection is pinned to the address that passed validation (no DNS
    # rebinding window) and redirects are not followed. A hook whose URL is
    # refused denies: a blocked decision point must not turn into "allow".
    from utils.ssrf import pinned_async_client

    def _blocked(exc: Exception) -> dict:
        logger.warning("auth_hook_ssrf_blocked hook=%s url=%s error=%s", hook.name, hook.url, exc)
        return {
            "hook_id": hook.id,
            "hook_name": hook.name,
            "status_code": None,
            "allow": False,
            "reason": "Hook URL is not allowed",
            "success": False,
        }

    try:
        client_cm = pinned_async_client(hook.url, timeout=timeout, follow_redirects=False)
    except ValueError as exc:
        return _blocked(exc)

    try:
        async with client_cm as client:
            resp = await client.post(hook.url, content=body, headers=headers)
            try:
                data = resp.json()
            except Exception:
                data = {"status_code": resp.status_code, "body": resp.text[:500]}

            if not isinstance(data, dict):
                data = {}
            success = 200 <= resp.status_code < 300
            # A hook that answered 2xx allows unless it says {"allow": false}.
            # Any other status is a failed decision point: see _unreachable_allows.
            allow = data.get("allow", True) is not False if success else _unreachable_allows()
            return {
                "hook_id": hook.id,
                "hook_name": hook.name,
                "status_code": resp.status_code,
                "allow": allow,
                "reason": data.get("reason") if success or not allow else None,
                "success": success,
            }
    except Exception as exc:
        logger.warning("auth_hook_failed hook=%s trigger=%s error=%s", hook.name, hook.trigger, exc)
        return {
            "hook_id": hook.id,
            "hook_name": hook.name,
            "status_code": None,
            "allow": _unreachable_allows(),
            "reason": str(exc),
            "success": False,
        }


def _fernet():
    """Return a Fernet instance for encrypting/decrypting hook secrets."""
    from cryptography.fernet import Fernet
    from config import get_settings
    s = get_settings()
    key = getattr(s, "encryption_key", "") or ""
    if not key:
        # Derive a stable key from jwt_secret when no encryption_key is set
        import base64
        import hashlib
        raw = hashlib.sha256(s.jwt_secret.encode()).digest()
        key = base64.urlsafe_b64encode(raw).decode()
    return Fernet(key.encode() if isinstance(key, str) else key)


async def set_hook_secret(db: AsyncSession, hook_id: str, key: str, value: str) -> dict:
    """Create or update an encrypted secret for a hook."""
    fernet = _fernet()
    encrypted = fernet.encrypt(value.encode()).decode()

    result = await db.execute(
        select(HookSecret).where(HookSecret.hook_id == hook_id, HookSecret.key == key)
    )
    existing = result.scalar_one_or_none()
    if existing:
        existing.encrypted_value = encrypted
    else:
        db.add(HookSecret(hook_id=hook_id, key=key, encrypted_value=encrypted))
    await db.flush()
    return {"hook_id": hook_id, "key": key, "set": True}


async def list_hook_secrets(db: AsyncSession, hook_id: str) -> list[dict]:
    """List secret keys for a hook (values never returned)."""
    result = await db.execute(select(HookSecret).where(HookSecret.hook_id == hook_id))
    return [{"hook_id": s.hook_id, "key": s.key, "created_at": s.created_at.isoformat()} for s in result.scalars().all()]


async def delete_hook_secret(db: AsyncSession, hook_id: str, key: str) -> bool:
    """Delete a named secret from a hook."""
    result = await db.execute(
        select(HookSecret).where(HookSecret.hook_id == hook_id, HookSecret.key == key)
    )
    secret = result.scalar_one_or_none()
    if not secret:
        return False
    await db.delete(secret)
    await db.flush()
    return True


async def _load_hook_secrets(db: AsyncSession, hook_id: str) -> dict:
    """Load and decrypt all secrets for a hook — injected into webhook payload."""
    result = await db.execute(select(HookSecret).where(HookSecret.hook_id == hook_id))
    fernet = _fernet()
    secrets_dict = {}
    for s in result.scalars().all():
        try:
            secrets_dict[s.key] = fernet.decrypt(s.encrypted_value.encode()).decode()
        except Exception:
            secrets_dict[s.key] = "[DECRYPT_ERROR]"
    return secrets_dict


async def test_hook(db: AsyncSession, hook_id: str, payload: dict,
                    trigger: str | None = None) -> dict | None:
    """Fire a single hook by id with a test payload.

    Loads the hook ORM row (so encrypted secrets are injected via _call_hook),
    optionally overrides its trigger header for the test call, and returns the
    per-hook result dict.  Returns None when the hook id is unknown.
    """
    result = await db.execute(select(AuthHook).where(AuthHook.id == hook_id))
    hook = result.scalar_one_or_none()
    if not hook:
        return None
    if trigger and trigger != hook.trigger:
        # Detach so the test-only trigger override is never persisted.
        db.expunge(hook)
        hook.trigger = trigger
    return await _call_hook(hook, payload, db=db)


def get_hook_templates() -> list[dict]:
    """Return all available hook templates."""
    return HOOK_TEMPLATES


def _hook_to_dict(hook: AuthHook) -> dict:
    return {
        "id": hook.id,
        "name": hook.name,
        "trigger": hook.trigger,
        "url": hook.url,
        "secret": "***" if hook.secret else None,
        "enabled": hook.enabled,
        "timeout_ms": hook.timeout_ms,
        "order": hook.order,
        "created_at": hook.created_at.isoformat() if hook.created_at else None,
        "updated_at": hook.updated_at.isoformat() if hook.updated_at else None,
    }
