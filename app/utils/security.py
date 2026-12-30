import hashlib
import hmac
import secrets
from datetime import UTC, datetime, timedelta

from passlib.context import CryptContext

from config import get_settings
from utils import jwt_codec as jwt
from utils.jwt_codec import JWTError

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
settings = get_settings()


def hash_password(password: str) -> str:
    return pwd_context.hash(password)


def verify_password(plain: str, hashed: str) -> bool:
    return pwd_context.verify(plain, hashed)


def _get_signing_key():
    """Get the appropriate signing key for the configured algorithm."""
    from services.jwt_keys import get_signing_key
    return get_signing_key()


def _get_verification_key():
    """Get the appropriate verification key for the configured algorithm."""
    from services.jwt_keys import get_verification_key
    return get_verification_key()


def create_access_token(user_id: str, extra: dict | None = None,
                        token_type: str = "access",
                        expires_minutes: int | None = None) -> str:
    exp_minutes = expires_minutes or settings.access_token_expire_minutes
    payload = {
        "sub": user_id,
        "type": token_type,
        "exp": datetime.now(UTC).replace(tzinfo=None) + timedelta(minutes=exp_minutes),
        "iat": datetime.now(UTC).replace(tzinfo=None),
    }
    if extra:
        payload.update(extra)
    return jwt.encode(payload, _get_signing_key(), algorithm=settings.jwt_algorithm)


def create_refresh_token(user_id: str, expires_at: datetime | None = None) -> str:
    now = datetime.now(UTC).replace(tzinfo=None)
    exp = expires_at if expires_at else now + timedelta(days=settings.refresh_token_expire_days)
    payload = {
        "sub": user_id,
        "type": "refresh",
        "exp": exp,
        "iat": now,
        "jti": secrets.token_hex(16),
    }
    return jwt.encode(payload, _get_signing_key(), algorithm=settings.jwt_algorithm)


def decode_token(token: str, verify_exp: bool = True) -> dict | None:
    """Decode and verify a JWT signed with Bastionary's signing key.

    Returns the claim dict on success, or None if signature verification,
    algorithm, or (when ``verify_exp`` is True) expiry checks fail.

    ``verify_exp=False`` relaxes ONLY the exp claim. Signature verification is
    still mandatory — this exists for the OIDC RP-Initiated Logout case where
    a stale (expired) ``id_token_hint`` should still be honored to identify
    the subject, per the OIDC Session Management 1.0 spec.
    """
    try:
        # Generic verifier: the trust anchor is the signature (+ exp). Do NOT verify
        # the `aud` claim here — OIDC/M2M tokens carry an aud, and PyJWT rejects any
        # aud-bearing token when no audience is supplied, which previously made
        # userinfo/introspect reject every legitimately-issued OIDC token. Audience
        # checks, where required, are the consuming endpoint's responsibility.
        options = {"verify_exp": verify_exp, "verify_aud": False}
        return jwt.decode(
            token,
            _get_verification_key(),
            algorithms=[settings.jwt_algorithm],
            options=options,
        )
    except JWTError:
        pass
    if settings.jwt_algorithm == "RS256":
        return None
    # OIDC access and id tokens are always RS256 with the published RSA key,
    # whatever the first-party algorithm is. Only RS256 is allowed here, with
    # the RSA public key, so a token cannot pick its own algorithm.
    try:
        from services.jwt_keys import get_rsa_keys
        _, public_pem = get_rsa_keys()
        return jwt.decode(token, public_pem, algorithms=["RS256"], options=options)
    except JWTError:
        return None


def generate_api_key() -> tuple[str, str, str]:
    """Returns (full_key, prefix, hash)."""
    raw = secrets.token_hex(32)
    prefix = raw[:8]
    key_hash = hashlib.sha256(raw.encode()).hexdigest()
    return raw, prefix, key_hash


def verify_api_key(raw: str, key_hash: str) -> bool:
    computed = hashlib.sha256(raw.encode()).hexdigest()
    return hmac.compare_digest(computed, key_hash)


def generate_invite_token() -> tuple[str, str]:
    """Returns (raw_token, hash)."""
    raw = secrets.token_urlsafe(32)
    token_hash = hashlib.sha256(raw.encode()).hexdigest()
    return raw, token_hash


def hash_token(raw: str) -> str:
    return hashlib.sha256(raw.encode()).hexdigest()
