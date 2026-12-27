"""POST /api/payments/webhook/{provider}: one endpoint per configured payment provider.

The adapter verifies the signature before anything is read, the processor
applies the event exactly once, and any failure while applying answers 500 so
the provider retries later. Unknown or unconfigured providers answer 404, so a
server that sells nothing shows nothing. Replies never echo the event.
"""
from __future__ import annotations

import inspect
import logging

from fastapi import APIRouter, Depends, Request
from fastapi.responses import JSONResponse
from sqlalchemy.ext.asyncio import AsyncSession

from config import get_settings
from database import get_db
from payments import processor, registry
from utils.errors import NotFoundError, ValidationError
from utils.http_body import read_capped_body
from utils.rate_limit_decorator import rate_limit

logger = logging.getLogger(__name__)

router = APIRouter(tags=["payments"])

MAX_BODY = 256 * 1024


@router.post("/payments/webhook/{provider}", include_in_schema=False)
@rate_limit(requests=120, window=60)  # PayPal verifies each delivery through its own API
async def provider_webhook(provider: str, request: Request, db: AsyncSession = Depends(get_db)):
    settings = get_settings()
    try:
        adapter = registry.get_provider(provider, settings)
    except (NotFoundError, ValidationError):
        return JSONResponse({"error": "not found"}, status_code=404)
    payload = await read_capped_body(request, MAX_BODY)
    if payload is None:
        return JSONResponse({"error": "too large"}, status_code=413)
    headers = {k.lower(): v for k, v in request.headers.items()}
    event = adapter.parse_webhook(settings, payload, headers)
    if inspect.isawaitable(event):  # adapters that verify through the provider's API
        event = await event
    if not event.handled:
        return JSONResponse({"error": "invalid signature"}, status_code=400)
    try:
        result = await processor.process_event(db, event)
    except Exception:
        await db.rollback()
        logger.exception("payment_webhook_failed provider=%s type=%s", adapter.name, event.raw_type)
        return JSONResponse({"error": "temporarily unavailable"}, status_code=500)
    logger.info("payment_webhook provider=%s type=%s action=%s", adapter.name,
                event.raw_type, result.get("action", ""))
    return {"received": True}
