"""Machine-to-Machine (M2M) Token Framework.

Issues short-lived JWTs for service-to-service communication.
- Tokens carry `azp` (authorized party), `scope`, and `sub` (service identity).
- All M2M tokens can be introspected and revoked.
- M2M clients are stored in DB alongside APP records (reuses App model).
- Scope enforcement: caller must present a token with the required scope.
"""

import logging
import uuid
from datetime import UTC, datetime

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

logger = logging.getLogger("bastion.m2m")

# Revoked M2M JTIs (in-memory; move to DB/Redis for multi-instance prod)
_REVOKED_JTIS: set[str] = set()


def _now() -> datetime:
    return datetime.now(UTC).replace(tzinfo=None)


def _utc_now_ts() -> float:
    return datetime.now(UTC).timestamp()


async def issue_m2m_token(
    db: AsyncSession,
    *,
    client_id: str,
    client_secret: str,
    scopes: list[str],
    audience: str | None = None,
    ttl_seconds: int = 3600,
) -> dict:
    """Validate client credentials and issue a signed M2M JWT.

    Returns {"access_token": "...", "token_type": "Bearer", "expires_in": N,
             "scope": "...", "jti": "..."}
    """
    from models.app import App
    from utils.security import verify_password as verify_secret

    stmt = select(App).where(App.identifier == client_id)
    result = await db.execute(stmt)
    app = result.scalar_one_or_none()

    if not app:
        from utils.errors import AuthenticationError
        raise AuthenticationError("Invalid client credentials")

    # Verify secret — stored as bcrypt hash in app.api_key_hash
    if not app.api_key_hash or not verify_secret(client_secret, app.api_key_hash):
        from utils.errors import AuthenticationError
        raise AuthenticationError("Invalid client credentials")

    jti = str(uuid.uuid4())
    now_ts = int(_utc_now_ts())
    exp_ts = now_ts + ttl_seconds
    scope_str = " ".join(scopes)

    from config import get_settings
    s = get_settings()

    claims = {
        "iss": getattr(s, "issuer_url", None) or s.app_url,
        "sub": client_id,
        "azp": client_id,
        "aud": audience or client_id,
        "iat": now_ts,
        "nbf": now_ts,
        "exp": exp_ts,
        "jti": jti,
        "scope": scope_str,
        "token_type": "m2m",
        "client_name": app.name,
    }

    from utils import jwt_codec as jose_jwt

    from services.jwt_keys import get_signing_key

    token = jose_jwt.encode(claims, get_signing_key(), algorithm=s.jwt_algorithm)

    logger.info("m2m.token_issued client_id=%s scopes=%s jti=%s", client_id, scope_str, jti)

    return {
        "access_token": token,
        "token_type": "Bearer",
        "expires_in": ttl_seconds,
        "scope": scope_str,
        "jti": jti,
    }


def introspect_m2m_token(token: str) -> dict:
    """Introspect an M2M token. Returns active=True/False plus claims."""
    from utils import jwt_codec as jose_jwt
    from utils.jwt_codec import JWTError

    from config import get_settings
    from services.jwt_keys import get_verification_key

    s = get_settings()
    try:
        claims = jose_jwt.decode(
            token,
            get_verification_key(),
            algorithms=[s.jwt_algorithm],
            options={"verify_aud": False},
        )
    except JWTError as exc:
        logger.info("m2m.introspect_rejected reason=%s", type(exc).__name__)
        return {"active": False, "error": "invalid_token"}

    jti = claims.get("jti", "")
    if jti in _REVOKED_JTIS:
        return {"active": False, "error": "token_revoked"}

    if claims.get("token_type") != "m2m":
        return {"active": False, "error": "not_m2m_token"}

    return {
        "active": True,
        "sub": claims.get("sub"),
        "azp": claims.get("azp"),
        "scope": claims.get("scope"),
        "exp": claims.get("exp"),
        "iat": claims.get("iat"),
        "jti": jti,
        "client_name": claims.get("client_name"),
    }


def revoke_m2m_token(jti: str) -> bool:
    """Revoke an M2M token by JTI."""
    _REVOKED_JTIS.add(jti)
    logger.info("m2m.token_revoked jti=%s", jti)
    return True


def check_scope(token_claims: dict, required_scope: str) -> bool:
    """Return True if token_claims contains the required scope."""
    scopes = token_claims.get("scope", "").split()
    return required_scope in scopes or "admin" in scopes
