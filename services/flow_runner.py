"""Flow runner — looks up the active flow for a trigger and executes it.

Thin wrapper around `flow_engine.run_flow` that isolates DB lookup from the
pure engine. Callers (auth service, authz middleware) use this module rather
than touching the engine directly.

Design: **opt-in**. If no enabled flow exists for the trigger, the runner
returns `None` and the caller falls back to its hardcoded path. This keeps
default behavior safe for users who haven't configured any flows.
"""

from __future__ import annotations

import logging
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from models.auth_flow import AuthFlow
from services.flow_engine import FlowError, run_flow

logger = logging.getLogger("bastion.flow")


async def run_trigger(
    db: AsyncSession,
    trigger: str,
    context: dict[str, Any],
    *,
    risk_score: int | None = None,
    risk_band: str | None = None,
) -> dict | None:
    """Find the active flow for `trigger` and execute it.

    Returns the verdict dict from the engine, or `None` if no enabled flow
    is configured for this trigger (caller should then run its default logic).

    Engine errors are logged and converted to a synthetic deny verdict so a
    broken flow can't silently let traffic through. Callers treat this the
    same as any other deny.
    """
    try:
        result = await db.execute(
            select(AuthFlow)
            .where(AuthFlow.trigger == trigger, AuthFlow.enabled.is_(True))
            .order_by(AuthFlow.updated_at.desc())
            .limit(1)
        )
        flow = result.scalar_one_or_none()
    except Exception:
        logger.exception("flow_lookup_failed trigger=%s", trigger)
        return None

    if not flow or not flow.definition:
        return None

    try:
        return await run_flow(
            flow.definition,
            context,
            risk_score=risk_score,
            risk_band=risk_band,
        )
    except FlowError as e:
        logger.error("flow_exec_error trigger=%s flow=%s err=%s", trigger, flow.name, e)
        return {
            "outcome": "deny",
            "reason": "flow_configuration_error",
            "require_mfa": False,
            "steps": [],
            "context": context,
            "flow_name": flow.name,
            "flow_version": flow.version,
        }
    except Exception:
        logger.exception("flow_exec_unexpected trigger=%s flow=%s", trigger, flow.name)
        return {
            "outcome": "deny",
            "reason": "flow_runtime_error",
            "require_mfa": False,
            "steps": [],
            "context": context,
            "flow_name": flow.name,
            "flow_version": flow.version,
        }
