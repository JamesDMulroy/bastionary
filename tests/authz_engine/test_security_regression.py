"""Regression tests for the 2026-06-05 security audit findings.

Each test asserts the SAFE outcome and FAILS against the pre-fix code, so it
captures the bug (per BUG-FIX-PROTOCOL: a regression test must fail pre-fix and
pass post-fix).

Findings:
  SEC-W2  ABAC deny-effect condition that ERRORS (caller-controlled type
          mismatch on an ordered comparison) must still DENY — fail-safe — not
          silently fall through to an allow (fail-open authorization bypass).
  SEC-W1  list_subjects / deep expand must honor the relation's
          directly_assignable type constraint, exactly like check(); it must not
          disclose a subject that check() denies (over-disclosure).
  CR-W1   the public, ABAC-bypassing, unbounded expand.list_objects must not be
          exported as engine API (the bounded, ABAC-consistent engine method is
          the only list_objects).
"""

import pytest
from authz_engine import AuthorizationEngine, InMemoryStore, abac, parse_model

# --- SEC-W2: ABAC deny must be fail-safe under type-mismatched comparison -----

_POLICIES = [
    {
        "id": "allow-clerk",
        "effect": "allow",
        "priority": 1,
        "resource": "doc",
        "actions": ["read"],
        "condition": {"attr": "subject.role", "op": "eq", "value": "clerk"},
    },
    {
        "id": "deny-large-amount",
        "effect": "deny",
        "priority": 10,
        "resource": "doc",
        "actions": ["read"],
        "condition": {"attr": "context.amount", "op": "gt", "value": 10000},
    },
]


def test_abac_deny_holds_for_honest_numeric_amount():
    r = abac.evaluate(
        _POLICIES,
        resource_type="doc",
        action="read",
        attributes={"subject": {"role": "clerk"}, "context": {"amount": 50000}},
    )
    assert r["decision"] == "deny"


def test_abac_deny_not_bypassed_by_attribute_type_mismatch():
    # Attacker sends amount as a STRING; int > str raises TypeError internally.
    # The deny guard must STILL fire (fail-safe), not fall through to the allow.
    r = abac.evaluate(
        _POLICIES,
        resource_type="doc",
        action="read",
        attributes={"subject": {"role": "clerk"}, "context": {"amount": "50000"}},
    )
    assert r["decision"] == "deny", f"deny bypassed via type mismatch: {r}"


def test_abac_deny_startswith_not_bypassed_by_non_string_type():
    # A deny gated on a string prefix must still fire when the caller supplies a
    # non-string value for the attribute (fail-safe), not silently pass through.
    policies = [
        {"id": "allow-all", "effect": "allow", "priority": 1, "resource": "doc",
         "actions": ["read"], "condition": {"attr": "subject.role", "op": "eq", "value": "clerk"}},
        {"id": "deny-secret", "effect": "deny", "priority": 10, "resource": "doc",
         "actions": ["read"], "condition": {"attr": "resource.name", "op": "startswith", "value": "secret-"}},
    ]
    # honest string that matches -> deny
    assert abac.evaluate(policies, resource_type="doc", action="read",
        attributes={"subject": {"role": "clerk"}, "resource": {"name": "secret-files"}})["decision"] == "deny"
    # attacker sends a non-string name -> uncomputable deny must still deny
    assert abac.evaluate(policies, resource_type="doc", action="read",
        attributes={"subject": {"role": "clerk"}, "resource": {"name": 12345}})["decision"] == "deny"
    # genuinely-absent attribute -> deny does not apply (clean no-match), allow stands
    assert abac.evaluate(policies, resource_type="doc", action="read",
        attributes={"subject": {"role": "clerk"}, "resource": {}})["decision"] == "allow"


