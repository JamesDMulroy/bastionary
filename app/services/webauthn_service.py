"""WebAuthn / Passkey service — FIDO2 passwordless registration and authentication."""

import base64
import hashlib
import hmac
import json
import secrets
import struct
import uuid
from datetime import UTC, datetime

from pydantic import BaseModel, Field
from utils.errors import AuthError

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------
CHALLENGE_TTL_SECONDS = 300  # 5 minutes
CHALLENGE_BYTE_LENGTH = 32


# ---------------------------------------------------------------------------
# Pydantic models
# ---------------------------------------------------------------------------
class WebAuthnCredential(BaseModel):
    """Stored credential for a registered passkey/security key."""
    credential_id: str
    public_key: str
    sign_count: int = 0
    user_id: str
    created_at: datetime = Field(default_factory=lambda: datetime.now(UTC).replace(tzinfo=None))
    aaguid: str = ""
    device_name: str = ""


# Challenge state is no longer modelled in-process; it lives in the DB-backed
# ``services.webauthn_challenges`` store (single-use, TTL-expired) so ceremonies
# work across gunicorn workers and survive restarts.


# ---------------------------------------------------------------------------
# Storage
# ---------------------------------------------------------------------------
# Challenges and credentials are persisted in the DB via
# ``services.webauthn_challenges`` so ceremonies survive restarts and work
# correctly across multiple gunicorn workers (a challenge created on worker A
# can be verified on worker B). Challenges are single-use (consumed atomically)
# and TTL-expired by that store. There is intentionally NO in-memory dict here.


def _b64url_encode(data: bytes) -> str:
    """Base64url encode without padding."""
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode("ascii")


def _b64url_decode(data: str) -> bytes:
    """Base64url decode, re-adding padding as needed."""
    padding = 4 - len(data) % 4
    if padding != 4:
        data += "=" * padding
    return base64.urlsafe_b64decode(data)


_CBOR_SIMPLE = {20: False, 21: True, 22: None}


def _decode_cbor_minimal(data: bytes) -> tuple[object, int]:
    """Tiny single-purpose CBOR decoder sufficient for COSE_Key maps.

    Supports unsigned/negative ints, byte strings, text strings, arrays, and
    maps with the field types used by COSE keys (ES256 / RS256). Returns
    (value, bytes_consumed). Raises ValueError on unsupported types.
    """
    if not data:
        raise ValueError("empty CBOR input")
    first = data[0]
    major = first >> 5
    minor = first & 0x1F

    def _read_uint(b: bytes, m: int) -> tuple[int, int]:
        if m < 24:
            return m, 1
        if m == 24:
            return b[1], 2
        if m == 25:
            return int.from_bytes(b[1:3], "big"), 3
        if m == 26:
            return int.from_bytes(b[1:5], "big"), 5
        if m == 27:
            return int.from_bytes(b[1:9], "big"), 9
        raise ValueError(f"Unsupported CBOR length encoding: {m}")

    if major == 0:  # unsigned int
        v, n = _read_uint(data, minor)
        return v, n
    if major == 1:  # negative int
        v, n = _read_uint(data, minor)
        return -1 - v, n
    if major == 2:  # byte string
        length, n = _read_uint(data, minor)
        return data[n:n + length], n + length
    if major == 3:  # text string
        length, n = _read_uint(data, minor)
        return data[n:n + length].decode("utf-8"), n + length
    if major == 4:  # array
        count, n = _read_uint(data, minor)
        out: list = []
        offset = n
        for _ in range(count):
            v, used = _decode_cbor_minimal(data[offset:])
            out.append(v)
            offset += used
        return out, offset
    if major == 5:  # map
        count, n = _read_uint(data, minor)
        out_map: dict = {}
        offset = n
        for _ in range(count):
            k, used = _decode_cbor_minimal(data[offset:])
            offset += used
            v, used = _decode_cbor_minimal(data[offset:])
            offset += used
            out_map[k] = v
        return out_map, offset
    if major == 7 and minor in _CBOR_SIMPLE:  # false, true, null
        return _CBOR_SIMPLE[minor], 1
    raise ValueError(f"Unsupported CBOR major type: {major}")


