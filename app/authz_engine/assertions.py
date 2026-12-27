"""Model assertions — write tests for your authorization model.

An assertion is a concrete expectation about a decision::

    {subject: "user:alice", action: "viewer", resource: "document:readme", expect: true}

optionally with ``context`` (attributes), ``context_tuples`` (ephemeral
relationships), and ``namespace``. ``run_assertions`` evaluates each against an
engine and reports pass/fail — the basis of model assertion tests and CI gating, so a
model change that breaks an expected grant/deny fails the build.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from .engine import AuthorizationEngine


@dataclass
class AssertionResult:
    passed: bool
    subject: str
    action: str
    resource: str
    expected: bool
    actual: bool
    namespace: str
    reason: str

    def to_dict(self) -> dict[str, Any]:
        return {
            "passed": self.passed,
            "subject": self.subject,
            "action": self.action,
            "resource": self.resource,
            "expected": self.expected,
            "actual": self.actual,
            "namespace": self.namespace,
            "reason": self.reason,
        }


class AssertionError_(ValueError):
    """A malformed assertion (missing a required field)."""


def _require(a: dict, key: str) -> Any:
    if key not in a:
        raise AssertionError_(f"assertion missing required field {key!r}: {a!r}")
    return a[key]


async def run_assertions(
    engine: AuthorizationEngine,
    assertions: list[dict],
    *,
    namespace: str = "default",
) -> list[AssertionResult]:
    """Evaluate each assertion; return a result per assertion (order preserved)."""
    results: list[AssertionResult] = []
    for a in assertions:
        subject = _require(a, "subject")
        action = _require(a, "action")
        resource = _require(a, "resource")
        expected = bool(_require(a, "expect"))
        ns = a.get("namespace", namespace)
        ctx_tuples = (
            engine.parse_context_tuples(a["context_tuples"], ns)
            if a.get("context_tuples")
            else None
        )
        decision = await engine.check(
            subject=subject, action=action, resource=resource,
            context=a.get("context"),
            subject_attributes=a.get("subject_attributes"),
            resource_attributes=a.get("resource_attributes"),
            namespace=ns, context_tuples=ctx_tuples,
        )
        actual = decision.allowed
        passed = actual == expected
        results.append(
            AssertionResult(
                passed=passed, subject=subject, action=action, resource=resource,
                expected=expected, actual=actual, namespace=ns,
                reason="ok" if passed else (
                    f"expected {'allow' if expected else 'deny'} but got "
                    f"{'allow' if actual else 'deny'} ({decision.reason})"
                ),
            )
        )
    return results


def summarize(results: list[AssertionResult]) -> dict[str, Any]:
    passed = sum(1 for r in results if r.passed)
    return {
        "total": len(results),
        "passed": passed,
        "failed": len(results) - passed,
        "ok": passed == len(results),
        "failures": [r.to_dict() for r in results if not r.passed],
    }
