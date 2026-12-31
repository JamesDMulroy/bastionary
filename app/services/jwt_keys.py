"""RSA/ES256/EdDSA JWT key management — asymmetric signing for production use.

Generates and caches keypairs on first use.  When BASTION_JWT_ALGORITHM is set
to RS256/RS384/RS512 (RSA), ES256/ES384/ES512 (EC P-256/P-384/P-521), or
EdDSA (Ed25519), all tokens are signed with the private key and verifiable via
the JWKS endpoint.  Falls back to HS256 if configured.

Key storage: private key PEMs are written to files beside bastion.db.
  app/jwt_private.pem    — RSA key (RS256)
  app/jwt_ec.pem         — EC key (ES256)
  app/jwt_ed25519.pem    — Ed25519 key (EdDSA)
"""

import base64
import hashlib
import logging
import os
from datetime import UTC
from functools import lru_cache
from pathlib import Path

from config import get_settings

logger = logging.getLogger("bastion.jwt_keys")

_APP_DIR = Path(os.path.dirname(os.path.abspath(__file__))).parent
_PRIVATE_KEY_PATH = _APP_DIR / "jwt_private.pem"
_EC_KEY_PATH = _APP_DIR / "jwt_ec.pem"
_ED25519_KEY_PATH = _APP_DIR / "jwt_ed25519.pem"


def _create_key_file(path: Path, private_pem: bytes) -> bytes:
    """Create a new private-key file owner-only (0600), race-safe.

    Several workers can start at once with no key on disk.  O_EXCL lets only
    one create the file; a loser reads and uses the winner's key so every
    worker signs with the same key.
    """
    try:
        fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    except FileExistsError:
        return _read_key_file(path)
    with os.fdopen(fd, "wb") as fh:
        fh.write(private_pem)
    return private_pem


def _read_key_file(path: Path) -> bytes:
    """Read a key written by another worker, waiting briefly for its write."""
    import time

    for _ in range(50):
        data = path.read_bytes()
        if b"END" in data:
            return data
        time.sleep(0.02)
    raise RuntimeError(f"key file {path} is incomplete")


def _replace_key_file(path: Path, private_pem: bytes) -> None:
    """Atomically replace a key file with a new owner-only (0600) one."""
    tmp = path.with_name(f".{path.name}.{os.getpid()}.tmp")
    fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "wb") as fh:
        fh.write(private_pem)
    os.replace(tmp, path)


def _public_from_private(private_pem: bytes) -> tuple[bytes, bytes]:
    from cryptography.hazmat.primitives import serialization
    from cryptography.hazmat.primitives.serialization import load_pem_private_key
    public_pem = load_pem_private_key(private_pem, password=None).public_key().public_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PublicFormat.SubjectPublicKeyInfo,
    )
    return private_pem, public_pem


# ── RSA ─────────────────────────────────────────────────────────────────────

def _generate_rsa_keypair() -> tuple[bytes, bytes]:
    """Generate a 2048-bit RSA keypair. Returns (private_pem, public_pem)."""
    from cryptography.hazmat.primitives import serialization
    from cryptography.hazmat.primitives.asymmetric import rsa

    private_key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    private_pem = private_key.private_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PrivateFormat.PKCS8,
        encryption_algorithm=serialization.NoEncryption(),
    )
    public_pem = private_key.public_key().public_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PublicFormat.SubjectPublicKeyInfo,
    )
    return private_pem, public_pem


@lru_cache(maxsize=1)
def get_rsa_keys() -> tuple[bytes, bytes]:
    """Load or generate RSA keys. Returns (private_pem, public_pem).

    Keys are persisted to disk so they survive restarts.
    """
    if _PRIVATE_KEY_PATH.exists():
        private_pem = _PRIVATE_KEY_PATH.read_bytes()
        # Derive public key from private
        from cryptography.hazmat.primitives import serialization
        from cryptography.hazmat.primitives.serialization import load_pem_private_key
        private_key = load_pem_private_key(private_pem, password=None)
        public_pem = private_key.public_key().public_bytes(
            encoding=serialization.Encoding.PEM,
            format=serialization.PublicFormat.SubjectPublicKeyInfo,
        )
        logger.info("loaded RSA keypair from %s", _PRIVATE_KEY_PATH)
        return private_pem, public_pem

    logger.info("generating new RSA keypair at %s", _PRIVATE_KEY_PATH)
    private_pem, public_pem = _generate_rsa_keypair()
    stored = _create_key_file(_PRIVATE_KEY_PATH, private_pem)
    if stored != private_pem:  # another worker won the race
        return _public_from_private(stored)
    return private_pem, public_pem


