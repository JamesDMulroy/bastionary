"""Independent signature and compatibility checks. covers: BAS-001."""
import base64
import hashlib
import hmac
import importlib.util
import json
from pathlib import Path
import time
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock

from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import ec, ed25519, padding, rsa
from cryptography.hazmat.primitives.asymmetric.utils import decode_dss_signature, encode_dss_signature
import jwt as pyjwt
import pytest

ROOT = Path(__file__).resolve().parents[2]
SECRET = b"synthetic-test-secret-with-at-least-32-bytes"


def b64(value):
    # covers: BAS-001
    return base64.urlsafe_b64encode(value).rstrip(b"=")


def unsigned_parts(claims, algorithm):
    # covers: BAS-001
    return b".".join(b64(json.dumps(v, separators=(",", ":")).encode())
                     for v in ({"alg": algorithm, "typ": "JWT"}, claims))


def legacy_hmac(claims, secret=SECRET, algorithm="HS256"):
    # covers: BAS-001
    body = unsigned_parts(claims, algorithm)
    digest = hashlib.sha384 if algorithm == "HS384" else hashlib.sha256
    return (body + b"." + b64(hmac.new(secret, body, digest).digest())).decode()


def load_file(name, path):
    # covers: BAS-001
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.fixture(params=["utils/jwt_codec.py", "app/utils/jwt_codec.py"])
def codec(request):
    # covers: BAS-001
    return load_file("synthetic_codec_" + request.param.replace("/", "_"), ROOT / request.param)


def test_previously_issued_numeric_iat_and_expiry_contract(codec):
    # covers: BAS-001
    claims = {"sub": "synthetic-subject", "iat": int(time.time()) + 3600,
              "exp": int(time.time()) + 7200}
    token = legacy_hmac(claims)
    assert codec.decode(token, SECRET, algorithms=["HS256"]) == claims
    with pytest.raises(codec.JWTError):
        codec.decode(token, SECRET, algorithms=["HS256"], options={"verify_iat": True})
    stale = legacy_hmac(dict(claims, exp=int(time.time()) - 60))
    with pytest.raises(codec.JWTError):
        codec.decode(stale, SECRET, algorithms=["HS256"])
    assert codec.decode(stale, SECRET, algorithms=["HS256"], options={"verify_exp": False})["sub"] == claims["sub"]
    wrong_signature = legacy_hmac(dict(claims, exp=1), secret=b"different-synthetic-signing-key-32bytes")
    with pytest.raises(codec.JWTError):
        codec.decode(wrong_signature, SECRET, algorithms=["HS256"], options={"verify_exp": False})


@pytest.mark.parametrize("iat", [None, "not-numeric", [], {}])
def test_invalid_iat_is_rejected(codec, iat):
    # covers: BAS-001
    with pytest.raises(codec.JWTError):
        codec.decode(legacy_hmac({"sub": "fixture", "iat": iat}), SECRET, algorithms=["HS256"])


def test_algorithm_and_signature_verification_remain_mandatory(codec):
    # covers: BAS-001
    claims = {"sub": "fixture", "exp": int(time.time()) + 60}
    with pytest.raises(codec.JWTError):
        codec.decode(legacy_hmac(claims, algorithm="HS384"), SECRET, algorithms=["HS256"])
    unsigned = (unsigned_parts(claims, "none") + b".").decode()
    with pytest.raises(codec.JWTError):
        codec.decode(unsigned, SECRET, algorithms=["HS256"])
    with pytest.raises(codec.JWTError):
        codec.decode(legacy_hmac(claims), SECRET, algorithms=["HS256"], options={"verify_signature": False})


@pytest.fixture(scope="module")
def private_keys():
    # covers: BAS-001
    return {"RS256": rsa.generate_private_key(public_exponent=65537, key_size=2048),
            "ES256": ec.generate_private_key(ec.SECP256R1()),
            "EdDSA": ed25519.Ed25519PrivateKey.generate()}


@pytest.mark.parametrize("algorithm", ["RS256", "ES256", "EdDSA"])
def test_asymmetric_tokens_interoperate_with_independent_crypto(codec, private_keys, algorithm):
    # covers: BAS-001
    key = private_keys[algorithm]; public = key.public_key()
    private_pem = key.private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8, serialization.NoEncryption())
    public_pem = public.public_bytes(serialization.Encoding.PEM, serialization.PublicFormat.SubjectPublicKeyInfo)
    claims = {"sub": "synthetic-subject", "exp": int(time.time()) + 60}
    body = unsigned_parts(claims, algorithm)
    if algorithm == "RS256": signature = key.sign(body, padding.PKCS1v15(), hashes.SHA256())
    elif algorithm == "ES256":
        r, s = decode_dss_signature(key.sign(body, ec.ECDSA(hashes.SHA256())))
        signature = r.to_bytes(32, "big") + s.to_bytes(32, "big")
    else: signature = key.sign(body)
    external_token = (body + b"." + b64(signature)).decode()
    assert codec.decode(external_token, public_pem, algorithms=[algorithm]) == claims
    produced = codec.encode(claims, private_pem, algorithm=algorithm)
    header, payload, signature = produced.encode().split(b".")
    signature = base64.urlsafe_b64decode(signature + b"=" * (-len(signature) % 4))
    message = header + b"." + payload
    if algorithm == "RS256": public.verify(signature, message, padding.PKCS1v15(), hashes.SHA256())
    elif algorithm == "ES256":
        assert len(signature) == 64
        signature = encode_dss_signature(int.from_bytes(signature[:32], "big"), int.from_bytes(signature[32:], "big"))
        public.verify(signature, message, ec.ECDSA(hashes.SHA256()))
    else: public.verify(signature, message)


