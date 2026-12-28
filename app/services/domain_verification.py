"""Domain verification — verify domain ownership for auto-join and SSO routing."""

import logging
import secrets
from datetime import UTC, datetime

from models.organization import Organization
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from utils.errors import NotFoundError

logger = logging.getLogger("bastion.domain_verification")


async def _dns_txt_lookup(domain: str) -> list[str]:
    """Perform an async DNS TXT lookup for *domain*.

    Returns a flat list of TXT record strings.  Returns [] on any failure
    so callers can treat DNS errors as "not yet verified".
    """
    try:
        import dns.asyncresolver  # dnspython
        answers = await dns.asyncresolver.resolve(domain, "TXT")
        records = []
        for rdata in answers:
            for string in rdata.strings:
                try:
                    records.append(string.decode("utf-8", errors="replace"))
                except Exception:
                    logger.debug("ignored error", exc_info=True)
        return records
    except Exception:
        logger.debug("dns_txt_lookup_failed domain=%s", domain)
        return []


async def create_verification(db: AsyncSession, org_id: str, domain: str) -> dict:
    """Create a domain verification challenge. Returns TXT record to add."""
    result = await db.execute(select(Organization).where(Organization.id == org_id))
    org = result.scalar_one_or_none()
    if not org:
        raise NotFoundError("Organization", org_id)

    token = secrets.token_hex(16)
    txt_record = f"bastion-verify={token}"

    meta = org.metadata_json or {}
    meta.setdefault("domain_verifications", {})[domain] = {
        "token": token,
        "txt_record": txt_record,
        "status": "pending",
        "created_at": datetime.now(UTC).replace(tzinfo=None).isoformat(),
    }
    org.metadata_json = meta
    await db.flush()

    return {
        "domain": domain,
        "txt_record": txt_record,
        "instruction": f"Add a TXT record to {domain} with value: {txt_record}",
        "status": "pending",
    }


async def check_verification(db: AsyncSession, org_id: str, domain: str) -> dict:
    """Check if domain verification TXT record exists via live DNS lookup.

    Attempts a real TXT record lookup.  If the expected record is found the
    domain status is updated to "verified" in the DB.  If dnspython is not
    installed or the lookup fails the existing status is returned unchanged.
    """
    result = await db.execute(select(Organization).where(Organization.id == org_id))
    org = result.scalar_one_or_none()
    if not org:
        raise NotFoundError("Organization", org_id)

    meta = org.metadata_json or {}
    verifications = meta.get("domain_verifications", {})
    verification = verifications.get(domain)
    if not verification:
        raise NotFoundError("Domain verification", domain)

    # Already verified — nothing to do
    if verification.get("status") == "verified":
        return {
            "domain": domain,
            "status": "verified",
            "txt_record": verification["txt_record"],
        }

    expected = verification["txt_record"]  # e.g. "bastion-verify=<token>"
    txt_records = await _dns_txt_lookup(domain)
    dns_verified = any(expected in rec for rec in txt_records)

    if dns_verified:
        verifications[domain]["status"] = "verified"
        verifications[domain]["verified_at"] = datetime.now(UTC).replace(tzinfo=None).isoformat()
        # Also promote into the verified_domains list
        verified_domains = meta.get("verified_domains", [])
        if domain not in verified_domains:
            verified_domains.append(domain)
        meta["verified_domains"] = verified_domains
        meta["domain_verifications"] = verifications
        org.metadata_json = meta
        await db.flush()
        logger.info("domain_verified org_id=%s domain=%s", org_id, domain)

    return {
        "domain": domain,
        "status": "verified" if dns_verified else verification["status"],
        "txt_record": expected,
        "dns_checked": True,
    }


async def mark_verified(db: AsyncSession, org_id: str, domain: str) -> dict:
    """Admin: Manually mark a domain as verified."""
    result = await db.execute(select(Organization).where(Organization.id == org_id))
    org = result.scalar_one_or_none()
    if not org:
        raise NotFoundError("Organization", org_id)

    meta = org.metadata_json or {}
    verifications = meta.get("domain_verifications", {})
    if domain not in verifications:
        verifications[domain] = {}
    verifications[domain]["status"] = "verified"
    verifications[domain]["verified_at"] = datetime.now(UTC).replace(tzinfo=None).isoformat()
    meta["domain_verifications"] = verifications

    # Add to verified domains list
    verified_domains = meta.get("verified_domains", [])
    if domain not in verified_domains:
        verified_domains.append(domain)
    meta["verified_domains"] = verified_domains

    org.metadata_json = meta
    await db.flush()

    return {"domain": domain, "status": "verified"}


async def get_org_for_domain(db: AsyncSession, email_domain: str) -> str | None:
    """Find which org owns a verified domain (for auto-join routing)."""
    result = await db.execute(select(Organization))
    orgs = result.scalars().all()

    for org in orgs:
        meta = org.metadata_json or {}
        verified = meta.get("verified_domains", [])
        if email_domain in verified:
            return org.id

    return None