# ── EC (P-256 / ES256) ───────────────────────────────────────────────────────

def _generate_ec_keypair() -> tuple[bytes, bytes]:
    """Generate P-256 EC keypair. Returns (private_pem, public_pem)."""
    from cryptography.hazmat.primitives import serialization
    from cryptography.hazmat.primitives.asymmetric import ec

    private_key = ec.generate_private_key(ec.SECP256R1())
    private_pem = private_key.private_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PrivateFormat.PKCS8,
        encryption_algorithm=serialization.NoEncryption(),
    )
    public_pem = private_key.public_key().public_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PublicFormat.SubjectPublicKeyInfo,
    )
    return private_pem, public_pem


@lru_cache(maxsize=1)
def get_ec_keys() -> tuple[bytes, bytes]:
    """Load or generate EC P-256 keys. Returns (private_pem, public_pem)."""
    if _EC_KEY_PATH.exists():
        private_pem = _EC_KEY_PATH.read_bytes()
        from cryptography.hazmat.primitives import serialization
        from cryptography.hazmat.primitives.serialization import load_pem_private_key
        private_key = load_pem_private_key(private_pem, password=None)
        public_pem = private_key.public_key().public_bytes(
            encoding=serialization.Encoding.PEM,
            format=serialization.PublicFormat.SubjectPublicKeyInfo,
        )
        logger.info("loaded EC keypair from %s", _EC_KEY_PATH)
        return private_pem, public_pem

    logger.info("generating new EC keypair at %s", _EC_KEY_PATH)
    private_pem, public_pem = _generate_ec_keypair()
    stored = _create_key_file(_EC_KEY_PATH, private_pem)
    if stored != private_pem:  # another worker won the race
        return _public_from_private(stored)
    return private_pem, public_pem


# ── Ed25519 (EdDSA) ──────────────────────────────────────────────────────────

def _generate_ed25519_keypair() -> tuple[bytes, bytes]:
    """Generate Ed25519 keypair. Returns (private_pem, public_pem)."""
    from cryptography.hazmat.primitives import serialization
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

    private_key = Ed25519PrivateKey.generate()
    private_pem = private_key.private_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PrivateFormat.PKCS8,
        encryption_algorithm=serialization.NoEncryption(),
    )
    public_pem = private_key.public_key().public_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PublicFormat.SubjectPublicKeyInfo,
    )
    return private_pem, public_pem


@lru_cache(maxsize=1)
def get_ed25519_keys() -> tuple[bytes, bytes]:
    """Load or generate Ed25519 keys. Returns (private_pem, public_pem)."""
    if _ED25519_KEY_PATH.exists():
        private_pem = _ED25519_KEY_PATH.read_bytes()
        from cryptography.hazmat.primitives import serialization
        from cryptography.hazmat.primitives.serialization import load_pem_private_key
        private_key = load_pem_private_key(private_pem, password=None)
        public_pem = private_key.public_key().public_bytes(
            encoding=serialization.Encoding.PEM,
            format=serialization.PublicFormat.SubjectPublicKeyInfo,
        )
        logger.info("loaded Ed25519 keypair from %s", _ED25519_KEY_PATH)
        return private_pem, public_pem

    logger.info("generating new Ed25519 keypair at %s", _ED25519_KEY_PATH)
    private_pem, public_pem = _generate_ed25519_keypair()
    stored = _create_key_file(_ED25519_KEY_PATH, private_pem)
    if stored != private_pem:  # another worker won the race
        return _public_from_private(stored)
    return private_pem, public_pem


# ── Generic signing/verification key resolution ──────────────────────────────

