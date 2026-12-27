"""Lost licence keys: mail a product's active keys back to the buyer's email.

The answer is the same whether or not the email has licences, so the command
cannot be used to learn who bought what. Each attempt is an audit entry, which
is also the durable rate limit: 3 an hour per email, 10 an hour per IP. The
email is stored only as a hash.
"""

from __future__ import annotations

import hashlib
import html
import logging
from datetime import datetime, timedelta, timezone

from sqlalchemy import func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from models.audit import AuditLog
from models.license import License
from models.user import User
from sales import SalesError
from sales.checkout import sold_product
from sales.fulfilment import _EMAIL_RE, same_domain_reply_to, support_email
from services import audit as audit_svc
from services.email.router import send_email

logger = logging.getLogger(__name__)

COMMAND = "LICENSE.RECOVER"
RESPONSE = {"sent": True, "message": "If that email has licences, we have sent them to it."}
PER_EMAIL_PER_HOUR = 3
PER_IP_PER_HOUR = 10


def _now() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


def _email_hash(email: str) -> str:
    return hashlib.sha256(email.encode()).hexdigest()


async def _over_limit(db: AsyncSession, email_hash: str, ip: str | None) -> bool:
    rows = (await db.execute(
        select(AuditLog.params, AuditLog.ip_address)
        .where(AuditLog.command == COMMAND, AuditLog.created_at >= _now() - timedelta(hours=1))
    )).all()
    by_email = sum(1 for params, _ in rows if isinstance(params, dict) and params.get("email_hash") == email_hash)
    by_ip = sum(1 for _, row_ip in rows if ip and row_ip == ip)
    return by_email >= PER_EMAIL_PER_HOUR or by_ip >= PER_IP_PER_HOUR


def recovery_mail(product_name: str, keys: list[str], support: str = "") -> tuple[str, str, str]:
    name = product_name or "your product"
    subject = f"Your {name} licence keys"
    listed = "\n".join(f"    {k}" for k in keys)
    help_line = f"\n\nNeed help? Write to {support}." if support else ""
    text = (f"You asked for your {name} licence keys.\n\n{listed}\n\n"
            f"Lost a device? Remove it from the licence to free an activation.{help_line}\n")
    help_html = (f'<p>Need help? <a href="mailto:{html.escape(support, quote=True)}">'
                 f"{html.escape(support)}</a></p>") if support else ""
    rows = "".join(f'<p style="font:20px monospace">{html.escape(k)}</p>' for k in keys)
    body = (f"<p>You asked for your {html.escape(name)} licence keys.</p>{rows}"
            f"<p>Lost a device? Remove it from the licence to free an activation.</p>{help_html}")
    return subject, body, text


async def recover_licences(db: AsyncSession, *, email: str, product_slug: str,
                           client_ip: str | None = None) -> dict:
    email = (email or "").strip().lower()
    if len(email) > 255 or not _EMAIL_RE.fullmatch(email):
        raise SalesError("VALIDATION_ERROR", "Invalid email address", 400)
    product, cfg = await sold_product(db, product_slug)
    digest = _email_hash(email)
    limited = await _over_limit(db, digest, client_ip)
    await audit_svc.log_command(db, command=COMMAND, result="denied" if limited else "success",
                                params={"email_hash": digest, "product": product_slug}, ip_address=client_ip)
    await db.commit()
    if limited:
        return RESPONSE
    keys = (await db.execute(
        select(License.key).join(User, License.user_id == User.id)
        .where(func.lower(User.email) == email, License.app_id == product.app_id,
               License.status == "active", License.revoked_at.is_(None),
               or_(License.expires_at.is_(None), License.expires_at > _now()))
        .order_by(License.issued_at)
    )).scalars().all()
    if keys:
        support = support_email(cfg)
        sender = cfg.get("mail_from") or None
        subject, body, text = recovery_mail(product.name, list(keys), support)
        sent = await send_email(to=email, subject=subject, html=body, text=text,
                                from_addr=sender, reply_to=same_domain_reply_to(sender, support))
        if not sent.success:
            logger.error("recovery_email_failed provider=%s", sent.provider)
    return RESPONSE