def _auth_data_from_attestation(attestation_bytes: bytes, rp_id: str) -> bytes:
    """Return authData from a CBOR attestationObject, checked against rp_id.

    The object is decoded as the map {"fmt", "attStmt", "authData"}, so bytes
    an attacker places inside attStmt (an x5c certificate, an extension) can
    never be mistaken for authenticator data.
    """
    try:
        attestation, used = _decode_cbor_minimal(attestation_bytes)
    except (ValueError, IndexError, UnicodeDecodeError) as exc:
        raise AuthError("Invalid attestationObject encoding") from exc
    if used != len(attestation_bytes) or not isinstance(attestation, dict):
        raise AuthError("Invalid attestationObject encoding")
    auth_data = attestation.get("authData")
    if not isinstance(auth_data, bytes) or len(auth_data) < 37:
        raise AuthError("Authenticator data missing or too short")
    if not hmac.compare_digest(auth_data[:32], hashlib.sha256(rp_id.encode()).digest()):
        raise AuthError("Authenticator data is for a different relying party")
    return auth_data


def _verify_cose_signature(public_key_b64: str, signature: bytes, signed_payload: bytes) -> None:
    """Verify a WebAuthn assertion signature against a COSE public key.

    Supports ES256 (alg=-7) and RS256 (alg=-257). Raises AuthError on failure.
    """
    try:
        from cryptography.exceptions import InvalidSignature
        from cryptography.hazmat.primitives import hashes
        from cryptography.hazmat.primitives.asymmetric import ec, rsa
        from cryptography.hazmat.primitives.asymmetric import padding as crypto_padding
    except ImportError as exc:
        raise AuthError("cryptography package required for WebAuthn signature verification") from exc

    try:
        cose_bytes = _b64url_decode(public_key_b64)
        cose_key, _ = _decode_cbor_minimal(cose_bytes)
    except Exception as exc:
        raise AuthError(f"Failed to decode COSE public key: {exc}") from exc

    if not isinstance(cose_key, dict):
        raise AuthError("COSE public key is not a CBOR map")

    # COSE key labels: 1=kty, 3=alg, -1=crv (EC) / n (RSA), -2=x (EC) / e (RSA), -3=y (EC)
    kty = cose_key.get(1)
    alg = cose_key.get(3)

    if kty == 2 and alg == -7:
        # EC2 / ES256 (P-256)
        x = cose_key.get(-2)
        y = cose_key.get(-3)
        if not isinstance(x, (bytes, bytearray)) or not isinstance(y, (bytes, bytearray)):
            raise AuthError("EC2 COSE key missing x/y coordinates")
        try:
            public_numbers = ec.EllipticCurvePublicNumbers(
                x=int.from_bytes(x, "big"),
                y=int.from_bytes(y, "big"),
                curve=ec.SECP256R1(),
            )
            ec_key = public_numbers.public_key()
            # WebAuthn signatures for ES256 are already DER-encoded ECDSA
            ec_key.verify(signature, signed_payload, ec.ECDSA(hashes.SHA256()))
        except InvalidSignature as exc:
            raise AuthError("ES256 signature invalid") from exc
        return

    if kty == 3 and alg == -257:
        # RSA / RS256
        n = cose_key.get(-1)
        e = cose_key.get(-2)
        if not isinstance(n, (bytes, bytearray)) or not isinstance(e, (bytes, bytearray)):
            raise AuthError("RSA COSE key missing n/e")
        try:
            rsa_key = rsa.RSAPublicNumbers(
                e=int.from_bytes(e, "big"),
                n=int.from_bytes(n, "big"),
            ).public_key()
            rsa_key.verify(
                signature,
                signed_payload,
                crypto_padding.PKCS1v15(),
                hashes.SHA256(),
            )
        except InvalidSignature as exc:
            raise AuthError("RS256 signature invalid") from exc
        return

    raise AuthError(f"Unsupported COSE key type/algorithm: kty={kty} alg={alg}")


