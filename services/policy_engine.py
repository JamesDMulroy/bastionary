"""OPA-style policy engine — JSON rule evaluation in Python.

Policies are stored in DB as JSON documents. Each policy has:
- id, name, description
- rules: list of rule objects, each specifying conditions and effect (allow/deny)
- priority: higher wins when policies conflict

Rule structure:
    {
        "effect": "allow" | "deny",
        "conditions": [
            {"field": "user.role", "op": "in", "value": ["admin", "editor"]},
            {"field": "resource.owner", "op": "eq", "ref": "subject.id"},
            {"field": "action", "op": "eq", "value": "read"},
        ]
    }

Supported ops: eq, ne, in, not_in, gt, gte, lt, lte, contains, startswith, exists, not_exists
Field paths use dot notation into the evaluation context dict.
"""

import logging
import uuid
from datetime import datetime, timezone
from typing import Any

from sqlalchemy import Column, String, DateTime, Text, Integer, Boolean, select
from sqlalchemy.ext.asyncio import AsyncSession

from database import Base

logger = logging.getLogger("bastion.policy")


class PolicyRecord(Base):
    __tablename__ = "policy_records"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    name = Column(String(256), nullable=False, unique=True)
    description = Column(Text, nullable=True)
    rules_json = Column(Text, nullable=False, default="[]")
    priority = Column(Integer, default=0)
    enabled = Column(Boolean, default=True)
    namespace = Column(String(128), default="default")
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc).replace(tzinfo=None))
    updated_at = Column(DateTime, default=lambda: datetime.now(timezone.utc).replace(tzinfo=None),
                        onupdate=lambda: datetime.now(timezone.utc).replace(tzinfo=None))
    created_by = Column(String(36), nullable=True)


# ── Policy CRUD ──────────────────────────────────────────────────────────────

async def create_policy(
    db: AsyncSession,
    *,
    name: str,
    rules: list[dict],
    description: str | None = None,
    priority: int = 0,
    namespace: str = "default",
    created_by: str | None = None,
) -> dict:
    import json
    p = PolicyRecord(
        name=name,
        description=description,
        rules_json=json.dumps(rules),
        priority=priority,
        namespace=namespace,
        created_by=created_by,
    )
    db.add(p)
    await db.flush()
    logger.info("policy.created name=%s id=%s", name, p.id)
    return _policy_dict(p)


async def get_policy(db: AsyncSession, policy_id: str) -> dict:
    result = await db.execute(select(PolicyRecord).where(PolicyRecord.id == policy_id))
    p = result.scalar_one_or_none()
    if not p:
        from utils.errors import NotFoundError
        raise NotFoundError("Policy", policy_id)
    return _policy_dict(p)


async def list_policies(
    db: AsyncSession,
    namespace: str = "default",
    enabled_only: bool = True,
) -> list[dict]:
    stmt = select(PolicyRecord).where(PolicyRecord.namespace == namespace)
    if enabled_only:
        stmt = stmt.where(PolicyRecord.enabled.is_(True))
    stmt = stmt.order_by(PolicyRecord.priority.desc())
    result = await db.execute(stmt)
    return [_policy_dict(p) for p in result.scalars().all()]


async def update_policy(
    db: AsyncSession,
    policy_id: str,
    *,
    rules: list[dict] | None = None,
    description: str | None = None,
    priority: int | None = None,
    enabled: bool | None = None,
) -> dict:
    import json
    result = await db.execute(select(PolicyRecord).where(PolicyRecord.id == policy_id))
    p = result.scalar_one_or_none()
    if not p:
        from utils.errors import NotFoundError
        raise NotFoundError("Policy", policy_id)
    if rules is not None:
        p.rules_json = json.dumps(rules)
    if description is not None:
        p.description = description
    if priority is not None:
        p.priority = priority
    if enabled is not None:
        p.enabled = enabled
    p.updated_at = datetime.now(timezone.utc).replace(tzinfo=None)
    await db.flush()
    return _policy_dict(p)


