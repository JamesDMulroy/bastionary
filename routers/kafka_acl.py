"""Kafka ACL CRUD.

A real Kafka admin client (``kafka-python.KafkaAdminClient`` /
``aiokafka.AIOKafkaAdminClient``) is NOT in ``requirements.txt``, and adding
it to the managed VPS deploy is an operator decision (it pulls native
deps and needs broker bootstrap servers configured). Until that approval
lands, this router persists ACL records in an in-memory store so the API
contract is real, idempotent, and testable. The status payload reports
``backend: "memory"`` so callers can detect the placeholder transparently.

When the kafka-python dep is approved, swap ``_BACKEND`` for an admin
client wrapper without changing the route surface.
"""

from __future__ import annotations

import threading
import time
import uuid
from typing import Literal

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field

from middleware.auth import require_superadmin
from utils.errors import ConflictError, NotFoundError, success_response

router = APIRouter(prefix="/kafka-acl", tags=["kafka_acl"])


try:  # pragma: no cover — optional dep
    from kafka.admin import KafkaAdminClient  # type: ignore[import-untyped]  # noqa: F401

    _KAFKA_CLIENT_AVAILABLE = True
except ImportError:
    _KAFKA_CLIENT_AVAILABLE = False

_BACKEND = "kafka" if _KAFKA_CLIENT_AVAILABLE else "memory"


_ResourceType = Literal["topic", "group", "cluster", "transactional_id"]
_Operation = Literal[
    "read", "write", "create", "delete", "alter", "describe",
    "cluster_action", "describe_configs", "alter_configs", "idempotent_write",
]
_PermissionType = Literal["allow", "deny"]


class AclRule(BaseModel):
    principal: str = Field(min_length=1, max_length=256)
    host: str = "*"
    operation: _Operation
    permission_type: _PermissionType = "allow"
    resource_type: _ResourceType
    resource_name: str = Field(min_length=1, max_length=256)
    pattern_type: Literal["literal", "prefixed"] = "literal"


class AclRecord(AclRule):
    id: str
    created_at: float


_LOCK = threading.RLock()
_STORE: dict[str, AclRecord] = {}


def _key(rule: AclRule) -> tuple:
    return (
        rule.principal, rule.host, rule.operation, rule.permission_type,
        rule.resource_type, rule.resource_name, rule.pattern_type,
    )


@router.post("/rules")
async def create_acl(rule: AclRule, _user=Depends(require_superadmin)) -> dict:
    with _LOCK:
        for existing in _STORE.values():
            if _key(existing) == _key(rule):
                raise ConflictError(f"kafka ACL rule already exists: {existing.id}")
        record = AclRecord(id=uuid.uuid4().hex, created_at=time.time(), **rule.model_dump())
        _STORE[record.id] = record
    return success_response("KAFKA_ACL.CREATE", record.model_dump())


@router.get("/rules")
async def list_acls(
    principal: str | None = None,
    resource_type: _ResourceType | None = None,
    _user=Depends(require_superadmin),
) -> dict:
    with _LOCK:
        rows = list(_STORE.values())
    if principal:
        rows = [r for r in rows if r.principal == principal]
    if resource_type:
        rows = [r for r in rows if r.resource_type == resource_type]
    return success_response(
        "KAFKA_ACL.LIST",
        {"rules": [r.model_dump() for r in rows], "count": len(rows)},
    )


@router.get("/rules/{rule_id}")
async def get_acl(rule_id: str, _user=Depends(require_superadmin)) -> dict:
    with _LOCK:
        record = _STORE.get(rule_id)
    if not record:
        raise NotFoundError("Kafka ACL rule", rule_id)
    return success_response("KAFKA_ACL.GET", record.model_dump())


@router.delete("/rules/{rule_id}")
async def delete_acl(rule_id: str, _user=Depends(require_superadmin)) -> dict:
    with _LOCK:
        record = _STORE.pop(rule_id, None)
    if not record:
        raise NotFoundError("Kafka ACL rule", rule_id)
    return success_response("KAFKA_ACL.DELETE", {"id": rule_id, "deleted": True})


@router.get("/status")
async def get_kafka_acl_status(_user=Depends(require_superadmin)) -> dict:
    with _LOCK:
        count = len(_STORE)
    return success_response(
        "KAFKA_ACL.STATUS",
        {
            "enabled": True,
            "version": "0.5.1-kafka-acl",
            "backend": _BACKEND,
            "kafka_admin_client_available": _KAFKA_CLIENT_AVAILABLE,
            "rule_count": count,
        },
    )
