"""CAPTCHA verification — supports reCAPTCHA v2/v3, hCaptcha, and Cloudflare Turnstile.

Wired into login and registration flows when CAPTCHA_PROVIDER env var is set.
When CAPTCHA_PROVIDER is empty or "none", captcha is disabled (dev mode).
"""

import logging
import os

import httpx

logger = logging.getLogger("bastion.captcha")

CAPTCHA_PROVIDER = os.getenv("CAPTCHA_PROVIDER", "")
CAPTCHA_SECRET_KEY = os.getenv("CAPTCHA_SECRET_KEY", "")
CAPTCHA_SITE_KEY = os.getenv("CAPTCHA_SITE_KEY", "")
CAPTCHA_MIN_SCORE = float(os.getenv("CAPTCHA_MIN_SCORE", "0.5"))

# Provider verification URLs
_VERIFY_URLS = {
    "recaptcha": "https://www.google.com/recaptcha/api/siteverify",
    "hcaptcha": "https://hcaptcha.com/siteverify",
    "turnstile": "https://challenges.cloudflare.com/turnstile/v0/siteverify",
}


def is_captcha_enabled() -> bool:
    """Check if CAPTCHA is configured and active."""
    return bool(CAPTCHA_PROVIDER and CAPTCHA_PROVIDER != "none" and CAPTCHA_SECRET_KEY)


async def verify_captcha(token: str | None, ip: str | None = None) -> dict:
    """Verify a CAPTCHA token. Returns {"success": bool, "score": float}.

    If CAPTCHA is disabled, always returns success.
    If token is None and CAPTCHA is enabled, returns failure.
    """
    if not is_captcha_enabled():
        return {"success": True, "score": 1.0, "provider": "none"}

    if not token:
        return {"success": False, "score": 0.0, "error": "captcha_token_required"}

    url = _VERIFY_URLS.get(CAPTCHA_PROVIDER)
    if not url:
        logger.warning("unknown_captcha_provider provider=%s", CAPTCHA_PROVIDER)
        # A misconfigured provider must not switch the check off.
        return {"success": False, "score": 0.0, "provider": "unknown", "error": "captcha_misconfigured"}

    payload = {"secret": CAPTCHA_SECRET_KEY, "response": token}
    if ip:
        payload["remoteip"] = ip

    try:
        async with httpx.AsyncClient(timeout=5.0) as client:
            resp = await client.post(url, data=payload)
            resp.raise_for_status()
            result = resp.json()

            success = result.get("success", False)
            score = result.get("score", 1.0 if success else 0.0)

            # For reCAPTCHA v3, enforce minimum score
            if CAPTCHA_PROVIDER == "recaptcha" and score < CAPTCHA_MIN_SCORE:
                success = False

            return {
                "success": success,
                "score": score,
                "provider": CAPTCHA_PROVIDER,
            }
    except Exception as exc:
        logger.warning("captcha_verification_failed error=%s", exc)
        # Fail closed: an attacker who can make the verifier unreachable (or
        # simply sends junk while it is slow) must not get a free pass.
        return {"success": False, "score": 0.0, "provider": CAPTCHA_PROVIDER, "error": "captcha_unavailable"}


async def get_captcha_config() -> dict:
    """Return CAPTCHA configuration for the frontend."""
    if not is_captcha_enabled():
        return {"enabled": False, "provider": "none", "site_key": ""}
    return {
        "enabled": True,
        "provider": CAPTCHA_PROVIDER,
        "site_key": CAPTCHA_SITE_KEY,
    }
