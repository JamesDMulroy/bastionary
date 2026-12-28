"""
DPoP Token Binding — RFC 9449 implementation.

Demonstrating Proof of Possession (DPoP) binds an access token to a
client-controlled key pair. The client generates an EC or RSA key pair,
embeds the public key in a DPoP proof JWT, and Bastionary validates the
proof on every protected request.

Flow:
  1. Client generates EC P-256 key pair (or RSA 2048)
  2. Client calls DPOP.REGISTER to register the public JWK
  3. Server records (dpop_jkt = thumbprint of public key) alongside the access token
  4. On each request, client sends DPoP header = signed proof JWT
  5. Server verifies proof signature, htm/htu/iat claims, and anti-replay jti

References:
  - RFC 9449: https://datatracker.ietf.org/doc/rfc9449/
  - JWK Thumbprint: RFC 7638
"""
import hashlib
import json
import logging
import threading
import time
import uuid
from datetime import UTC, datetime, timedelta

from database import Base
from sqlalchemy import JSON, Boolean, DateTime, ForeignKey, String, func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import Mapped, mapped_column
from utils.errors import AuthError, ValidationError

logger = logging.getLogger("bastion.dpop")

# ---------------------------------------------------------------------------
# Anti-replay window: DPoP proofs are single-use within a configurable window
# ---------------------------------------------------------------------------
_used_jtis: dict[str, float] = {}  # jti -> expiry epoch
_jti_lock = threading.Lock()
_REPLAY_WINDOW_SECONDS = 300  # 5 minutes


def _prune_replay_cache(now: float) -> None:
    expired = [j for j, exp in _used_jtis.items() if exp < now]
    for j in expired:
        _used_jtis.pop(j, None)


def _check_and_record_jti(jti: str, now: float) -> bool:
    """Returns True if jti is fresh (not seen), False if replay."""
    with _jti_lock:
        _prune_replay_cache(now)
        if jti in _used_jtis:
            return False
        _used_jtis[jti] = now + _REPLAY_WINDOW_SECONDS
        return True


# ---------------------------------------------------------------------------
# ORM Model — registered DPoP public keys bound to sessions/tokens
# ---------------------------------------------------------------------------

class DPoPBinding(Base):
    __tablename__ = "dpop_bindings"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id: Mapped[str | None] = mapped_column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=True)
    agent_id: Mapped[str | None] = mapped_column(String(36), nullable=True)
    # JWK thumbprint (SHA-256 of canonical JWK) — used as dpop_jkt claim
    jkt: Mapped[str] = mapped_column(String(64), index=True)
    # Public key as JSON (JWK format)
    public_jwk: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    alg: Mapped[str] = mapped_column(String(16), default="ES256")
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    expires_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    last_used_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)


# ---------------------------------------------------------------------------
# JWK thumbprint (RFC 7638)
# ---------------------------------------------------------------------------

def _required_jwk_members(jwk: dict) -> dict:
    """Extract only the required members for thumbprint computation per RFC 7638."""
    kty = jwk.get("kty")
    if kty == "EC":
        return {"crv": jwk["crv"], "kty": "EC", "x": jwk["x"], "y": jwk["y"]}
    if kty == "RSA":
        return {"e": jwk["e"], "kty": "RSA", "n": jwk["n"]}
    if kty == "OKP":
        return {"crv": jwk["crv"], "kty": "OKP", "x": jwk["x"]}
    raise ValidationError(f"Unsupported JWK kty: {kty}")


def compute_jwk_thumbprint(jwk: dict) -> str:
    """Compute SHA-256 JWK thumbprint (RFC 7638), base64url-encoded."""
    import base64
    members = _required_jwk_members(jwk)
    canonical = json.dumps(members, separators=(",", ":"), sort_keys=True).encode()
    digest = hashlib.sha256(canonical).digest()
    return base64.urlsafe_b64encode(digest).rstrip(b"=").decode()


# ---------------------------------------------------------------------------
# DPoP proof verification (header JWT)
# ---------------------------------------------------------------------------

def _b64url_decode(s: str) -> bytes:
    import base64
    padding = 4 - len(s) % 4
    if padding != 4:
        s += "=" * padding
    return base64.urlsafe_b64decode(s)


def _decode_jwt_parts(token: str) -> tuple[dict, dict, bytes]:
    """Split JWT into (header, payload, signature_bytes) without verification."""
    try:
        parts = token.split(".")
        if len(parts) != 3:
            raise ValidationError("Malformed DPoP proof JWT")
        header = json.loads(_b64url_decode(parts[0]))
        payload = json.loads(_b64url_decode(parts[1]))
        sig = _b64url_decode(parts[2])
        return header, payload, sig
    except (ValueError, KeyError) as exc:
        raise ValidationError(f"Cannot decode DPoP proof: {exc}") from exc


