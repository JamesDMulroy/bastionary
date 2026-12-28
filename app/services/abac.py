import ipaddress
from datetime import datetime

from models.access_control import AccessPolicy
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from utils.errors import NotFoundError


async def create_policy(name, effect, resource, action, db: AsyncSession, conditions=None, priority=0):
    policy = AccessPolicy(
        name=name,
        effect=effect,
        resource=resource,
        action=action,
        conditions_json=conditions,
        priority=priority
    )
    db.add(policy)
    await db.commit()
    await db.refresh(policy)
    return policy

async def evaluate_access(user_id, resource, action, context: dict, db: AsyncSession):
    query = select(AccessPolicy).where(
        AccessPolicy.resource == resource,
        AccessPolicy.action == action,
        AccessPolicy.effect == 'allow',
        AccessPolicy.is_active == True
    ).order_by(AccessPolicy.priority.desc())
    policies = await db.execute(query)
    policies = policies.scalars().all()

    for policy in policies:
        if await check_condition(policy.conditions_json, context):
            return {
                "allowed": True,
                "matched_policy": policy.name,
                "reason": "Policy allowed access"
            }

    return {
        "allowed": False,
        "matched_policy": None,
        "reason": "No matching policy allowed access"
    }

async def check_condition(condition: dict, context: dict) -> bool:
    if 'ip_range' in condition:
        ip = context.get('ip')
        return bool(ip and ipaddress.ip_address(ip) in ipaddress.ip_network(condition['ip_range']))

    if 'time_range' in condition:
        start, end = condition['time_range'].split('-')
        start_time = datetime.strptime(start, "%H:%M")
        end_time = datetime.strptime(end, "%H:%M")
        current_time = datetime.now().time()
        return start_time <= current_time <= end_time

    if 'roles' in condition:
        user_roles = context.get('user_roles', [])
        return bool(any(role in user_roles for role in condition['roles']))

    if 'min_auth_level' in condition:
        auth_level = context.get('auth_level', 0)
        return auth_level >= condition['min_auth_level']

    return False

async def list_policies(db: AsyncSession, resource=None):
    query = select(AccessPolicy)
    if resource:
        query = query.where(AccessPolicy.resource == resource)
    policies = await db.execute(query)
    return policies.scalars().all()

async def update_policy(policy_id, updates, db: AsyncSession):
    policy = await db.get(AccessPolicy, policy_id)
    if not policy:
        raise NotFoundError("Policy", str(policy_id))
    for key, value in updates.items():
        setattr(policy, key, value)
    await db.commit()
    await db.refresh(policy)
    return policy

async def delete_policy(policy_id, db: AsyncSession):
    policy = await db.get(AccessPolicy, policy_id)
    if not policy:
        raise NotFoundError("Policy", str(policy_id))
    await db.delete(policy)
    await db.commit()
    return True