# ---------------------------------------------------------------------------
# Registration
# ---------------------------------------------------------------------------
async def generate_registration_options(
    db,
    user_id: str,
    user_name: str,
    user_display_name: str,
    rp_id: str,
    rp_name: str,
) -> dict:
    """Generate PublicKeyCredentialCreationOptions for navigator.credentials.create().

    Persists the challenge to the DB store and returns a JSON-serialisable dict
    matching the WebAuthn spec.
    """
    import services.webauthn_challenges as ch

    challenge_bytes = secrets.token_bytes(CHALLENGE_BYTE_LENGTH)
    challenge_b64 = _b64url_encode(challenge_bytes)
    challenge_id = secrets.token_hex(16)
    await ch.store_registration_challenge(db, challenge_id, challenge_b64, user_id, user_name, rp_id)
    existing = await ch.get_credentials_for_user(db, user_id)
    exclude_list = [{"type": "public-key", "id": c["credential_id"]} for c in existing]
    user_id_bytes = hashlib.sha256(user_id.encode()).digest()
    return {
        "challenge_id": challenge_id,
        "publicKey": {
            "rp": {"name": rp_name, "id": rp_id},
            "user": {
                "id": _b64url_encode(user_id_bytes),
                "name": user_name,
                "displayName": user_display_name,
            },
            "challenge": challenge_b64,
            "pubKeyCredParams": [
                {"type": "public-key", "alg": -7},    # ES256
                {"type": "public-key", "alg": -257},   # RS256
            ],
            "timeout": 60000,
            "excludeCredentials": exclude_list,
            "authenticatorSelection": {
                "authenticatorAttachment": "platform",
                "residentKey": "preferred",
                "userVerification": "preferred",
            },
            "attestation": "none",
        },
    }


async def verify_registration(
    db,
    challenge_id: str,
    response: dict,
    rp_id: str,
    rp_origin: str,
) -> WebAuthnCredential:
    """Verify a registration response from navigator.credentials.create().

    ``response`` is expected to contain:
      - id: base64url credential ID
      - rawId: base64url credential ID (raw bytes)
      - response.attestationObject: base64url
      - response.clientDataJSON: base64url

    Returns a WebAuthnCredential on success. The challenge is loaded from the
    DB-backed store, which consumes it atomically (single-use) and enforces TTL.
    """
    import services.webauthn_challenges as ch
    reg = await ch.get_registration_challenge(db, challenge_id)
    if reg is None:
        raise AuthError("Registration challenge not found or expired")
    reg_challenge = reg["challenge"]
    reg_user_id = reg["user_id"]

    # Decode and verify clientDataJSON
    client_data_b64 = response.get("response", {}).get("clientDataJSON", "")
    try:
        client_data_bytes = _b64url_decode(client_data_b64)
        client_data = json.loads(client_data_bytes)
    except Exception as exc:
        raise AuthError(f"Invalid clientDataJSON: {exc}") from exc

    if client_data.get("type") != "webauthn.create":
        raise AuthError("clientDataJSON type must be 'webauthn.create'")

    if client_data.get("challenge") != reg_challenge:
        raise AuthError("Challenge mismatch in clientDataJSON")

    if client_data.get("origin") != rp_origin:
        raise AuthError(f"Origin mismatch: expected {rp_origin}, got {client_data.get('origin')}")

    # Decode attestationObject. The attestation statement itself is not
    # verified ("none" attestation policy); only authData is used.
    attestation_b64 = response.get("response", {}).get("attestationObject", "")
    try:
        attestation_bytes = _b64url_decode(attestation_b64)
    except Exception as exc:
        raise AuthError(f"Invalid attestationObject: {exc}") from exc

    auth_data = _auth_data_from_attestation(attestation_bytes, rp_id)

    # Parse authData: rpIdHash(32) + flags(1) + signCount(4) + [attestedCredData]
    if len(auth_data) < 37:
        raise AuthError("Authenticator data too short")

    flags = auth_data[32]
    sign_count = struct.unpack(">I", auth_data[33:37])[0]

    # Check User Present (UP) flag
    if not (flags & 0x01):
        raise AuthError("User Present flag not set")

    # Extract attested credential data if AT flag set
    aaguid = ""
    credential_id_b64 = response.get("id", response.get("rawId", ""))
    public_key_b64 = ""

    if flags & 0x40:  # AT (Attested credential data included)
        if len(auth_data) < 55:
            raise AuthError("Authenticator data too short for attested credential")

        aaguid_bytes = auth_data[37:53]
        aaguid = aaguid_bytes.hex()

        cred_id_len = struct.unpack(">H", auth_data[53:55])[0]
        if len(auth_data) < 55 + cred_id_len:
            raise AuthError("Authenticator data truncated at credential ID")

        cred_id_bytes = auth_data[55:55 + cred_id_len]
        credential_id_b64 = _b64url_encode(cred_id_bytes)

        # Everything after credential ID is the public key (COSE format)
        pk_bytes = auth_data[55 + cred_id_len:]
        public_key_b64 = _b64url_encode(pk_bytes) if pk_bytes else ""

    if not credential_id_b64:
        raise AuthError("No credential ID in registration response")

    credential = WebAuthnCredential(
        credential_id=credential_id_b64,
        public_key=public_key_b64,
        sign_count=sign_count,
        user_id=reg_user_id,
        aaguid=aaguid,
        device_name=response.get("device_name", ""),
    )

    # Persist credential to the DB-backed store
    await ch.store_credential(
        db,
        credential_id=credential.credential_id,
        public_key=credential.public_key,
        sign_count=credential.sign_count,
        user_id=credential.user_id,
        aaguid=credential.aaguid,
        device_name=credential.device_name,
    )

    return credential