def test_public_der_cannot_be_used_as_hmac_secret(codec, private_keys):
    # covers: BAS-001
    public_der = private_keys["RS256"].public_key().public_bytes(serialization.Encoding.DER, serialization.PublicFormat.SubjectPublicKeyInfo)
    claims = {"sub": "synthetic-forgery"}
    with pytest.raises(codec.JWTError):
        codec.decode(legacy_hmac(claims, public_der), public_der, algorithms=["HS256"])
    with pytest.raises(codec.JWTError):
        codec.encode(claims, public_der, algorithm="HS256")


def test_existing_generic_logout_and_m2m_contracts(monkeypatch):
    # covers: BAS-001
    from utils import security
    import config
    from services import jwt_keys, m2m_service
    monkeypatch.setattr(security, "_get_verification_key", lambda: SECRET)
    monkeypatch.setattr(security.settings, "jwt_algorithm", "HS256")
    stale = legacy_hmac({"sub": "fixture", "exp": 1})
    assert security.decode_token(stale) is None
    assert security.decode_token(stale, verify_exp=False)["sub"] == "fixture"
    assert security.decode_token(legacy_hmac({"sub": "fixture", "exp": 1}, b"untrusted-synthetic-key-32characters"), verify_exp=False) is None
    monkeypatch.setattr(config, "get_settings", lambda: SimpleNamespace(jwt_algorithm="HS256"))
    monkeypatch.setattr(jwt_keys, "get_verification_key", lambda: SECRET)
    monkeypatch.setattr(m2m_service, "_REVOKED_JTIS", set())
    claims = {"sub": "fixture-client", "aud": "fixture-audience", "token_type": "m2m",
              "scope": "read", "jti": "synthetic-jti", "exp": int(time.time()) + 60}
    assert m2m_service.introspect_m2m_token(legacy_hmac(claims))["active"] is True
    assert m2m_service.introspect_m2m_token(legacy_hmac(claims, b"untrusted-synthetic-key-32characters"))["active"] is False


@pytest.mark.asyncio
async def test_mcp_signature_contract(monkeypatch):
    # covers: BAS-001
    from services import mcp_auth
    from utils.errors import AuthError
    monkeypatch.setattr(mcp_auth, "_mcp_secret", lambda: SECRET)
    db = SimpleNamespace(execute=AsyncMock(return_value=Mock(scalar_one_or_none=Mock(return_value=None))))
    claims = {"sub": "fixture", "client_id": "fixture-client", "mcp": True,
              "jti": "synthetic-mcp-jti", "scopes": ["tool.call"], "exp": int(time.time()) + 60}
    assert (await mcp_auth.verify_mcp_token(db, legacy_hmac(claims)))["client_id"] == "fixture-client"
    with pytest.raises(AuthError):
        await mcp_auth.verify_mcp_token(db, legacy_hmac(claims, b"untrusted-synthetic-key-32characters"))


def test_apple_es256_client_secret(monkeypatch, private_keys):
    # covers: BAS-001
    from services import social_auth
    key = private_keys["ES256"]
    pem = key.private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8, serialization.NoEncryption()).decode()
    monkeypatch.setattr(social_auth, "get_settings", lambda: SimpleNamespace(apple_team_id="synthetic-team", apple_client_id="synthetic-client", apple_key_id="synthetic-key", apple_private_key=pem))
    token = social_auth._build_apple_client_secret()
    claims = pyjwt.decode(token, key.public_key(), algorithms=["ES256"], audience="https://appleid.apple.com", issuer="synthetic-team")
    assert claims["sub"] == "synthetic-client"
    assert pyjwt.get_unverified_header(token)["kid"] == "synthetic-key"


def test_oidc_id_token_remains_rsa_signed_with_kid(monkeypatch, private_keys):
    # covers: BAS-001
    keys = load_file("synthetic_flat_jwt_keys", ROOT / "services/jwt_keys.py")
    key = private_keys["RS256"]
    private = key.private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8, serialization.NoEncryption())
    public = key.public_key().public_bytes(serialization.Encoding.PEM, serialization.PublicFormat.SubjectPublicKeyInfo)
    monkeypatch.setattr(keys, "get_rsa_keys", lambda: (private, public))
    claims = {"sub": "fixture", "aud": "synthetic-rp", "exp": int(time.time()) + 60}
    token = keys.sign_id_token(claims)
    assert pyjwt.decode(token, public, algorithms=["RS256"], audience="synthetic-rp") == claims
    assert pyjwt.get_unverified_header(token)["kid"] == hashlib.sha256(public).hexdigest()[:8]