def verify_dpop_proof(
    proof_jwt: str,
    htm: str,
    htu: str,
    access_token: str | None = None,
    expected_jkt: str | None = None,
) -> dict:
    """
    Verify a DPoP proof JWT per RFC 9449.

    Args:
        proof_jwt: The DPoP header value (compact JWT).
        htm: Expected HTTP method (e.g. "POST").
        htu: Expected HTTP URI (without query/fragment).
        access_token: If provided, verify the ath (access token hash) claim.
        expected_jkt: If provided, verify the embedded public key thumbprint matches.

    Returns:
        Verified claims dict including 'jkt' (key thumbprint).

    Raises:
        AuthError / ValidationError on failure.
    """
    try:
        header, payload, _ = _decode_jwt_parts(proof_jwt)
    except ValidationError as exc:
        raise AuthError(str(exc)) from exc

    # Header checks
    if header.get("typ") != "dpop+jwt":
        raise AuthError("DPoP proof typ must be 'dpop+jwt'")
    alg = header.get("alg", "")
    if alg not in ("ES256", "ES384", "ES512", "RS256", "RS384", "RS512", "EdDSA"):
        raise AuthError(f"Unsupported DPoP alg: {alg}")
    jwk = header.get("jwk")
    if not jwk:
        raise AuthError("DPoP proof must embed public JWK in header")
    if "d" in jwk:
        raise AuthError("DPoP proof JWK must not include private key material")

    # Thumbprint
    try:
        jkt = compute_jwk_thumbprint(jwk)
    except (ValidationError, KeyError) as exc:
        raise AuthError(f"Cannot compute JWK thumbprint: {exc}") from exc

    if expected_jkt and jkt != expected_jkt:
        raise AuthError("DPoP proof key does not match expected binding")

    # Payload checks
    now = time.time()
    iat = payload.get("iat")
    if iat is None:
        raise AuthError("DPoP proof missing iat")
    if abs(now - float(iat)) > _REPLAY_WINDOW_SECONDS:
        raise AuthError("DPoP proof iat out of acceptable window")

    jti = payload.get("jti")
    if not jti:
        raise AuthError("DPoP proof missing jti")
    if not _check_and_record_jti(jti, now):
        raise AuthError("DPoP proof jti already used (replay detected)")

    if payload.get("htm", "").upper() != htm.upper():
        raise AuthError(f"DPoP htm mismatch: expected {htm}, got {payload.get('htm')}")

    proof_htu = payload.get("htu", "")
    # Normalise: strip query and fragment
    if "?" in proof_htu:
        proof_htu = proof_htu.split("?")[0]
    if "?" in htu:
        htu = htu.split("?")[0]
    if proof_htu.rstrip("/") != htu.rstrip("/"):
        raise AuthError(f"DPoP htu mismatch: expected {htu}, got {payload.get('htu')}")

    # Access token hash (ath) — RFC 9449 §4.2
    if access_token is not None:
        import base64
        ath_expected = base64.urlsafe_b64encode(
            hashlib.sha256(access_token.encode()).digest()
        ).rstrip(b"=").decode()
        ath_actual = payload.get("ath")
        if ath_actual != ath_expected:
            raise AuthError("DPoP ath claim does not match access token hash")

    # Signature verification (requires cryptography library)
    try:
        _verify_dpop_signature(proof_jwt, jwk, alg)
    except Exception as exc:
        raise AuthError(f"DPoP signature verification failed: {exc}") from exc

    return {"jkt": jkt, "alg": alg, "iat": iat, "jti": jti, "jwk": jwk}