# ---------------------------------------------------------------------------
# Authentication
# ---------------------------------------------------------------------------
def decoy_login_subject(email: str) -> tuple[str, list[dict]]:
    """A stable stand-in user id and credential for an email that has no
    passkey, so sign-in options look the same whether the account exists."""
    from config import get_settings

    key = get_settings().jwt_secret.encode("utf-8")
    digest = hmac.new(key, b"webauthn-decoy:" + email.encode("utf-8"), hashlib.sha256).digest()
    return str(uuid.UUID(bytes=digest[:16], version=4)), [{"credential_id": _b64url_encode(digest)}]


async def generate_authentication_options(
    db,
    user_id: str,
    credentials: list,
    rp_id: str,
) -> dict:
    """Generate PublicKeyCredentialRequestOptions, persisting the challenge to the DB store."""
    import services.webauthn_challenges as ch
    challenge_bytes = secrets.token_bytes(CHALLENGE_BYTE_LENGTH)
    challenge_b64 = _b64url_encode(challenge_bytes)
    challenge_id = secrets.token_hex(16)
    cred_ids = [c["credential_id"] for c in credentials]
    await ch.store_authentication_challenge(db, challenge_id, challenge_b64, user_id, rp_id, cred_ids)
    return {
        "challenge_id": challenge_id,
        "publicKey": {
            "challenge": challenge_b64,
            "timeout": 60000,
            "rpId": rp_id,
            "allowCredentials": [{"type": "public-key", "id": cid} for cid in cred_ids],
            "userVerification": "preferred",
        },
    }


