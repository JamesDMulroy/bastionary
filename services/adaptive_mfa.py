"""Adaptive MFA — decide whether MFA step-up is required based on risk signals.

Integrates with the RiskEngine and anomaly detection to dynamically enforce
MFA based on the current login context rather than requiring it for every login.

Usage:
    from services.adaptive_mfa import should_require_mfa

    result = should_require_mfa(user, risk_score=anomaly_score, reasons=anomaly_reasons)
    if result["require_mfa"]:
        # redirect to MFA challenge
"""

from __future__ import annotations

from models.user import User


# Risk score threshold above which MFA is enforced
MFA_TRIGGER_SCORE = 30

# Specific reasons that always trigger MFA regardless of score
ALWAYS_MFA_REASONS = frozenset({
    "new_ip_address",
    "brute_force_pattern",
    "rapid_ip_change",
    "excessive_login_attempts",
    "untrusted_location",
})


def should_require_mfa(
    user: User,
    risk_score: int = 0,
    reasons: list[str] | None = None,
    *,
    always_on: bool = False,
) -> dict:
    """Determine whether MFA is required for this login attempt.

    Args:
        user:        The authenticated user.
        risk_score:  Composite risk score (0-100) from RiskEngine/AnomalyDetection.
        reasons:     List of reason codes from risk analysis.
        always_on:   If True, always require MFA (org/app policy override).

    Returns:
        {
            "require_mfa": bool,
            "reason": str,        # human-readable rationale
            "can_skip": bool,     # True if user has no MFA and must enroll first
        }
    """
    reasons = reasons or []

    if always_on:
        return {
            "require_mfa": True,
            "reason": "mfa_always_required_by_policy",
            "can_skip": not user.mfa_enabled,
        }

    # High-risk signals always trigger MFA
    triggered_reasons = ALWAYS_MFA_REASONS.intersection(set(reasons))
    if triggered_reasons:
        return {
            "require_mfa": True,
            "reason": f"high_risk_signals: {', '.join(sorted(triggered_reasons))}",
            "can_skip": not user.mfa_enabled,
        }

    # Risk score threshold
    if risk_score >= MFA_TRIGGER_SCORE:
        return {
            "require_mfa": True,
            "reason": f"risk_score_above_threshold ({risk_score} >= {MFA_TRIGGER_SCORE})",
            "can_skip": not user.mfa_enabled,
        }

    return {
        "require_mfa": False,
        "reason": "risk_within_acceptable_range",
        "can_skip": False,
    }
