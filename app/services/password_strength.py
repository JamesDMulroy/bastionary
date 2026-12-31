"""Password strength scoring — entropy-based analysis, no external deps.

Replaces previous zxcvbn dependency with a self-contained scorer.
Also includes HaveIBeenPwned k-anonymity check.
"""
import hashlib
import logging
import math
import re
from collections import Counter

import httpx

COMMON_PASSWORDS = {
    "password", "123456", "12345678", "qwerty", "abc123", "monkey", "1234567",
    "letmein", "trustno1", "dragon", "baseball", "iloveyou", "master", "sunshine",
    "ashley", "bailey", "shadow", "123123", "654321", "superman", "qazwsx",
    "michael", "football", "password1", "password123", "admin", "welcome",
    "login", "princess", "mustang", "access", "hello", "charlie", "donald",
}


def score_password(password: str) -> dict:
    """Score password strength 0-100 with feedback. No external deps."""
    if not password:
        return {"score": 0, "strength": "empty", "feedback": ["Password is empty"], "entropy_bits": 0}

    feedback = []
    score = 0
    length = len(password)

    # Length scoring (0-30 points)
    if length >= 16:
        score += 30
    elif length >= 12:
        score += 25
    elif length >= 10:
        score += 20
    elif length >= 8:
        score += 15
    else:
        score += max(0, length * 2)
        feedback.append("Use at least 8 characters")

    # Character variety (0-28 points)
    has_lower = bool(re.search(r"[a-z]", password))
    has_upper = bool(re.search(r"[A-Z]", password))
    has_digit = bool(re.search(r"\d", password))
    has_symbol = bool(re.search(r"[^a-zA-Z0-9]", password))

    variety = sum([has_lower, has_upper, has_digit, has_symbol])
    score += variety * 7
    if not has_upper:
        feedback.append("Add uppercase letters")
    if not has_digit:
        feedback.append("Add numbers")
    if not has_symbol:
        feedback.append("Add special characters")

    # Entropy (0-25 points)
    charset_size = 0
    if has_lower:
        charset_size += 26
    if has_upper:
        charset_size += 26
    if has_digit:
        charset_size += 10
    if has_symbol:
        charset_size += 32
    entropy = length * math.log2(charset_size) if charset_size > 0 else 0
    score += min(25, int(entropy / 3))

    # Penalties: repeated chars
    char_counts = Counter(password.lower())
    max_repeat = max(char_counts.values()) if char_counts else 0
    if max_repeat > length * 0.4:
        score -= 10
        feedback.append("Avoid repeated characters")

    # Penalties: sequential chars
    sequential = 0
    for i in range(len(password) - 2):
        if ord(password[i]) + 1 == ord(password[i + 1]) == ord(password[i + 2]) - 1:
            sequential += 1
    if sequential > 0:
        score -= sequential * 5
        feedback.append("Avoid sequential characters (abc, 123)")

    # Common password check
    if password.lower() in COMMON_PASSWORDS:
        score = min(score, 5)
        feedback = ["This is a commonly used password"]

    # Keyboard patterns
    for pat in ("qwerty", "asdf", "zxcv", "1234", "0987"):
        if pat in password.lower():
            score -= 15
            feedback.append("Avoid keyboard patterns")
            break

    score = max(0, min(100, score))

    if score >= 80:
        strength = "very_strong"
    elif score >= 60:
        strength = "strong"
    elif score >= 40:
        strength = "moderate"
    elif score >= 20:
        strength = "weak"
    else:
        strength = "very_weak"

    if not feedback:
        feedback.append("Password looks good")

    return {
        "score": score,
        "strength": strength,
        "feedback": feedback,
        "entropy_bits": round(entropy, 1),
    }


async def check_breach(password: str) -> dict:
    """Check password against HaveIBeenPwned using k-anonymity (only sends first 5 chars of SHA1)."""
    sha1 = hashlib.sha1(password.encode(), usedforsecurity=False).hexdigest().upper()
    prefix, suffix = sha1[:5], sha1[5:]

    try:
        async with httpx.AsyncClient(timeout=5.0) as client:
            resp = await client.get(f"https://api.pwnedpasswords.com/range/{prefix}")
            resp.raise_for_status()
            for line in resp.text.splitlines():
                parts = line.split(":")
                if parts[0] == suffix:
                    return {"breached": True, "count": int(parts[1])}
    except Exception:
        logging.getLogger(__name__).debug("ignored error", exc_info=True)  # Fail open — don't block registration if API is down

    return {"breached": False, "count": 0}


async def validate_password(password: str, min_score: int = 40, check_hibp: bool = True) -> dict:
    """Full password validation: strength + optional breach check."""
    strength = score_password(password)
    breach = await check_breach(password) if check_hibp else {"breached": False, "count": 0}
    valid = strength["score"] >= min_score and not breach["breached"]

    combined_feedback = strength["feedback"][:]
    if breach["breached"]:
        combined_feedback.insert(0, f"This password appeared in {breach['count']} data breaches")

    return {
        "valid": valid,
        "score": strength["score"],
        "strength": strength["strength"],
        "breached": breach["breached"],
        "breach_count": breach["count"],
        "feedback": combined_feedback,
        "entropy_bits": strength["entropy_bits"],
    }
