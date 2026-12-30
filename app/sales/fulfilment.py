"""Turn a paid Stripe checkout into one licence, emailed to the buyer.

Called from the signed webhook only. Each checkout session yields at most one
licence: the session id is recorded in processed_webhook_events in the same
transaction as the licence, so a retried or replayed event does nothing.
"""

from __future__ import annotations

import html
import logging
import re
import secrets

from models.processed_webhook_event import ProcessedWebhookEvent
from models.user import User
from services.email.router import send_email
from services.license import create_license
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession
from utils.security import hash_password

from config import get_settings
from sales import SalesError
from sales.checkout import sold_product
from sales.downloads import record_checkout

logger = logging.getLogger(__name__)

_PROVIDER = "stripe-checkout"
_EMAIL_RE = re.compile(r"^[^@\s]{1,64}@[^@\s]{1,190}\.[^@\s]{1,63}$")


def buyer_email(session: dict) -> str | None:
    details = session.get("customer_details") or {}
    email = (details.get("email") if isinstance(details, dict) else None) or session.get("customer_email")
    if not isinstance(email, str):
        return None
    email = email.strip().lower()
    return email if len(email) <= 255 and _EMAIL_RE.fullmatch(email) else None


def is_settled(session: dict) -> bool:
    """Paid, or a fully discounted order that Stripe completed without payment."""
    return (session.get("mode") == "payment" and session.get("status") == "complete"
            and session.get("payment_status") in ("paid", "no_payment_required"))


def _mode_matches_key(session: dict) -> bool:
    """A test-mode order never issues a licence under a live key, nor the reverse."""
    key = get_settings().stripe_secret_key or ""
    if not key.startswith(("sk_live_", "rk_live_", "sk_test_", "rk_test_")):
        return False  # no usable key: fail closed rather than guess the mode
    return bool(session.get("livemode")) == ("_live_" in key)


async def resolve_buyer(db: AsyncSession, email: str) -> User:
    """The user with this email, or a new one with no usable password.

    The buyer can take the account over later by proving the email (reset link).
    """
    user = (await db.execute(select(User).where(func.lower(User.email) == email))).scalars().first()
    if user is not None:
        return user
    user = User(email=email, username=f"buyer-{secrets.token_hex(8)}",
                password_hash=hash_password(secrets.token_urlsafe(32)),
                email_verified=False, metadata_json={"source": "licence_sale"})
    db.add(user)
    await db.flush()
    return user


def licence_mail(product_name: str, key: str, support_email: str = "", *, paid: bool = True) -> tuple[str, str, str]:
    name = product_name or "your product"
    subject = f"Your {name} licence key"
    thanks = f"Thank you for buying {name}." if paid else f"Here is your free {name} licence."
    help_line = f"\n\nNeed help? Write to {support_email}." if support_email else ""
    text = f"{thanks}\n\nYour licence key:\n\n    {key}\n\nKeep this email: the key is how you activate {name}.{help_line}\n"
    help_html = (f'<p>Need help? <a href="mailto:{html.escape(support_email, quote=True)}">'
                 f"{html.escape(support_email)}</a></p>") if support_email else ""
    body = (f"<p>{html.escape(thanks)}</p><p>Your licence key:</p>"
            f'<p style="font:20px monospace">{html.escape(key)}</p>'
            f"<p>Keep this email: the key is how you activate {html.escape(name)}.</p>{help_html}")
    return subject, body, text


def support_email(cfg: dict) -> str:
    hosted = cfg.get("hosted_return")
    value = hosted.get("support_email", "") if isinstance(hosted, dict) else ""
    return value if isinstance(value, str) else ""


def same_domain_reply_to(sender: str | None, support: str) -> str | None:
    """Reply-To only on the sender's own domain.

    A Reply-To on another domain looks like spoofing to spam filters (a
    reply-to spoofing rule), so otherwise the support address is only named in the body.
    """
    if not sender or not support:
        return None
    sender_domain = sender.rsplit("@", 1)[-1].rstrip(">").strip().lower()
    return support if support.rsplit("@", 1)[-1].lower() == sender_domain else None


async def deliver_licence(db: AsyncSession, product, cfg: dict, email: str, *, tier: str,
                          metadata: dict, paid: bool = True) -> str:
    """Create a licence for the email's user and mail the key. Returns the licence id.

    A failed email raises EMAIL_FAILED, so the caller's transaction rolls back:
    a licence nobody was told about is worse than asking them to try again.
    """
    user = await resolve_buyer(db, email)
    max_act = cfg.get("max_activations", 3)
    lic = await create_license(
        db, app_id=product.app_id, user_id=user.id, tier=tier, license_type="standard",
        max_activations=max_act if type(max_act) is int and 1 <= max_act <= 1000 else 3,
        metadata=metadata,
    )
    support = support_email(cfg)
    sender = cfg.get("mail_from") or None
    subject, body, text = licence_mail(product.name, lic.key, support, paid=paid)
    sent = await send_email(to=email, subject=subject, html=body, text=text,
                            from_addr=sender, reply_to=same_domain_reply_to(sender, support))
    if not sent.success:
        logger.error("licence_email_failed provider=%s", sent.provider)
        raise SalesError("EMAIL_FAILED", "The licence email could not be sent", 503)
    return lic.id


async def fulfil_checkout(db: AsyncSession, session: dict) -> str:
    """Handle one checkout.session.completed object. Returns what happened."""
    session_id = session.get("id")
    metadata = session.get("metadata") or {}
    slug = metadata.get("product_slug") if isinstance(metadata, dict) else None
    if not isinstance(session_id, str) or not isinstance(slug, str):
        return "ignored"  # not one of ours
    if not is_settled(session):
        return "unpaid"
    try:
        product, cfg = await sold_product(db, slug)
    except SalesError:
        logger.error("licence_sale_unknown_product")
        return "ignored"
    if not _mode_matches_key(session):
        logger.error("licence_sale_mode_mismatch")
        return "ignored"
    if session.get("payment_status") == "no_payment_required" and not cfg.get("allow_free_checkout"):
        logger.warning("licence_sale_free_checkout_refused")
        return "unpaid"
    email = buyer_email(session)
    if email is None:
        raise SalesError("VALIDATION_ERROR", "Checkout has no usable buyer email", 400)

    try:
        async with db.begin_nested():
            db.add(ProcessedWebhookEvent(provider=_PROVIDER, event_id=session_id))
            await db.flush()
    except IntegrityError:
        return "duplicate"

    license_id = await deliver_licence(db, product, cfg, email, tier=str(cfg.get("tier", "standard")),
                                       metadata={"source": "licence_sale", "product_slug": slug})
    record_checkout(db, session_id=session_id, license_id=license_id, product_slug=slug)
    await db.flush()
    return "issued"
