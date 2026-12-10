"""Infrastructure manager — CERT, NETWORK namespace operations.

SECRET.* operations live in service_manager.py alongside ServiceConfig.
This module handles:
  - CERT.ISSUE / CERT.RENEW / CERT.LIST  (TLS certificates via ACME or self-signed)
  - NETWORK.CREATE / NETWORK.DELETE / NETWORK.LIST  (virtual network namespaces)
"""
import base64
import hashlib
import logging
import os
import re
import subprocess
from datetime import datetime, timezone, timedelta

from cryptography.fernet import Fernet
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from models.service import CertRecord, NetworkNamespace
from utils.errors import BastionError, ConflictError, NotFoundError

logger = logging.getLogger("bastion.infra_manager")


# ── Fernet (shared with service_manager) ────────────────────────────────────

def _get_fernet() -> Fernet:
    raw = os.environ.get("BASTION_SERVICE_ENCRYPTION_KEY") or os.environ.get("BASTION_JWT_SECRET", "")
    if not raw:
        raise BastionError("CONFIG_ERROR", "No encryption key for infra manager")
    key_bytes = hashlib.sha256(raw.encode()).digest()
    return Fernet(base64.urlsafe_b64encode(key_bytes))


def _encrypt(value: str) -> str:
    return _get_fernet().encrypt(value.encode()).decode()


def _decrypt(token: str) -> str:
    from cryptography.fernet import InvalidToken
    try:
        return _get_fernet().decrypt(token.encode()).decode()
    except InvalidToken:
        raise BastionError("DECRYPT_ERROR", "Failed to decrypt value")


# ── CERT helpers ─────────────────────────────────────────────────────────────

def _generate_self_signed(domain: str) -> tuple[str, str]:
    """Return (cert_pem, key_pem) as strings for a self-signed cert."""
    try:
        from cryptography import x509
        from cryptography.x509.oid import NameOID
        from cryptography.hazmat.primitives import hashes, serialization
        from cryptography.hazmat.primitives.asymmetric import rsa
        key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
        subject = issuer = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, domain)])
        cert = (
            x509.CertificateBuilder()
            .subject_name(subject)
            .issuer_name(issuer)
            .public_key(key.public_key())
            .serial_number(x509.random_serial_number())
            .not_valid_before(datetime.now(timezone.utc))
            .not_valid_after(datetime.now(timezone.utc) + timedelta(days=90))
            .add_extension(
                x509.SubjectAlternativeName([x509.DNSName(domain)]),
                critical=False,
            )
            .sign(key, hashes.SHA256())
        )
        cert_pem = cert.public_bytes(serialization.Encoding.PEM).decode()
        key_pem = key.private_bytes(
            serialization.Encoding.PEM,
            serialization.PrivateFormat.TraditionalOpenSSL,
            serialization.NoEncryption(),
        ).decode()
        return cert_pem, key_pem
    except ImportError:
        raise BastionError("MISSING_DEP", "cryptography package required for cert issuance")


async def cert_issue(
    db: AsyncSession,
    domain: str,
    use_acme: bool = False,
    contact_email: str | None = None,
    auto_renew: bool = True,
) -> dict:
    """Issue a TLS certificate. Uses ACME if use_acme=True, else self-signed."""
    existing = await db.execute(select(CertRecord).where(CertRecord.domain == domain))
    record = existing.scalars().first()
    if record:
        raise ConflictError(f"Certificate for '{domain}' already exists. Use CERT.RENEW to update.")

    if use_acme:
        # Attempt ACME issuance (requires acme library + HTTP-01 challenge setup)
        try:
            cert_pem, key_pem, expires_at = await _acme_issue(domain, contact_email)
            issuer = "letsencrypt"
        except Exception as e:
            logger.warning("acme_issue_failed domain=%s err=%s — falling back to self-signed", domain, e)
            cert_pem, key_pem = _generate_self_signed(domain)
            issuer = "self-signed"
            expires_at = datetime.now(timezone.utc) + timedelta(days=90)
    else:
        cert_pem, key_pem = _generate_self_signed(domain)
        issuer = "self-signed"
        expires_at = datetime.now(timezone.utc) + timedelta(days=90)

    record = CertRecord(
        domain=domain,
        encrypted_cert_pem=_encrypt(cert_pem),
        encrypted_key_pem=_encrypt(key_pem),
        issuer=issuer,
        expires_at=expires_at,
        auto_renew=auto_renew,
    )
    db.add(record)
    await db.flush()
    return {
        "domain": domain,
        "issuer": issuer,
        "expires_at": expires_at.isoformat(),
        "auto_renew": auto_renew,
    }


