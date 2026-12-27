"""In-app feedback: FEEDBACK.SUBMIT (public, called by the apps) and FEEDBACK.LIST (admin).

Works with or without the sales module. Per-IP limits come from the command
rate limiter. The licence key is never stored: only its SHA-256, and the
licence id when the key is real and belongs to the product.
"""

from __future__ import annotations

import hashlib
import hmac
import html as _html
import inspect
import logging
import re
import uuid
from urllib.parse import quote as _url_quote

from sqlalchemy import select

from config import get_settings
from models.feedback import Feedback
from models.license import License
from models.product import Product
from sales.launch_offer import offer_status
from utils.errors import BastionError

logger = logging.getLogger(__name__)

KINDS = ("survey", "issue")
MAX_MESSAGE = 4000
_KEY_IN_TEXT = re.compile(r"\b[A-Za-z0-9]{2,16}(?:[\s\-\u2010-\u2015]?[A-Za-z0-9]{4}){3,6}\b")


def _scrub_key(m: re.Match) -> str:
    """Keys mix letters and digits; plain words in a row do not."""
    text = m.group(0)
    return "[licence key removed]" if sum(c.isdigit() for c in text) >= 2 else text
_EMAIL_RE = re.compile(r"^[^\s@]{1,64}@[^\s@]{1,190}\.[^\s@]{1,63}$")
_CTRL_RE = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")
_VERSION_RE = re.compile(r"^[A-Za-z0-9._+\-]{1,64}$")
_SLUG_RE = re.compile(r"^[a-z0-9][a-z0-9_-]{0,127}$")


class FeedbackError(BastionError):
    def __init__(self, code: str, message: str, status: int = 400):
        super().__init__(code, message, status)


def _key_fp(key: str) -> str:
    return hashlib.sha256(key.encode()).hexdigest()


def _ip_hash(ip: str | None) -> str | None:
    if not ip:
        return None
    k = hmac.new(get_settings().jwt_secret.encode(), b"bastionary/feedback-ip/v1", hashlib.sha256).digest()
    return hmac.new(k, ip.encode(), hashlib.sha256).hexdigest()


def _validate(product_slug, kind, rating, message, app_version, contact_email, license_key) -> dict:
    slug = str(product_slug or "").strip().lower()
    if not _SLUG_RE.fullmatch(slug):
        raise FeedbackError("VALIDATION_ERROR", "Invalid product_slug", 422)
    if kind not in KINDS:
        raise FeedbackError("VALIDATION_ERROR", "kind must be 'survey' or 'issue'", 422)
    if rating is not None:
        if isinstance(rating, bool) or not isinstance(rating, int) or not 1 <= rating <= 5:
            raise FeedbackError("VALIDATION_ERROR", "rating must be an integer from 1 to 5", 422)
    msg = _CTRL_RE.sub("", str(message or "")).strip()
    if len(msg) > MAX_MESSAGE:
        raise FeedbackError("VALIDATION_ERROR", f"message must be at most {MAX_MESSAGE} characters", 422)
    if not msg and rating is None:
        raise FeedbackError("VALIDATION_ERROR", "Provide a rating or a message", 422)
    if kind == "issue" and not msg:
        raise FeedbackError("VALIDATION_ERROR", "An issue report needs a message", 422)
    ver = None
    if app_version not in (None, ""):
        ver = str(app_version).strip()
        if not _VERSION_RE.fullmatch(ver):
            raise FeedbackError("VALIDATION_ERROR", "Invalid app_version", 422)
    email = None
    if contact_email not in (None, ""):
        email = str(contact_email).strip().lower()
        if not _EMAIL_RE.fullmatch(email):
            raise FeedbackError("VALIDATION_ERROR", "Invalid contact email", 422)
    key = None
    if license_key not in (None, ""):
        key = str(license_key).strip()
        if len(key) > 64 or _CTRL_RE.search(key):
            raise FeedbackError("VALIDATION_ERROR", "Invalid licence key", 422)
    return {"slug": slug, "kind": kind, "rating": rating, "message": msg,
            "app_version": ver, "email": email, "key": key}


