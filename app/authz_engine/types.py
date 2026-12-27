"""Core value types for the authorization engine.

Storage- and identity-agnostic. A "subject" is any string id from any identity
provider (an OIDC `sub`, a bearer-token user id, an opaque service id). The
engine never assumes where the id came from.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Any


class Effect(str, Enum):
    ALLOW = "allow"
    DENY = "deny"


@dataclass(frozen=True)
class Tuple:
    """A Zanzibar-style relationship tuple.

    Reads as: ``subject`` has ``relation`` on ``object_type:object_id``.
    ``subject_relation`` (a userset, e.g. ``group:eng#member``) is set when the
    subject is itself a set of subjects rather than a single one.
    """

    object_type: str
    object_id: str
    relation: str
    subject_type: str
    subject_id: str
    subject_relation: str | None = None
    namespace: str = "default"

    def key(self) -> tuple:
        return (
            self.namespace,
            self.object_type,
            self.object_id,
            self.relation,
            self.subject_type,
            self.subject_id,
            self.subject_relation,
        )


@dataclass
class TraceStep:
    depth: int
    step: str
    kind: str  # direct | computed | tuple_to_userset | userset | rbac | abac
    matched: bool


@dataclass
class Decision:
    """The answer to a single check, plus everything needed to explain it."""

    allowed: bool
    subject: str
    action: str
    resource: str
    reason: str
    matched_by: str | None = None  # "rebac" | "rbac" | "abac" | None
    namespace: str = "default"
    trace: list[TraceStep] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "allowed": self.allowed,
            "subject": self.subject,
            "action": self.action,
            "resource": self.resource,
            "reason": self.reason,
            "matched_by": self.matched_by,
            "namespace": self.namespace,
            "trace": [
                {"depth": s.depth, "step": s.step, "kind": s.kind, "matched": s.matched}
                for s in self.trace
            ],
        }