async def _acme_issue(domain: str, email: str | None) -> tuple[str, str, datetime]:
    """Try ACME HTTP-01 issuance. Raises if acme lib not installed or challenge fails."""
    raise BastionError("ACME_NOT_CONFIGURED", "ACME issuance requires acme client setup + HTTP-01 challenge handler. Use use_acme=false for self-signed.")


async def cert_renew(db: AsyncSession, domain: str) -> dict:
    """Renew (replace) an existing certificate."""
    existing = await db.execute(select(CertRecord).where(CertRecord.domain == domain))
    record = existing.scalars().first()
    if not record:
        raise NotFoundError("CertRecord", domain)

    if record.issuer == "letsencrypt":
        try:
            cert_pem, key_pem, expires_at = await _acme_issue(domain, None)
        except BastionError:
            cert_pem, key_pem = _generate_self_signed(domain)
            expires_at = datetime.now(timezone.utc) + timedelta(days=90)
            record.issuer = "self-signed"
    else:
        cert_pem, key_pem = _generate_self_signed(domain)
        expires_at = datetime.now(timezone.utc) + timedelta(days=90)

    record.encrypted_cert_pem = _encrypt(cert_pem)
    record.encrypted_key_pem = _encrypt(key_pem)
    record.expires_at = expires_at
    await db.flush()
    return {"domain": domain, "issuer": record.issuer, "expires_at": expires_at.isoformat(), "renewed": True}


async def cert_list(db: AsyncSession) -> list[dict]:
    """List all certs with expiry dates (no private key material returned)."""
    result = await db.execute(select(CertRecord).order_by(CertRecord.domain))
    now = datetime.now(timezone.utc)
    out = []
    for r in result.scalars().all():
        exp = r.expires_at
        if exp and exp.tzinfo is None:
            exp = exp.replace(tzinfo=timezone.utc)
        days_until_expiry = (exp - now).days if exp else None
        out.append({
            "domain": r.domain,
            "issuer": r.issuer,
            "expires_at": r.expires_at.isoformat() if r.expires_at else None,
            "days_until_expiry": days_until_expiry,
            "auto_renew": r.auto_renew,
            "issued_at": r.issued_at.isoformat() if r.issued_at else None,
        })
    return out


# ── NETWORK namespaces ────────────────────────────────────────────────────────

# A name is passed to `ip netns` as an argument: it must not look like an
# option or a path.
_NETNS_NAME = re.compile(r"[a-z0-9_][a-z0-9_-]{0,31}")


def _create_netns_os(name: str) -> bool:
    """Attempt to create a Linux network namespace. Returns True if successful."""
    if os.name == "nt":
        return False  # Windows: advisory only
    if not _NETNS_NAME.fullmatch(name or ""):
        raise BastionError("VALIDATION_ERROR", "Invalid network namespace name")
    try:
        result = subprocess.run(["ip", "netns", "add", name], capture_output=True, timeout=5)
        return result.returncode == 0
    except (FileNotFoundError, subprocess.TimeoutExpired):
        return False


def _delete_netns_os(name: str) -> bool:
    if os.name == "nt":
        return False
    if not _NETNS_NAME.fullmatch(name or ""):
        return False
    try:
        result = subprocess.run(["ip", "netns", "delete", name], capture_output=True, timeout=5)
        return result.returncode == 0
    except (FileNotFoundError, subprocess.TimeoutExpired):
        return False


async def network_create(
    db: AsyncSession,
    name: str,
    cidr: str | None = None,
    metadata: dict | None = None,
) -> dict:
    existing = await db.execute(select(NetworkNamespace).where(NetworkNamespace.name == name))
    if existing.scalars().first():
        raise ConflictError(f"Network namespace '{name}' already exists")

    os_created = _create_netns_os(name)
    ns = NetworkNamespace(name=name, cidr=cidr, extra_metadata=metadata)
    db.add(ns)
    await db.flush()
    return {"name": name, "cidr": cidr, "os_namespace_created": os_created}


async def network_delete(db: AsyncSession, name: str) -> dict:
    result = await db.execute(select(NetworkNamespace).where(NetworkNamespace.name == name))
    ns = result.scalars().first()
    if not ns:
        raise NotFoundError("NetworkNamespace", name)
    _delete_netns_os(name)
    await db.delete(ns)
    return {"deleted": name}


async def network_list(db: AsyncSession) -> list[dict]:
    result = await db.execute(select(NetworkNamespace).order_by(NetworkNamespace.name))
    return [
        {"name": n.name, "cidr": n.cidr, "metadata": n.extra_metadata, "created_at": n.created_at.isoformat()}
        for n in result.scalars().all()
    ]
