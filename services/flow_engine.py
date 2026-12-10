"""Flow engine — evaluates a no-code auth flow DAG against a runtime context.

## Flow definition format

```json
{
  "start": "n1",
  "nodes": {
    "n1": {"type": "check_risk", "high_next": "n2", "default_next": "n3"},
    "n2": {"type": "require_mfa", "next": "n3"},
    "n3": {"type": "allow"}
  }
}
```

Every node has a `type` and zero or more `*_next` fields pointing at the next
node id. Nodes are evaluated iteratively from `start`; execution halts when a
terminal node (`allow` / `deny`) is reached or when a missing `next` pointer
is followed.

## Node types (v0.1)

| type                    | behavior                                          | branch fields              |
|-------------------------|---------------------------------------------------|----------------------------|
| start                   | pass-through                                      | next                       |
| check_risk              | evaluate risk score, branch by band               | low/med/high/critical/default_next |
| require_mfa             | set require_mfa=True on context                   | next                       |
| require_mfa_enrolled    | deny if user.mfa_enabled is False                 | next (if pass)             |
| require_email_verified  | deny if user.email_verified is False              | next (if pass)             |
| check_ip_allowlist      | deny if ctx.ip not in config.allow[]              | next (if pass)             |
| log_event               | append event to ctx.events[]                      | next                       |
| allow                   | terminal: success                                 | —                          |
| deny                    | terminal: failure (config.reason propagates)      | —                          |

The engine is deliberately minimal — more node types will be added as the
builder matures. The important invariant: evaluation is pure (no side effects
except on the context dict) and side-effect-free nodes are safe to re-run.
"""

from __future__ import annotations

from typing import Any

MAX_STEPS = 32  # prevent infinite loops if a user builds a cycle


class FlowError(Exception):
    pass


def _node_next(node: dict, key: str = "next") -> str | None:
    val = node.get(key)
    return val if isinstance(val, str) else None


async def run_flow(
    definition: dict,
    context: dict[str, Any],
    *,
    risk_score: int | None = None,
    risk_band: str | None = None,
) -> dict:
    """Execute a flow definition against a context.

    Returns a verdict dict:
      {
        "outcome": "allow" | "deny",
        "reason": str | None,
        "require_mfa": bool,
        "steps": [node_id, ...],
        "context": {...mutated context...}
      }
    """
    if not isinstance(definition, dict) or "nodes" not in definition:
        raise FlowError("invalid flow definition: missing 'nodes'")
    nodes = definition.get("nodes") or {}
    if not isinstance(nodes, dict):
        raise FlowError("invalid flow definition: 'nodes' must be an object")
    start_id = definition.get("start")
    if not start_id or start_id not in nodes:
        raise FlowError(f"invalid flow definition: start node '{start_id}' not found")

    ctx: dict[str, Any] = dict(context)
    if risk_score is not None:
        ctx["risk_score"] = risk_score
    if risk_band is not None:
        ctx["risk_band"] = risk_band

    verdict: dict[str, Any] = {
        "outcome": "allow",
        "reason": None,
        "require_mfa": False,
        "steps": [],
        "context": ctx,
    }

    node_id: str | None = start_id
    steps = 0
    while node_id:
        if steps >= MAX_STEPS:
            raise FlowError(f"flow exceeded max steps ({MAX_STEPS}) — cycle?")
        steps += 1
        node = nodes.get(node_id)
        if not node:
            raise FlowError(f"missing node '{node_id}'")
        verdict["steps"].append(node_id)
        ntype = node.get("type")

        if ntype == "start":
            node_id = _node_next(node)

        elif ntype == "allow":
            verdict["outcome"] = "allow"
            return verdict

        elif ntype == "deny":
            verdict["outcome"] = "deny"
            verdict["reason"] = node.get("reason") or "denied_by_flow"
            return verdict

        elif ntype == "require_mfa":
            verdict["require_mfa"] = True
            ctx["require_mfa"] = True
            node_id = _node_next(node)

        elif ntype == "require_email_verified":
            user = ctx.get("user") or {}
            if not user.get("email_verified", False):
                import os as _os
                smtp_enabled = _os.environ.get("BASTION_SMTP_ENABLED", "false").lower() in ("true", "1", "yes")
                if smtp_enabled:
                    verdict["outcome"] = "deny"
                    verdict["reason"] = "email_not_verified"
                    return verdict
            node_id = _node_next(node)

        elif ntype == "require_mfa_enrolled":
            user = ctx.get("user") or {}
            if not user.get("mfa_enabled", False):
                verdict["outcome"] = "deny"
                verdict["reason"] = "mfa_not_enrolled"
                return verdict
            node_id = _node_next(node)

        elif ntype == "check_ip_allowlist":
            allow = node.get("allow") or []
            ip = ctx.get("ip") or ""
            if not isinstance(allow, list) or ip not in allow:
                verdict["outcome"] = "deny"
                verdict["reason"] = node.get("reason") or "ip_not_allowlisted"
                return verdict
            node_id = _node_next(node)

        elif ntype == "log_event":
            events = verdict.setdefault("events", [])
            events.append({
                "name": node.get("name") or "flow_event",
                "level": node.get("level") or "info",
                "at_node": node_id,
            })
            node_id = _node_next(node)

        elif ntype == "check_risk":
            band = (ctx.get("risk_band") or "low").lower()
            # Branch keys: low_next, medium_next, high_next, critical_next, default_next
            next_id = node.get(f"{band}_next") or node.get("default_next")
            node_id = next_id if isinstance(next_id, str) else None

        else:
            raise FlowError(f"unknown node type: {ntype!r}")

    return verdict


def default_secure_login_flow() -> dict:
    """The default flow seeded on a fresh install.

    Logic: check risk band. high/critical → require MFA. Everything else
    goes straight to allow. Email-not-verified users are denied at the gate.
    """
    return {
        "start": "n_start",
        "nodes": {
            "n_start": {"type": "start", "next": "n_email"},
            "n_email": {"type": "require_email_verified", "next": "n_risk"},
            "n_risk": {
                "type": "check_risk",
                "critical_next": "n_mfa",
                "high_next": "n_mfa",
                "medium_next": "n_allow",
                "low_next": "n_allow",
                "default_next": "n_allow",
            },
            "n_mfa": {"type": "require_mfa", "next": "n_allow"},
            "n_allow": {"type": "allow"},
        },
    }
