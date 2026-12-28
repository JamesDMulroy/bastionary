"""Apply a verified payment event to licence state, exactly once.

The first time ``(provider, event_id)`` is seen a ProcessedWebhookEvent row is
claimed inside a savepoint and the effect is applied; every replay is a no-op
that reports ``already_processed``. The unique constraint backs this up under
a race. If the effect fails, the claim is released so the provider's retry can
finish the job instead of being silently dropped.

Effects:
  * PURCHASE / SUBSCRIPTION_CREATED   -> create a licence (once per payment)
  * REFUND / SUBSCRIPTION_CANCELLED   -> revoke the matching licence
  * PAYMENT_FAILED                    -> stamp last_payment_failed_at
  * anything else                     -> recorded, no change

Lookups by provider id are scoped to the event's tenant: one payment account
may back several sellers, and one seller's refund must never touch another's
licence. The licence key is never returned to the provider.
"""
from __future__ import annotations

import logging
from datetime import UTC, datetime

from models.license import License
from models.processed_webhook_event import ProcessedWebhookEvent
from models.user import User
from services import license as license_svc
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession
from tenancy import tenant_scope

from payments.base import EventType, LicenseUpdate, NormalizedEvent

_CREATE = {EventType.PURCHASE, EventType.SUBSCRIPTION_CREATED}
_REVOKE = {EventType.REFUND, EventType.SUBSCRIPTION_CANCELLED}


async def _find(db: AsyncSession, provider: str, update: LicenseUpdate | None) -> License | None:
    if update is None:
        return None
    for col, val in ((License.provider_payment_id, update.provider_payment_id),
                     (License.provider_subscription_id, update.provider_subscription_id)):
        if not val:
            continue
        stmt = select(License).where(col == val, License.payment_provider == provider)
        # Provider ids are unique within one provider account; the tenant filter
        # stops a shared account's event from reaching another seller's licence.
        if update.tenant_id is not None:
            stmt = stmt.where(License.tenant_id == update.tenant_id)
        lic = (await db.execute(stmt)).scalars().first()
        if lic is not None:
            return lic
    return None


async def _apply(db: AsyncSession, event: NormalizedEvent, result: dict) -> None:
    update = event.update
    if event.event_type in _CREATE:
        if not update or not update.owner_id or not update.product_id:
            result.update(action="skipped", reason="event names no owner or product")
        elif await db.get(User, update.owner_id) is None:
            result.update(action="skipped", reason="unknown owner")
        elif (lic := await _find(db, event.provider, update)) is not None:
            result.update(action="already_licensed", license_id=lic.id)
        else:
            lic = await license_svc.create_license(
                db, app_id=update.product_id, user_id=update.owner_id, tier=update.tier,
                metadata=update.metadata or None, tenant_id=update.tenant_id,
                purchase_type=update.purchase_type, payment_provider=event.provider,
                provider_customer_id=update.provider_customer_id,
                provider_subscription_id=update.provider_subscription_id,
                provider_payment_id=update.provider_payment_id,
            )
            result.update(action="license_created", license_id=lic.id)
    elif event.event_type in _REVOKE:
        lic = await _find(db, event.provider, update)
        if lic is None:
            result.update(action="skipped", reason="no matching licence")
        elif lic.status == "revoked":
            result.update(action="already_revoked", license_id=lic.id)
        else:
            reason = (update.reason if update else None) or event.event_type.value
            await license_svc.revoke_license(db, license_id=lic.id, reason=reason)
            result.update(action="license_revoked", license_id=lic.id)
    elif event.event_type == EventType.PAYMENT_FAILED:
        lic = await _find(db, event.provider, update)
        if lic is None:
            result.update(action="skipped", reason="no matching licence")
        else:
            lic.last_payment_failed_at = datetime.now(UTC).replace(tzinfo=None)
            result.update(action="payment_failure_recorded", license_id=lic.id)


async def process_event(db: AsyncSession, event: NormalizedEvent) -> dict:
    if not event.handled or not event.event_id:
        return {"handled": False, "reason": "event not verified or not parseable"}
    base = {"handled": True, "provider": event.provider, "event_id": event.event_id}
    dup = {**base, "already_processed": True}
    seen = await db.execute(select(ProcessedWebhookEvent.id).where(
        ProcessedWebhookEvent.provider == event.provider,
        ProcessedWebhookEvent.event_id == event.event_id))
    if seen.scalar_one_or_none() is not None:
        return dup
    claim = ProcessedWebhookEvent(provider=event.provider, event_id=event.event_id)
    try:
        async with db.begin_nested():
            db.add(claim)
            await db.flush()
    except IntegrityError:
        return dup
    result = {**base, "already_processed": False, "event_type": event.event_type.value,
              "action": "none"}
    tenant = event.update.tenant_id if event.update else None
    try:
        with tenant_scope(tenant):
            await _apply(db, event, result)
            await db.flush()
    except Exception:
        try:
            await db.delete(claim)
            await db.flush()
        except Exception:
            logging.getLogger(__name__).debug("ignored error", exc_info=True)  # the request rollback drops the claim anyway
        raise
    return result
