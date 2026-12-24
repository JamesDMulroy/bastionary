"""Organization Activity Tracking — log and query org-scoped events."""
from __future__ import annotations

import logging
from sqlalchemy import select, desc, func
from sqlalchemy.ext.asyncio import AsyncSession

from models.organization import OrgActivityLog, Organization
from utils.errors import NotFoundError

logger = logging.getLogger("bastion.org_activity")


async def log_org_event(
    db: AsyncSession,
    *,
    org_id: str,
    event: str,
    actor_id: str | None = None,
    target_type: str | None = None,
    target_id: str | None = None,
    metadata: dict | None = None,
    ip_address: str | None = None,
) -> OrgActivityLog:
    entry = OrgActivityLog(
        org_id=org_id,
        actor_id=actor_id,
        event=event,
        target_type=target_type,
        target_id=target_id,
        metadata_json=metadata,
        ip_address=ip_address,
    )
    db.add(entry)
    await db.flush()
    logger.info("org_event org_id=%s event=%s actor=%s", org_id, event, actor_id)
    return entry


async def list_org_activity(
    db: AsyncSession,
    org_id: str,
    *,
    event: str | None = None,
    page: int = 1,
    per_page: int = 50,
) -> dict:
    result = await db.execute(select(Organization).where(Organization.id == org_id))
    if not result.scalar_one_or_none():
        raise NotFoundError("Organization", org_id)

    conditions = [OrgActivityLog.org_id == org_id]
    if event:
        conditions.append(OrgActivityLog.event == event)
    count_stmt = select(func.count(OrgActivityLog.id)).where(*conditions)
    total = (await db.execute(count_stmt)).scalar_one()
    offset = (page - 1) * per_page
    page_stmt = (
        select(OrgActivityLog)
        .where(*conditions)
        .order_by(desc(OrgActivityLog.created_at), desc(OrgActivityLog.id))
        .offset(offset)
        .limit(per_page)
    )
    page_rows = (await db.execute(page_stmt)).scalars().all()

    return {
        "org_id": org_id,
        "total": total,
        "page": page,
        "per_page": per_page,
        "items": [
            {
                "id": r.id,
                "event": r.event,
                "actor_id": r.actor_id,
                "target_type": r.target_type,
                "target_id": r.target_id,
                "metadata": r.metadata_json,
                "ip_address": r.ip_address,
                "created_at": r.created_at.isoformat() if r.created_at else None,
            }
            for r in page_rows
        ],
    }