def get_signing_key() -> str | bytes:
    """Return the key used for JWT signing based on configured algorithm."""
    s = get_settings()
    if s.jwt_algorithm in ("RS256", "RS384", "RS512"):
        private_pem, _ = get_rsa_keys()
        return private_pem
    if s.jwt_algorithm in ("ES256", "ES384", "ES512"):
        private_pem, _ = get_ec_keys()
        return private_pem
    if s.jwt_algorithm == "EdDSA":
        private_pem, _ = get_ed25519_keys()
        return private_pem
    return s.jwt_secret


def get_verification_key() -> str | bytes:
    """Return the key used for JWT verification based on configured algorithm."""
    s = get_settings()
    if s.jwt_algorithm in ("RS256", "RS384", "RS512"):
        _, public_pem = get_rsa_keys()
        return public_pem
    if s.jwt_algorithm in ("ES256", "ES384", "ES512"):
        _, public_pem = get_ec_keys()
        return public_pem
    if s.jwt_algorithm == "EdDSA":
        _, public_pem = get_ed25519_keys()
        return public_pem
    return s.jwt_secret


def rotate_signing_key(reason: str | None = None) -> dict:
    """Rotate the JWT signing keypair.

    Atomically replaces the private key with a fresh one (0600, no copy of
    the old key is kept) and clears the module cache so future signing picks
    it up. Tokens signed with the old key stop verifying: users sign in again.

    Returns a dict with the new kid.
    """
    import hashlib

    s = get_settings()
    alg = s.jwt_algorithm

    if alg in ("ES256", "ES384", "ES512"):
        key_path = _EC_KEY_PATH
        gen_fn = _generate_ec_keypair
        cache_fn = get_ec_keys
    elif alg == "EdDSA":
        key_path = _ED25519_KEY_PATH
        gen_fn = _generate_ed25519_keypair
        cache_fn = get_ed25519_keys
    else:
        key_path = _PRIVATE_KEY_PATH
        gen_fn = _generate_rsa_keypair
        cache_fn = get_rsa_keys

    # No archived copy of the old key: a retired signing key is destroyed.
    private_pem, public_pem = gen_fn()
    _replace_key_file(key_path, private_pem)
    cache_fn.cache_clear()

    kid = hashlib.sha256(public_pem).hexdigest()[:8]
    logger.info("jwt_signing_key_rotated new_kid=%s reason=%s", kid, reason)

    return {
        "kid": kid,
        "algorithm": alg,
        "rotated_at": _now_iso(),
        "reason": reason,
    }


def _now_iso() -> str:
    from datetime import datetime
    return datetime.now(UTC).replace(tzinfo=None).isoformat()