async def _send_notice(row: Feedback, redact: str | None, send_email=None) -> None:
    to = (get_settings().feedback_notify_email or "").strip()
    if not to:
        return
    msg = row.message
    if redact:
        msg = msg.replace(redact, "[licence key removed]")
    head = f"{row.product_slug} {row.kind}" + (f" rating {row.rating}/5" if row.rating else "")
    contact = row.contact_email or "-"
    text = (f"New {head}\nVersion: {row.app_version or '-'}\nContact: {contact}\n"
            f"Id: {row.id}\n\n{msg[:1500]}")
    contact_html = (f'Contact: <a href="mailto:{_html.escape(_url_quote(contact, safe="@"), quote=True)}">{_html.escape(contact, quote=True)}</a>'
                    if row.contact_email else "Contact: -")
    body_lines = _html.escape(text).splitlines()
    for i, line in enumerate(body_lines):
        if line.startswith("Contact: "):
            body_lines[i] = contact_html
            break
    html = "<br>".join(body_lines)
    if send_email is None:
        from services.email.router import send_email
    try:
        res = send_email(to=to, subject=f"[Bastionary feedback] {row.product_slug} {row.kind}",
                         html=html, text=text)
        if inspect.isawaitable(res):
            await res
    except Exception:  # noqa: BLE001 - the submission is stored; mail is best effort
        logger.warning("feedback notice email failed for %s", row.id)


async def submit_feedback(db, *, product_slug, kind, rating=None, message="", app_version=None,
                          license_key=None, contact_email=None, client_ip=None, ip=None,
                          send_email=None) -> dict:
    ip = client_ip or ip
    v = _validate(product_slug, kind, rating, message, app_version, contact_email, license_key)
    product = (await db.execute(select(Product).where(Product.slug == v["slug"]))).scalar_one_or_none()
    if product is None:
        # Same answer as a stored row, so the command cannot list which products exist.
        return {"received": True, "id": str(uuid.uuid4()),
                "launch_offer": await offer_status(db, product_slug=v["slug"])}

    kfp = _key_fp(v["key"]) if v["key"] else None

    license_id = None
    if v["key"]:
        lic = (await db.execute(select(License.id, License.app_id).where(License.key == v["key"]))).first()
        if lic and lic.app_id == product.app_id:
            license_id = lic.id

    message = _KEY_IN_TEXT.sub(_scrub_key, v["message"])
    row = Feedback(product_slug=v["slug"], kind=v["kind"], rating=v["rating"], message=message,
                   app_version=v["app_version"], license_id=license_id, key_hash=kfp,
                   contact_email=v["email"], ip_hash=_ip_hash(ip))
    db.add(row)
    await db.flush()
    await _send_notice(row, v["key"], send_email)
    return {"received": True, "id": row.id,
            "launch_offer": await offer_status(db, product_slug=v["slug"])}


async def list_feedback(db, *, product_slug=None, kind=None, limit=50, offset=0) -> dict:
    q = select(Feedback).order_by(Feedback.created_at.desc(), Feedback.id)
    if product_slug:
        q = q.where(Feedback.product_slug == product_slug)
    if kind:
        q = q.where(Feedback.kind == kind)
    rows = (await db.execute(q.limit(limit).offset(offset))).scalars().all()
    return {"items": [{
        "id": r.id, "product_slug": r.product_slug, "kind": r.kind, "rating": r.rating,
        "message": r.message, "app_version": r.app_version, "license_id": r.license_id,
        "contact_email": r.contact_email, "status": r.status,
        "created_at": r.created_at.isoformat() if r.created_at else None,
    } for r in rows], "limit": limit, "offset": offset}