async def verify_authentication(
    db,
    challenge_id: str,
    response: dict,
    credential: dict,
    rp_id: str,
    rp_origin: str,
) -> bool:
    """Verify an authentication assertion from navigator.credentials.get().

    ``credential`` is a dict from the DB-backed credential store. The challenge
    is loaded from the DB-backed store, which consumes it atomically
    (single-use) and enforces TTL. Returns True on success, raises on failure.
    """
    import services.webauthn_challenges as ch
    auth_challenge = await ch.get_authentication_challenge(db, challenge_id)
    if auth_challenge is None:
        raise AuthError("Authentication challenge not found or expired")
    auth_challenge_value = auth_challenge["challenge"]

    # Bind the challenge to its subject: the credential being verified MUST be
    # the one(s) the challenge was issued for, and MUST belong to the challenge's
    # user. Without this, an attacker could replay a victim's challenge_id with
    # their own credential. allowed_credentials was stored but never enforced.
    cred_id_in = credential["credential_id"] if isinstance(credential, dict) else credential.credential_id
    cred_user_in = credential["user_id"] if isinstance(credential, dict) else credential.user_id
    allowed = auth_challenge.get("allowed_credentials") or []
    if allowed and cred_id_in not in allowed:
        raise AuthError("Credential is not allowed for this authentication challenge")
    if cred_user_in != auth_challenge["user_id"]:
        raise AuthError("Credential does not belong to the challenge's subject")

    # Decode clientDataJSON
    client_data_b64 = response.get("response", {}).get("clientDataJSON", "")
    try:
        client_data_bytes = _b64url_decode(client_data_b64)
        client_data = json.loads(client_data_bytes)
    except Exception as exc:
        raise AuthError(f"Invalid clientDataJSON: {exc}") from exc

    if client_data.get("type") != "webauthn.get":
        raise AuthError("clientDataJSON type must be 'webauthn.get'")

    if client_data.get("challenge") != auth_challenge_value:
        raise AuthError("Challenge mismatch in assertion")

    if client_data.get("origin") != rp_origin:
        raise AuthError(f"Origin mismatch: expected {rp_origin}")

    # Decode and validate authenticatorData
    auth_data_b64 = response.get("response", {}).get("authenticatorData", "")
    try:
        auth_data = _b64url_decode(auth_data_b64)
    except Exception as exc:
        raise AuthError(f"Invalid authenticatorData: {exc}") from exc

    if len(auth_data) < 37:
        raise AuthError("Authenticator data too short")

    # Verify rpIdHash
    rp_id_hash = hashlib.sha256(rp_id.encode()).digest()
    if auth_data[:32] != rp_id_hash:
        raise AuthError("RP ID hash mismatch in authenticator data")

    flags = auth_data[32]
    if not (flags & 0x01):
        raise AuthError("User Present flag not set in assertion")

    new_sign_count = struct.unpack(">I", auth_data[33:37])[0]

    # Cryptographic signature verification.
    # The signed data is authenticatorData || SHA256(clientDataJSON).
    signature_b64 = response.get("response", {}).get("signature", "")
    if not signature_b64:
        raise AuthError("Assertion response missing signature")
    try:
        signature_bytes = _b64url_decode(signature_b64)
    except Exception as exc:
        raise AuthError(f"Invalid signature encoding: {exc}") from exc

    client_data_hash = hashlib.sha256(client_data_bytes).digest()
    signed_payload = auth_data + client_data_hash

    public_key = credential["public_key"] if isinstance(credential, dict) else credential.public_key
    cred_sign_count = credential["sign_count"] if isinstance(credential, dict) else credential.sign_count
    cred_id = credential["credential_id"] if isinstance(credential, dict) else credential.credential_id

    if not public_key:
        raise AuthError("Credential has no public key on file — cannot verify")

    try:
        _verify_cose_signature(public_key, signature_bytes, signed_payload)
    except AuthError:
        raise
    except Exception as exc:
        raise AuthError(f"WebAuthn signature verification failed: {exc}") from exc

    # Sign count check (replay protection)
    if new_sign_count > 0 and cred_sign_count > 0 and new_sign_count <= cred_sign_count:
        raise AuthError("Sign count did not increase — possible cloned authenticator")

    # Persist the updated sign count to the DB-backed store
    await ch.update_sign_count(db, cred_id, new_sign_count)

    return True


# ---------------------------------------------------------------------------
# Credential management
# ---------------------------------------------------------------------------
async def list_user_credentials(db, user_id: str) -> list:
    """Return all registered WebAuthn credentials for a user from the DB store."""
    import services.webauthn_challenges as ch
    return await ch.get_credentials_for_user(db, user_id)


async def revoke_credential(db, user_id: str, credential_id: str) -> bool:
    """Remove a specific credential from the DB store. Returns True if removed."""
    import services.webauthn_challenges as ch
    return await ch.delete_credential(db, user_id, credential_id)


async def get_user_credential(db, user_id: str, credential_id: str) -> dict | None:
    """Return one credential dict for a user matching credential_id, or None."""
    import services.webauthn_challenges as ch
    creds = await ch.get_credentials_for_user(db, user_id)
    for c in creds:
        if c["credential_id"] == credential_id:
            return c
    return None