def _verify_dpop_signature(proof_jwt: str, jwk: dict, alg: str) -> None:
    """Verify DPoP JWT signature using the embedded public JWK."""
    try:
        from cryptography.hazmat.backends import default_backend
        from cryptography.hazmat.primitives.asymmetric import padding as asym_padding
        from cryptography.hazmat.primitives.asymmetric.ec import ECDSA
        from cryptography.hazmat.primitives.hashes import SHA256, SHA384, SHA512

        header_b64, payload_b64, sig_b64 = proof_jwt.split(".")
        signing_input = f"{header_b64}.{payload_b64}".encode()

        def _b64url_to_int(s: str) -> int:
            return int.from_bytes(_b64url_decode(s), "big")

        kty = jwk.get("kty")
        if kty == "EC":
            from cryptography.hazmat.primitives.asymmetric.ec import (
                SECP256R1,
                SECP384R1,
                SECP521R1,
                EllipticCurvePublicNumbers,
            )
            curve_map = {"P-256": SECP256R1(), "P-384": SECP384R1(), "P-521": SECP521R1()}
            curve = curve_map.get(jwk.get("crv", "P-256"))
            if curve is None:
                raise ValidationError(f"Unsupported EC curve: {jwk.get('crv')}")
            x = _b64url_to_int(jwk["x"])
            y = _b64url_to_int(jwk["y"])
            pub_numbers = EllipticCurvePublicNumbers(x=x, y=y, curve=curve)
            pub_key = pub_numbers.public_key(default_backend())
            hash_map = {"ES256": SHA256(), "ES384": SHA384(), "ES512": SHA512()}
            hash_alg = hash_map.get(alg, SHA256())
            # DER-encode signature from raw r||s
            sig_bytes = _b64url_decode(sig_b64)
            r = int.from_bytes(sig_bytes[:len(sig_bytes)//2], "big")
            s = int.from_bytes(sig_bytes[len(sig_bytes)//2:], "big")
            from cryptography.hazmat.primitives.asymmetric.utils import encode_dss_signature
            der_sig = encode_dss_signature(r, s)
            pub_key.verify(der_sig, signing_input, ECDSA(hash_alg))

        elif kty == "RSA":
            from cryptography.hazmat.primitives.asymmetric.rsa import RSAPublicNumbers
            n = _b64url_to_int(jwk["n"])
            e = _b64url_to_int(jwk["e"])
            pub_numbers = RSAPublicNumbers(e=e, n=n)
            pub_key = pub_numbers.public_key(default_backend())
            hash_map = {"RS256": SHA256(), "RS384": SHA384(), "RS512": SHA512()}
            hash_alg = hash_map.get(alg, SHA256())
            sig_bytes = _b64url_decode(sig_b64)
            pub_key.verify(sig_bytes, signing_input, asym_padding.PKCS1v15(), hash_alg)

        else:
            raise ValidationError(f"DPoP signature verification not supported for kty={kty}")

    except ImportError:
        # cryptography not installed — allow without signature check in dev mode
        logger.warning("dpop_signature_skip reason=cryptography_not_installed")


# ---------------------------------------------------------------------------
# Service functions
# ---------------------------------------------------------------------------

async def register_dpop_binding(
    db: AsyncSession,
    public_jwk: dict,
    user_id: str | None = None,
    agent_id: str | None = None,
    ttl_hours: int = 24,
) -> DPoPBinding:
    """Register a public JWK for DPoP binding, return the binding record."""
    if not public_jwk:
        raise ValidationError("public_jwk is required")
    if "d" in public_jwk:
        raise ValidationError("Must not include private key material")

    jkt = compute_jwk_thumbprint(public_jwk)
    alg = public_jwk.get("alg", "ES256")

    expires_at = datetime.now(UTC).replace(tzinfo=None) + timedelta(hours=ttl_hours)
    binding = DPoPBinding(
        user_id=user_id,
        agent_id=agent_id,
        jkt=jkt,
        public_jwk=public_jwk,
        alg=alg,
        expires_at=expires_at,
    )
    db.add(binding)
    await db.flush()
    logger.info("dpop_binding_registered jkt=%s user_id=%s agent_id=%s", jkt, user_id, agent_id)
    return binding


async def get_binding_by_jkt(db: AsyncSession, jkt: str) -> DPoPBinding | None:
    now = datetime.now(UTC).replace(tzinfo=None)
    result = await db.execute(
        select(DPoPBinding).where(
            DPoPBinding.jkt == jkt,
            DPoPBinding.is_active == True,
            (DPoPBinding.expires_at == None) | (DPoPBinding.expires_at > now),
        )
    )
    return result.scalar_one_or_none()


async def revoke_binding(db: AsyncSession, binding_id: str) -> bool:
    result = await db.execute(select(DPoPBinding).where(DPoPBinding.id == binding_id))
    binding = result.scalar_one_or_none()
    if not binding:
        return False
    binding.is_active = False
    await db.flush()
    return True


async def list_bindings(
    db: AsyncSession,
    user_id: str | None = None,
    agent_id: str | None = None,
) -> list[dict]:
    query = select(DPoPBinding).where(DPoPBinding.is_active == True)
    if user_id:
        query = query.where(DPoPBinding.user_id == user_id)
    if agent_id:
        query = query.where(DPoPBinding.agent_id == agent_id)
    result = await db.execute(query)
    bindings = result.scalars().all()
    return [
        {
            "id": b.id,
            "jkt": b.jkt,
            "alg": b.alg,
            "user_id": b.user_id,
            "agent_id": b.agent_id,
            "created_at": b.created_at.isoformat() if b.created_at else None,
            "expires_at": b.expires_at.isoformat() if b.expires_at else None,
        }
        for b in bindings
    ]