def test_abac_deny_ip_in_not_bypassed_by_malformed_ip():
    policies = [
        {"id": "allow-clerk", "effect": "allow", "priority": 1, "resource": "doc",
         "actions": ["read"], "condition": {"attr": "subject.role", "op": "eq", "value": "clerk"}},
        {"id": "deny-net", "effect": "deny", "priority": 10, "resource": "doc",
         "actions": ["read"], "condition": {"attr": "context.ip", "op": "ip_in", "value": ["10.0.0.0/8"]}},
    ]
    base = {"subject": {"role": "clerk"}}
    # honest: ip in the denied range -> deny
    assert abac.evaluate(policies, resource_type="doc", action="read",
        attributes={**base, "context": {"ip": "10.1.2.3"}})["decision"] == "deny"
    # honest: ip outside -> allow
    assert abac.evaluate(policies, resource_type="doc", action="read",
        attributes={**base, "context": {"ip": "192.168.0.1"}})["decision"] == "allow"
    # attacker: a malformed (but present) ip makes the deny uncomputable -> must still deny
    assert abac.evaluate(policies, resource_type="doc", action="read",
        attributes={**base, "context": {"ip": "not-an-ip"}})["decision"] == "deny"
    # absent ip -> deny cannot apply (clean no-match), allow stands
    assert abac.evaluate(policies, resource_type="doc", action="read",
        attributes={**base, "context": {}})["decision"] == "allow"


def test_abac_deny_time_between_malformed_time_fails_safe():
    policies = [
        {"id": "allow-clerk", "effect": "allow", "priority": 1, "resource": "doc",
         "actions": ["read"], "condition": {"attr": "subject.role", "op": "eq", "value": "clerk"}},
        {"id": "deny-night", "effect": "deny", "priority": 10, "resource": "doc",
         "actions": ["read"], "condition": {"op": "time_between", "value": "22:00-06:00"}},
    ]
    # a malformed caller-supplied context.time must not 500 or fall through to allow
    assert abac.evaluate(policies, resource_type="doc", action="read",
        attributes={"subject": {"role": "clerk"}, "context": {"time": "99:99"}})["decision"] == "deny"


def test_eval_condition_public_api_stays_fail_closed():
    # The public bool-returning helper must keep its fail-closed contract: an
    # uncomputable condition does not match (returns False), never raises to callers.
    from authz_engine.abac import eval_condition

    assert (
        eval_condition(
            {"attr": "context.amount", "op": "gt", "value": 10000},
            {"context": {"amount": "50000"}},
        )
        is False
    )


# --- SEC-W1: list_subjects must honor directly_assignable (no over-disclosure) -

_ASSIGNABLE_MODEL = """
model
  schema 1.1
type user
type service
type document
  relations
    define viewer: [user]
"""


@pytest.fixture
def engine():
    return AuthorizationEngine(InMemoryStore())


async def test_list_subjects_respects_assignable_types(engine):
    await engine.put_model(parse_model(_ASSIGNABLE_MODEL))
    await engine.write_tuple(object="document:d1", relation="viewer", subject="user:alice")
    # A tuple granting a NON-assignable subject type is stored (write path does no
    # type validation) but must never grant or be disclosed.
    await engine.write_tuple(object="document:d1", relation="viewer", subject="service:evil")

    # check() correctly denies the non-assignable subject ...
    assert not (await engine.check(subject="service:evil", action="viewer", resource="document:d1")).allowed
    assert (await engine.check(subject="user:alice", action="viewer", resource="document:d1")).allowed

    # ... so list_subjects MUST be consistent: it cannot disclose service:evil.
    subs = await engine.list_subjects(object="document:d1", relation="viewer")
    assert "service:evil" not in subs, f"over-disclosure: list_subjects returned {subs}"
    assert "user:alice" in subs


async def test_list_subjects_respects_assignable_usersets(engine):
    # A userset subject whose type#relation is not declared assignable must also be
    # ignored by expand, matching check().
    model = """
model
  schema 1.1
type user
type group
  relations
    define member: [user]
type document
  relations
    define viewer: [user]
"""
    await engine.put_model(parse_model(model))
    await engine.write_tuple(object="group:g1", relation="member", subject="user:bob")
    # viewer only allows [user]; a group#member userset tuple is NOT assignable here.
    await engine.write_tuple(object="document:d2", relation="viewer", subject="group:g1#member")
    assert not (await engine.check(subject="user:bob", action="viewer", resource="document:d2")).allowed
    subs = await engine.list_subjects(object="document:d2", relation="viewer")
    assert subs == [], f"over-disclosure via non-assignable userset: {subs}"


# --- CR-W1: the unsafe public list_objects export must be gone -----------------

def test_unsafe_expand_list_objects_not_exported():
    import authz_engine

    assert "list_objects" not in getattr(authz_engine, "__all__", []), (
        "expand.list_objects (ABAC-bypassing, unbounded) must not be public API"
    )
    # The module-level symbol must not be the expand variant.
    assert not hasattr(authz_engine, "list_objects"), (
        "authz_engine.list_objects must not resolve to the unsafe expand function"
    )
