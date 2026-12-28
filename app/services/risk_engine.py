"""Risk engine — combine login signals into a composite risk score (0-100).

Used by routers/risk_auth.py to make allow/challenge/block decisions.

Score bands:
    0-19  -> low      (allow, no step-up needed)
    20-39 -> medium   (allow, MFA recommended)
    40-69 -> high     (require MFA step-up)
    70+   -> critical (block, require admin review)
"""

from __future__ import annotations

from typing import ClassVar


class RiskEngine:
    """Stateless risk scorer.

    user_data keys (all optional, missing keys default to lowest-risk value):
        is_new_user                : bool - user's email is not yet verified
        login_attempts             : int  - failed attempts in current window
        is_from_untrusted_location : bool - IP flagged as untrusted/blocked geo
        mfa_enabled                : bool - user has at least one MFA method enrolled
        is_new_device              : bool - device fingerprint not previously seen
        email_verified             : bool - user email address is verified
    """

    _WEIGHTS: ClassVar[dict[str, int]] = {
        "is_new_user": 15,
        "login_attempts_moderate": 15,  # 3-5 attempts
        "login_attempts_high": 30,       # 6+ attempts
        "is_from_untrusted_location": 25,
        "no_mfa": 10,
        "is_new_device": 15,
        "email_not_verified": 10,
    }

    def __init__(self, user_data: dict) -> None:
        self.user_data = user_data

    def assess_risk(self) -> int:
        """Return composite risk score 0-100."""
        score = 0
        d = self.user_data

        if d.get("is_new_user", False):
            score += self._WEIGHTS["is_new_user"]

        attempts = int(d.get("login_attempts", 0))
        if attempts >= 6:
            score += self._WEIGHTS["login_attempts_high"]
        elif attempts >= 3:
            score += self._WEIGHTS["login_attempts_moderate"]

        if d.get("is_from_untrusted_location", False):
            score += self._WEIGHTS["is_from_untrusted_location"]

        if not d.get("mfa_enabled", True):
            score += self._WEIGHTS["no_mfa"]

        if d.get("is_new_device", False):
            score += self._WEIGHTS["is_new_device"]

        if not d.get("email_verified", True):
            score += self._WEIGHTS["email_not_verified"]

        return min(score, 100)

    def is_high_risk(self) -> bool:
        return self.assess_risk() >= 40

    def is_critical_risk(self) -> bool:
        return self.assess_risk() >= 70

    def get_reasons(self) -> list[str]:
        """Return list of reason codes that contributed to the score."""
        reasons: list[str] = []
        d = self.user_data

        if d.get("is_new_user", False):
            reasons.append("new_user")

        attempts = int(d.get("login_attempts", 0))
        if attempts >= 6:
            reasons.append("excessive_login_attempts")
        elif attempts >= 3:
            reasons.append("repeated_login_attempts")

        if d.get("is_from_untrusted_location", False):
            reasons.append("untrusted_location")

        if not d.get("mfa_enabled", True):
            reasons.append("no_mfa_enrolled")

        if d.get("is_new_device", False):
            reasons.append("new_device")

        if not d.get("email_verified", True):
            reasons.append("email_not_verified")

        return reasons