def _b64url(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode()


def _int_to_b64url(n: int, length: int | None = None) -> str:
    byte_len = length or ((n.bit_length() + 7) // 8)
    raw = n.to_bytes(byte_len, byteorder="big")
    return _b64url(raw)


def _ec_jwk(public_pem: bytes, alg: str) -> dict:
    from cryptography.hazmat.primitives.asymmetric.ec import SECP256R1, SECP384R1, SECP521R1
    from cryptography.hazmat.primitives.serialization import load_pem_public_key

    public_key = load_pem_public_key(public_pem)
    numbers = public_key.public_numbers()
    curve = public_key.curve
    crv_map = {SECP256R1: "P-256", SECP384R1: "P-384", SECP521R1: "P-521"}
    crv = crv_map.get(type(curve), "P-256")
    coord_len = {SECP256R1: 32, SECP384R1: 48, SECP521R1: 66}.get(type(curve), 32)
    kid = hashlib.sha256(public_pem).hexdigest()[:8]
    return {
        "kty": "EC",
        "kid": kid,
        "use": "sig",
        "alg": alg,
        "crv": crv,
        "x": _b64url(numbers.x.to_bytes(coord_len, "big")),
        "y": _b64url(numbers.y.to_bytes(coord_len, "big")),
    }


def _ed25519_jwk(public_pem: bytes) -> dict:
    from cryptography.hazmat.primitives.serialization import load_pem_public_key
    public_key = load_pem_public_key(public_pem)
    # Ed25519 raw public key is 32 bytes
    raw = public_key.public_bytes_raw()
    kid = hashlib.sha256(public_pem).hexdigest()[:8]
    return {
        "kty": "OKP",
        "kid": kid,
        "use": "sig",
        "alg": "EdDSA",
        "crv": "Ed25519",
        "x": _b64url(raw),
    }


def _rsa_jwk(alg: str = "RS256") -> dict:
    """RSA public key as a JWK (use=sig). kid is the sha256 prefix of the public PEM."""
    from cryptography.hazmat.primitives.serialization import load_pem_public_key
    _, public_pem = get_rsa_keys()
    pk = load_pem_public_key(public_pem)
    numbers = pk.public_numbers()
    return {
        "kty": "RSA",
        "kid": hashlib.sha256(public_pem).hexdigest()[:8],
        "use": "sig",
        "alg": alg,
        "n": _int_to_b64url(numbers.n),
        "e": _int_to_b64url(numbers.e, 3),
    }


def sign_id_token(claims: dict) -> str:
    """Sign an OIDC id_token with RS256 (asymmetric) so relying parties can verify
    it via the JWKS endpoint without a shared secret. The ``kid`` header matches the
    RSA JWK published in JWKS. id_tokens are ALWAYS RS256 regardless of
    BASTION_JWT_ALGORITHM (which only governs Bastionary's own access tokens) —
    OIDC RPs cannot verify an HS256 id_token, so a symmetric default must not leak
    into the id_token path. (NXT-36 F7)
    """
    from utils import jwt_codec as jwt
    private_pem, public_pem = get_rsa_keys()
    kid = hashlib.sha256(public_pem).hexdigest()[:8]
    return jwt.encode(claims, private_pem.decode(), algorithm="RS256", headers={"kid": kid})


def get_jwks_document() -> dict:
    """Return the JWKS document.

    Always includes the RSA public key (id_tokens are always RS256-signed — NXT-36 F7),
    plus the primary BASTION_JWT_ALGORITHM key and the EC/Ed25519 keys when present, so
    clients can verify any token Bastionary issues. No symmetric (oct) key is published —
    a shared HS256 secret is not verifiable by a relying party and must never be exposed.
    """
    s = get_settings()
    keys: list[dict] = []

    # Primary key first
    alg = s.jwt_algorithm

    if alg in ("RS256", "RS384", "RS512"):
        keys.append(_rsa_jwk(alg))
    elif alg in ("ES256", "ES384", "ES512"):
        _, public_pem = get_ec_keys()
        keys.append(_ec_jwk(public_pem, alg))
    elif alg == "EdDSA":
        _, public_pem = get_ed25519_keys()
        keys.append(_ed25519_jwk(public_pem))
    # HS256 (or any symmetric default): no primary key published — the RSA id_token
    # key appended below is the verifiable key external RPs need.

    # Always include the RSA public key so OIDC id_tokens (RS256) are verifiable.
    try:
        rsa_key = _rsa_jwk("RS256")
        if not any(k.get("kid") == rsa_key["kid"] for k in keys):
            keys.append(rsa_key)
    except Exception:
        logger.debug("ignored error", exc_info=True)

    # Always also include EC and Ed25519 public keys as additional verification keys
    # so external clients can verify DPoP proofs and secondary tokens.
    try:
        if alg not in ("ES256", "ES384", "ES512") and _EC_KEY_PATH.exists():
            _, ec_pub = get_ec_keys()
            ec_key = _ec_jwk(ec_pub, "ES256")
            if not any(k.get("kid") == ec_key["kid"] for k in keys):
                keys.append(ec_key)
    except Exception:
        logger.debug("ignored error", exc_info=True)

    try:
        if alg != "EdDSA":  # secondary tokens are verified with this key: always publish it
            _, ed_pub = get_ed25519_keys()
            ed_key = _ed25519_jwk(ed_pub)
            if not any(k.get("kid") == ed_key["kid"] for k in keys):
                keys.append(ed_key)
    except Exception:
        logger.debug("ignored error", exc_info=True)

    return {"keys": keys}


def ensure_all_keys() -> None:
    """Pre-generate all keypairs on startup so they're ready for immediate use."""
    get_rsa_keys()
    get_ec_keys()
    get_ed25519_keys()
    logger.info("all JWT keypairs ready (RSA, EC P-256, Ed25519)")
