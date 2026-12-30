"""OIDC access tokens can be verified by the client, through JWKS.

Bastionary Mail, like any OIDC client library, checks an access token's
signature against the published JWKS and its ``iss``. A token signed with
the symmetric first-party secret, or without ``iss``, fails that check and
the user is sent back to the sign-in page.
"""

import json

import jwt as pyjwt
import services.oidc_provider as oidc
from services.jwt_keys import get_jwks_document
from utils.security import create_access_token, decode_token

CLIENT = "mail-client"


def _token():
    return oidc._issue_oidc_access_token("user-1", {"aud": CLIENT, "scope": "openid email"}, 5)


def test_oidc_access_token_is_rs256_with_issuer_and_a_published_kid():
    header = pyjwt.get_unverified_header(_token())
    assert header["alg"] == "RS256"
    kids = {k.get("kid") for k in get_jwks_document()["keys"]}
    assert header["kid"] in kids


def test_a_client_verifies_it_with_the_jwks_key_and_issuer():
    token = _token()
    kid = pyjwt.get_unverified_header(token)["kid"]
    jwk = next(k for k in get_jwks_document()["keys"] if k.get("kid") == kid)
    key = pyjwt.algorithms.RSAAlgorithm.from_jwk(json.dumps(jwk))
    claims = pyjwt.decode(token, key, algorithms=["RS256"], audience=CLIENT,
                          issuer=oidc._get_issuer())
    assert claims["sub"] == "user-1"
    assert claims["type"] == "access"


def test_bastionary_still_accepts_its_own_oidc_access_token():
    claims = decode_token(_token())
    assert claims and claims["aud"] == CLIENT and claims["iss"] == oidc._get_issuer()


def test_first_party_tokens_are_unchanged():
    claims = decode_token(create_access_token("user-1"))
    assert claims and "aud" not in claims and claims["type"] == "access"


def test_a_token_signed_with_another_rsa_key_is_refused():
    from cryptography.hazmat.primitives import serialization
    from cryptography.hazmat.primitives.asymmetric import rsa
    other = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    pem = other.private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8,
                              serialization.NoEncryption())
    forged = pyjwt.encode({"sub": "user-1", "type": "access", "exp": 9999999999}, pem,
                          algorithm="RS256")
    assert decode_token(forged) is None


def test_an_unsigned_token_is_refused():
    forged = pyjwt.encode({"sub": "user-1", "type": "access", "exp": 9999999999}, None,
                          algorithm="none")
    assert decode_token(forged) is None
