"""JWT cryptography with the existing application's issued-at semantics.

covers: BAS-001
All asymmetric operations use PyJWT's cryptography backend;
there is no pure-Python ECDSA fallback. Trust anchors stay at each call site.
"""
from collections.abc import Sequence
from typing import Any

import jwt as _jwt
from jwt.exceptions import PyJWTError as JWTError

encode = _jwt.encode
get_unverified_header = _jwt.get_unverified_header


def decode(token: str, key: Any, algorithms: Sequence[str],
           options: dict | None = None, **kwargs: Any) -> dict:
    # covers: BAS-001
    """Verify signatures while retaining python-jose's numeric iat check.

    python-jose validated iat's numeric form without rejecting future iat.
    Preserve that compatibility; exp and nbf retain normal verification.
    Explicit verify_iat=True can opt into PyJWT's stricter temporal check.
    """
    checked_options = dict(options or {})
    if checked_options.get("verify_signature", True) is not True:
        raise JWTError("Signature verification is required")
    checked_options.setdefault("verify_iat", False)
    claims = _jwt.decode(token, key, algorithms=algorithms,
                         options=checked_options, **kwargs)
    if "iat" in claims:
        try:
            int(claims["iat"])
        except (TypeError, ValueError, OverflowError) as exc:
            raise JWTError("Issued At claim (iat) must be an integer.") from exc
    return claims
