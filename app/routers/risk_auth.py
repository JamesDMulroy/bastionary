"""Risk-based authentication endpoint — evaluate login risk and require step-up MFA.

Integrates with the anomaly detection engine and adaptive MFA service to provide
risk-scored authentication decisions. High-risk logins are flagged and optionally
blocked pending step-up verification.
"""

from database import get_db
from fastapi import APIRouter, Depends, Request
from middleware.auth import require_user
from models.user import User
from pydantic import BaseModel, Field
from services.anomaly_detection import check_login_anomaly
from services.risk_engine import RiskEngine
from sqlalchemy.ext.asyncio import AsyncSession
from utils.client_ip import get_client_ip
from utils.errors import BastionError, error_response, internal_message

router = APIRouter(tags=["auth", "risk"])


class RiskAuthRequest(BaseModel):
    """Risk context submitted by clients to evaluate authentication risk."""
    ip_address: str | None = Field(None, description="Client IP (overrides detected IP in trusted proxies)")
    user_agent: str | None = Field(None, description="Client user-agent string")
    device_fingerprint: str | None = Field(None, description="Client device fingerprint")
    # Risk context signals
    is_new_device: bool = False
    login_attempts: int = Field(0, ge=0, le=100)
    is_from_untrusted_location: bool = False


class RiskAuthResponse(BaseModel):
    risk_score: int
    risk_level: str  # low, medium, high, critical
    requires_mfa: bool
    blocked: bool
    reasons: list[str]
    message: str


def _score_to_level(score: int) -> str:
    if score >= 70:
        return "critical"
    if score >= 40:
        return "high"
    if score >= 20:
        return "medium"
    return "low"


@router.post("/risk-auth", response_model=RiskAuthResponse)
async def risk_auth(
    body: RiskAuthRequest,
    request: Request,
    user: User = Depends(require_user),
    db: AsyncSession = Depends(get_db),
):
    """Evaluate authentication risk for the authenticated user's session.

    Uses the RiskEngine + anomaly detection to score the current login context.
    Returns whether MFA step-up is required or the request should be blocked.

    Risk scoring:
    - 0-19: low — allow, no MFA required
    - 20-39: medium — allow, MFA recommended
    - 40-69: high — require MFA step-up
    - 70+: critical — block, require admin review
    """
    try:
        ip = body.ip_address or get_client_ip(request, default="127.0.0.1")
        ua = body.user_agent or request.headers.get("user-agent", "")

        # Phase 1: RiskEngine baseline scoring (returns 0-100 natively)
        risk_data = {
            "is_new_user": not user.email_verified,
            "login_attempts": body.login_attempts,
            "is_from_untrusted_location": body.is_from_untrusted_location,
            "mfa_enabled": user.mfa_enabled,
            "email_verified": user.email_verified,
            "is_new_device": body.is_new_device,
        }
        engine = RiskEngine(risk_data)
        base_score = engine.assess_risk()
        base_reasons = engine.get_reasons()

        # Phase 2: Anomaly detection
        anomaly = await check_login_anomaly(user.id, ip, ua, db)
        anomaly_score = anomaly.get("score", 0)
        anomaly_reasons = anomaly.get("reasons", [])

        # Phase 3: Additional signals (not already in RiskEngine)
        extra_score = 0
        extra_reasons: list[str] = []

        # Deduplicate reasons already handled by RiskEngine
        # (anomaly_reasons may overlap with base_reasons — that's fine, union them)

        # Combine scores (cap at 100)
        # Combine: base_score already includes is_new_device/mfa/email signals,
        # so only add anomaly_score (from DB fingerprint analysis) on top.
        total_score = min(100, base_score + anomaly_score + extra_score)
        risk_level = _score_to_level(total_score)
        # Deduplicate reasons across all three phases
        seen: set[str] = set()
        all_reasons: list[str] = []
        for r in base_reasons + anomaly_reasons + extra_reasons:
            if r not in seen:
                seen.add(r)
                all_reasons.append(r)

        requires_mfa = total_score >= 40
        blocked = total_score >= 70

        message_map = {
            "low": "Authentication risk is low. Access granted.",
            "medium": "Moderate risk detected. MFA is recommended.",
            "high": "High risk detected. MFA step-up required.",
            "critical": "Critical risk detected. Access blocked pending review.",
        }

        return RiskAuthResponse(
            risk_score=total_score,
            risk_level=risk_level,
            requires_mfa=requires_mfa,
            blocked=blocked,
            reasons=all_reasons,
            message=message_map[risk_level],
        )
    except BastionError as e:
        return error_response("RISK.AUTH", e.code, e.message)
    except Exception as e:
        return error_response("RISK.AUTH", "RISK_ENGINE_ERROR", internal_message("RISK.AUTH", e))
