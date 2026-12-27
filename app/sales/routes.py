"""HTTP routes for licence sales: the Stripe webhook and the hosted thank-you page.

Both answer 404 when sales are off, so a server that sells nothing shows nothing.
"""

from __future__ import annotations

import html
import logging
import re
import time

from fastapi import APIRouter, Depends, Query, Request
from fastapi.responses import HTMLResponse, JSONResponse
from sqlalchemy.ext.asyncio import AsyncSession

from database import get_db
from middleware.command_rate_limiter import _hit_shared
from utils.client_ip import get_client_ip
from sales import SalesError, product_config, sales_on
from sales import stripe_api
from sales.checkout import hosted_return
from sales.fulfilment import fulfil_checkout, is_settled
from sales.refunds import revoke_refunded

logger = logging.getLogger(__name__)

webhook_router = APIRouter(tags=["sales"])
page_router = APIRouter(tags=["sales"])

_FULFIL_EVENTS = ("checkout.session.completed", "checkout.session.async_payment_succeeded")
_REFUND_EVENTS = ("charge.refunded",)
_SESSION_RE = re.compile(r"^cs_(test_|live_)?[A-Za-z0-9]{1,200}$")
_MAX_BODY = 256 * 1024
_THANKS_PER_MINUTE = 20  # each view costs one Stripe API call


@webhook_router.post("/webhook/stripe", include_in_schema=False)
async def stripe_webhook(request: Request, db: AsyncSession = Depends(get_db)):
    if not sales_on():
        return JSONResponse({"error": "not found"}, status_code=404)
    declared = request.headers.get("content-length", "")
    if declared and (not (declared.isascii() and declared.isdigit()) or int(declared) > _MAX_BODY):
        return JSONResponse({"error": "too large"}, status_code=413)
    # A chunked body declares no length, so count while reading.
    chunks, size = [], 0
    async for chunk in request.stream():
        size += len(chunk)
        if size > _MAX_BODY:
            return JSONResponse({"error": "too large"}, status_code=413)
        chunks.append(chunk)
    payload = b"".join(chunks)
    try:
        event = stripe_api.verify_webhook(payload, request.headers.get("stripe-signature", ""))
    except SalesError as exc:
        return JSONResponse({"error": exc.code}, status_code=exc.status)
    kind = event.get("type")
    if kind not in _FULFIL_EVENTS and kind not in _REFUND_EVENTS:
        return {"received": True}
    obj = (event.get("data") or {}).get("object")
    if not isinstance(obj, dict):
        return JSONResponse({"error": "VALIDATION_ERROR"}, status_code=400)
    handler = revoke_refunded if kind in _REFUND_EVENTS else fulfil_checkout
    try:
        outcome = await handler(db, obj)
    except SalesError as exc:
        # Non-2xx makes Stripe retry; get_db rolls the transaction back.
        await db.rollback()
        return JSONResponse({"error": exc.code}, status_code=exc.status)
    logger.info("licence_sale_webhook outcome=%s", outcome)
    return {"received": True}


_HEADERS = {
    "Cache-Control": "no-store",
    "Referrer-Policy": "no-referrer",
    "X-Frame-Options": "DENY",
    "Content-Security-Policy": ("default-src 'none'; style-src 'unsafe-inline'; base-uri 'none'; "
                                "frame-ancestors 'none'; form-action 'none'"),
}


def _page(heading: str, message: str, *, status: int = 200, cfg: dict | None = None,
          refresh: bool = False) -> HTMLResponse:
    cfg = cfg or {}
    name = html.escape(cfg.get("display_name") or "Bastionary")
    accent = cfg.get("accent_color", "#4f46e5")
    back = cfg.get("back_url")
    support = cfg.get("support_email", "")
    back_html = f'<a href="{html.escape(back, quote=True)}">Back to {name}</a>' if back else ""
    support_html = (f'<p class="s">Need help? <a href="mailto:{html.escape(support, quote=True)}">'
                    f"{html.escape(support)}</a></p>") if support else ""
    meta = '<meta http-equiv="refresh" content="15">' if refresh else ""
    doc = f"""<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">{meta}<title>{html.escape(heading)}</title>
<style>body{{margin:0;background:#0f1117;color:#e7e9ee;font:16px/1.55 system-ui,sans-serif;display:grid;place-items:center;min-height:100vh}}
main{{box-sizing:border-box;width:min(560px,92vw);padding:40px;background:#181b23;border-radius:16px;border-top:5px solid {accent}}}
h1{{font-size:28px;line-height:1.2;margin:0 0 14px}}a{{color:{accent}}}.s{{font-size:14px;color:#9aa1b0;margin-top:28px}}</style>
</head><body><main><h1>{html.escape(heading)}</h1><p>{html.escape(message)}</p>{back_html}{support_html}</main></body></html>"""
    return HTMLResponse(doc, status_code=status, headers=_HEADERS)


def _unknown() -> HTMLResponse:
    return _page("Unknown or expired link", "Use the link in your purchase email or contact support.", status=404)


@page_router.get("/thanks", response_class=HTMLResponse, include_in_schema=False)
async def thanks(request: Request, session_id: str = Query("", max_length=255)):
    if not sales_on() or not _SESSION_RE.fullmatch(session_id):
        return _unknown()
    allowed, _, _ = _hit_shared(f"thanks:{get_client_ip(request)}", time.time(), 60, _THANKS_PER_MINUTE)
    if not allowed:
        return _page("Too many requests", "Please wait a minute and refresh this page.", status=429)
    try:
        session = await stripe_api.retrieve_checkout_session(session_id)
    except SalesError:
        # The session id is a bearer capability: never log it or echo Stripe's reply.
        return _unknown()
    meta = session.get("metadata") or {}
    slug = meta.get("product_slug") if isinstance(meta, dict) else None
    if session.get("id") != session_id or not isinstance(slug, str):
        return _unknown()
    try:
        cfg = hosted_return(product_config(slug))
    except SalesError:
        return _unknown()
    if is_settled(session):
        return _page("Thank you for your purchase",
                     "Your licence key is on its way to the email address you gave at checkout. "
                     "It usually arrives within a minute; check your spam folder if not.", cfg=cfg)
    if session.get("status") == "open":
        return _page("Payment is still processing",
                     "This page refreshes by itself. Your key will be emailed as soon as payment completes.",
                     cfg=cfg, refresh=True)
    return _page("Checkout not completed", "No payment was taken. You can start again from the product site.", cfg=cfg)