async def delete_policy(db: AsyncSession, policy_id: str) -> bool:
    result = await db.execute(select(PolicyRecord).where(PolicyRecord.id == policy_id))
    p = result.scalar_one_or_none()
    if not p:
        return False
    await db.delete(p)
    await db.flush()
    return True


# ── Policy evaluation ────────────────────────────────────────────────────────

def _get_field(context: dict, field: str) -> Any:
    """Traverse dot-notation path into context dict."""
    parts = field.split(".")
    val: Any = context
    for part in parts:
        if not isinstance(val, dict):
            return None
        val = val.get(part)
    return val


def _evaluate_condition(context: dict, condition: dict) -> bool:
    """Evaluate a single condition against context."""
    field = condition.get("field", "")
    op = condition.get("op", "eq")
    value = condition.get("value")

    # "ref" allows comparing two context fields
    if "ref" in condition:
        value = _get_field(context, condition["ref"])

    actual = _get_field(context, field)

    if op == "eq":
        return actual == value
    if op == "ne":
        return actual != value
    if op == "in":
        return actual in (value or [])
    if op == "not_in":
        return actual not in (value or [])
    if op == "gt":
        return actual is not None and actual > value
    if op == "gte":
        return actual is not None and actual >= value
    if op == "lt":
        return actual is not None and actual < value
    if op == "lte":
        return actual is not None and actual <= value
    if op == "contains":
        return value in actual if actual is not None else False
    if op == "startswith":
        return str(actual or "").startswith(str(value or ""))
    if op == "exists":
        return actual is not None
    if op == "not_exists":
        return actual is None
    return False


def _evaluate_rule(context: dict, rule: dict) -> str | None:
    """Return 'allow' | 'deny' | None (no match)."""
    conditions = rule.get("conditions", [])
    effect = rule.get("effect", "deny")
    if all(_evaluate_condition(context, c) for c in conditions):
        return effect
    return None


def evaluate_policies(policies: list[dict], context: dict) -> dict:
    """Evaluate a list of policy dicts against a context.

    Returns: {"decision": "allow"|"deny", "matched_policy": name|None, "matched_rule": index|None}

    Evaluation order: higher priority first. First explicit match wins.
    Default decision is "deny" if no policy matches.
    """
    import json

    for policy in sorted(policies, key=lambda p: p.get("priority", 0), reverse=True):
        if not policy.get("enabled", True):
            continue
        rules = policy.get("rules", [])
        if isinstance(rules, str):
            try:
                rules = json.loads(rules)
            except Exception:
                rules = []
        for i, rule in enumerate(rules):
            decision = _evaluate_rule(context, rule)
            if decision is not None:
                logger.debug("policy.match name=%s rule=%d decision=%s", policy.get("name"), i, decision)
                return {
                    "decision": decision,
                    "matched_policy": policy.get("name"),
                    "matched_rule": i,
                    "context_keys": list(context.keys()),
                }

    return {"decision": "deny", "matched_policy": None, "matched_rule": None}


async def eval_policy(
    db: AsyncSession,
    *,
    context: dict,
    namespace: str = "default",
    policy_names: list[str] | None = None,
) -> dict:
    """Evaluate all enabled policies (or specific named policies) against context."""
    policies = await list_policies(db, namespace=namespace, enabled_only=True)
    if policy_names:
        policies = [p for p in policies if p["name"] in policy_names]
    return evaluate_policies(policies, context)


def _policy_dict(p: PolicyRecord) -> dict:
    import json
    return {
        "id": p.id,
        "name": p.name,
        "description": p.description,
        "rules": json.loads(p.rules_json or "[]"),
        "priority": p.priority,
        "enabled": p.enabled,
        "namespace": p.namespace,
        "created_at": p.created_at.isoformat() if p.created_at else None,
        "updated_at": p.updated_at.isoformat() if p.updated_at else None,
    }
