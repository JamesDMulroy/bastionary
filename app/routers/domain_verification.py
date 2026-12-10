"""Domain verification routes — create, check, and mark org domains as verified.

Wires up the real async service in services/domain_verification.py and also
exposes a DNS-lookup-based verification endpoint for the classic
`verify_domain` (domain + txt_record) call that desktop clients may use.

TODO: Factor Pydantic models into app/schemas/domain_verification.py.
"""

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession

from database import get_db
from middleware.auth import require_superadmin, require_user
from models.user import User
from utils.errors import BastionError, error_response, success_response
import services.domain_verification as domain_svc

router = APIRouter(prefix="/domain-verification", tags=["domain-verification", "sso"])


# ── Pydantic v2 models (TODO: move to app/schemas/domain_verification.py) ──


class CreateVerificationParams(BaseModel):
    org_id: str = Field(..., min_length=1, max_length=36)
    domain: str = Field(..., min_length=1, max_length=255)


class CheckVerificationParams(BaseModel):
    org_id: str = Field(..., min_length=1, max_length=36)
    domain: str = Field(..., min_length=1, max_length=255)


class MarkVerifiedParams(BaseModel):
    org_id: str = Field(..., min_length=1, max_length=36)
    domain: str = Field(..., min_length=1, max_length=255)


class VerifyDnsParams(BaseModel):
    domain: str = Field(..., min_length=1, max_length=255)
    txt_record: str = Field(..., min_length=1, max_length=512)


# ── Routes ────────────────────────────────────────────────────────────────────


@router.post("/create")
async def create_verification(
    body: CreateVerificationParams,
    user: User = Depends(require_user),
    db: AsyncSession = Depends(get_db),
):
    """Create a domain verification challenge. Returns the TXT record to add."""
    try:
        result = await domain_svc.create_verification(db, body.org_id, body.domain)
        return success_response("DOMAIN_VERIFICATION.CREATE", result)
    except BastionError as e:
        return error_response("DOMAIN_VERIFICATION.CREATE", e.code, e.message)


@router.post("/check")
async def check_verification(
    body: CheckVerificationParams,
    user: User = Depends(require_user),
    db: AsyncSession = Depends(get_db),
):
    """Check the status of an outstanding domain verification challenge."""
    try:
        result = await domain_svc.check_verification(db, body.org_id, body.domain)
        return success_response("DOMAIN_VERIFICATION.CHECK", result)
    except BastionError as e:
        return error_response("DOMAIN_VERIFICATION.CHECK", e.code, e.message)


@router.post("/mark-verified")
async def mark_verified(
    body: MarkVerifiedParams,
    admin: User = Depends(require_superadmin),
    db: AsyncSession = Depends(get_db),
):
    """Admin: manually mark a domain as verified."""
    try:
        result = await domain_svc.mark_verified(db, body.org_id, body.domain)
        return success_response("DOMAIN_VERIFICATION.MARK_VERIFIED", result)
    except BastionError as e:
        return error_response("DOMAIN_VERIFICATION.MARK_VERIFIED", e.code, e.message)


@router.post("/verify-dns")
async def verify_dns(
    body: VerifyDnsParams,
    user: User = Depends(require_user),
):
    """Verify a domain by looking up a TXT record live.

    This mirrors the original Flask `verify_domain` call — it does a live DNS
    TXT lookup and returns success if the given txt_record is present. Uses
    `dnspython` if available; returns DNS_UNAVAILABLE if not installed so the
    router still imports cleanly on systems without that optional dependency.
    """
    try:
        try:
            import dns.resolver  # type: ignore
        except ImportError:
            return error_response(
                "DOMAIN_VERIFICATION.VERIFY_DNS",
                "DNS_UNAVAILABLE",
                "dnspython is not installed on the server",
            )

        try:
            answers = dns.resolver.resolve(body.domain, "TXT")
        except dns.resolver.NoAnswer:
            return error_response(
                "DOMAIN_VERIFICATION.VERIFY_DNS",
                "NO_TXT_RECORDS",
                "No TXT records found for the domain",
            )
        except dns.resolver.NXDOMAIN:
            return error_response(
                "DOMAIN_VERIFICATION.VERIFY_DNS",
                "NXDOMAIN",
                "Domain does not exist",
            )
        except dns.resolver.Timeout:
            return error_response(
                "DOMAIN_VERIFICATION.VERIFY_DNS",
                "DNS_TIMEOUT",
                "DNS query timed out",
            )

        expected = body.txt_record.encode()
        for answer in answers:
            for txt_string in getattr(answer, "strings", []) or []:
                if expected == txt_string or body.txt_record in txt_string.decode(errors="ignore"):
                    return success_response(
                        "DOMAIN_VERIFICATION.VERIFY_DNS",
                        {"status": "verified", "domain": body.domain},
                    )

        return error_response(
            "DOMAIN_VERIFICATION.VERIFY_DNS",
            "TXT_NOT_FOUND",
            "TXT record not found for the domain",
        )
    except BastionError as e:
        return error_response("DOMAIN_VERIFICATION.VERIFY_DNS", e.code, e.message)
