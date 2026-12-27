"""Revoke the licences a fully refunded payment bought.

Called from the signed webhook for charge.refunded. A partial refund keeps
the licence. Every licence the payment's checkout sessions issued is revoked,
and a revoked licence stays revoked whatever events arrive later.
"""

from __future__ import annotations

import logging
from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from models.download_entitlement import DownloadEntitlement
from models.license import License
from sales import stripe_api

logger = logging.getLogger(__name__)

REFUND_REASON = "refunded"


async def revoke_refunded(db: AsyncSession, charge: dict) -> str:
    """Handle one charge.refunded object. Returns what happened."""
    if charge.get("refunded") is not True:
        return "partial"
    payment_intent = charge.get("payment_intent")
    if not isinstance(payment_intent, str):
        return "ignored"
    session_ids = await stripe_api.checkout_session_ids_for_payment(payment_intent)
    if not session_ids:
        return "ignored"
    license_ids = (await db.execute(select(DownloadEntitlement.license_id).where(
        DownloadEntitlement.checkout_session_id.in_(session_ids)))).scalars().all()
    if not license_ids:
        return "ignored"
    licences = (await db.execute(select(License).where(License.id.in_(license_ids))
                                 .with_for_update())).scalars().all()
    revoked = 0
    for lic in licences:
        if lic.status == "revoked":
            continue
        lic.status = "revoked"
        lic.revoked_at = datetime.now(timezone.utc).replace(tzinfo=None)
        lic.metadata_json = {**(lic.metadata_json or {}), "revoke_reason": REFUND_REASON}
        revoked += 1
    await db.flush()
    logger.info("licence_refund_revoked count=%d", revoked)
    return f"revoked:{revoked}"
