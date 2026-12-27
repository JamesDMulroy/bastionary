"""Pure static-analysis tests — a model + policy matrix hitting EACH finding code,
plus a clean model that yields zero findings. No config, no SQLAlchemy.
"""

from __future__ import annotations

from authz_engine import analyze_model, parse_model
from authz_engine.analyze import Finding
from authz_engine.model import (
    AuthorizationModel,
    ComputedUserset,
    This,
    TupleToUserset,
    TypeModel,
    Union,
)


def _codes(findings):
    return {f.code for f in findings}


def _by_code(findings, code):
    return [f for f in findings if f.code == code]


# A clean, realistic RBAC+ReBAC model: every reference resolves, no pure-computed
# cycle, and `viewer` is grounded via a tuple-to-userset hop to the parent.
CLEAN_DSL = (
    "model\n"
    "  schema 1.1\n"
    "type user\n"
    "type folder\n"
    "  relations\n"
    "    define viewer: [user]\n"
    "type document\n"
    "  relations\n"
    "    define parent: [folder]\n"
    "    define owner: [user]\n"
    "    define editor: [user] or owner\n"
    "    define viewer: [user] or editor or viewer from parent\n"
)


def test_clean_model_no_errors_or_warnings():
    model = parse_model(CLEAN_DSL)
    findings = analyze_model(model, policies=[])
    # A clean model may still emit `info` (unreferenced entry-point relations),
    # but must have ZERO errors and ZERO warnings.
    assert all(f.severity == "info" for f in findings), findings
    assert "dangling-reference" not in _codes(findings)
    assert "computed-userset-cycle" not in _codes(findings)


def test_finding_to_dict_roundtrip():
    f = Finding(severity="error", code="x", message="m", location="t#r")
    assert f.to_dict() == {
        "severity": "error",
        "code": "x",
        "message": "m",
        "location": "t#r",
    }


def test_dangling_reference():
    # `viewer: editr` — typo, references an undefined relation.
    model = parse_model(
        "model\n  schema 1.1\ntype user\ntype doc\n  relations\n    define viewer: editr\n"
    )
    findings = analyze_model(model)
    dr = _by_code(findings, "dangling-reference")
    assert dr, findings
    assert dr[0].severity == "error"
    assert dr[0].location == "doc#viewer"


def test_computed_userset_cycle():
    # a -> b -> a, both PURE computed usersets with no grounding edge. Can never grant.
    model = AuthorizationModel(
        types={
            "doc": TypeModel(
                name="doc",
                relations={
                    "a": ComputedUserset("b"),
                    "b": ComputedUserset("a"),
                },
            )
        }
    )
    findings = analyze_model(model)
    cyc = _by_code(findings, "computed-userset-cycle")
    assert cyc, findings
    assert cyc[0].severity == "error"
    assert cyc[0].location.startswith("doc#")


def test_grounded_cycle_is_not_flagged():
    # a -> (b or [user]); b -> a. The Union gives `a` a This grounding edge, so the
    # cycle CAN grant — must NOT be flagged (conservative: no false-positive error).
    model = AuthorizationModel(
        types={
            "user": TypeModel(name="user"),
            "doc": TypeModel(
                name="doc",
                relations={
                    "a": Union((ComputedUserset("b"), This(("user",)))),
                    "b": ComputedUserset("a"),
                },
            ),
        }
    )
    findings = analyze_model(model)
    assert "computed-userset-cycle" not in _codes(findings), findings


def test_tuple_to_userset_breaks_cycle():
    # a -> b (computed); b -> (a-from-parent) via tuple-to-userset. The TTU is a
    # cross-object hop, not a pure-computed edge, so this is not a provable cycle.
    model = AuthorizationModel(
        types={
            "doc": TypeModel(
                name="doc",
                relations={
                    "parent": This(("doc",)),
                    "a": ComputedUserset("b"),
                    "b": TupleToUserset("parent", "a"),
                },
            )
        }
    )
    findings = analyze_model(model)
    assert "computed-userset-cycle" not in _codes(findings), findings


def test_unreferenced_relation_is_info():
    model = parse_model(
        "model\n  schema 1.1\ntype user\ntype doc\n  relations\n"
        "    define owner: [user]\n"
        "    define viewer: owner\n"
    )
    findings = analyze_model(model)
    unref = _by_code(findings, "unreferenced-relation")
    # `viewer` references `owner`, so `owner` is referenced; `viewer` is the
    # entry-point and unreferenced -> info.
    assert any(f.location == "doc#viewer" for f in unref), findings
    assert all(f.severity == "info" for f in unref)
    assert not any(f.location == "doc#owner" for f in unref)


def test_policy_shadowed_allow_is_warning():
    policies = [
        {"id": "deny-all-docs", "effect": "deny", "resource": "document", "actions": ["*"]},
        {"id": "allow-edit", "effect": "allow", "resource": "document:42", "actions": ["edit"]},
    ]
    model = parse_model("model\n  schema 1.1\ntype user\n")
    findings = analyze_model(model, policies)
    sh = _by_code(findings, "policy-shadowed-allow")
    assert sh, findings
    assert sh[0].severity == "warning"
    assert sh[0].location == "allow-edit"


def test_policy_conflict_is_info():
    policies = [
        {"id": "allow-v", "effect": "allow", "resource": "document:1", "actions": ["view"]},
        {"id": "deny-v", "effect": "deny", "resource": "document:1", "actions": ["view"]},
    ]
    findings = analyze_model(parse_model("model\n  schema 1.1\ntype user\n"), policies)
    conf = _by_code(findings, "policy-conflict")
    assert conf, findings
    assert conf[0].severity == "info"
    # And the shadowed-allow also fires (exact-resource deny covers the allow).
    assert "policy-shadowed-allow" in _codes(findings)


def test_catch_all_deny_is_info():
    policies = [{"id": "lockdown", "effect": "deny", "resource": "*", "actions": ["*"]}]
    findings = analyze_model(parse_model("model\n  schema 1.1\ntype user\n"), policies)
    cad = _by_code(findings, "catch-all-deny")
    assert cad, findings
    assert cad[0].severity == "info"
    assert cad[0].location == "lockdown"


def test_findings_ordered_error_warning_info():
    # A model + policy set that triggers all three severities at once.
    model = parse_model(
        "model\n  schema 1.1\ntype user\ntype doc\n  relations\n    define viewer: editr\n"
    )
    policies = [
        {"id": "deny-all", "effect": "deny", "resource": "*", "actions": ["*"]},
        {"id": "allow-x", "effect": "allow", "resource": "doc:1", "actions": ["read"]},
    ]
    findings = analyze_model(model, policies)
    severities = [f.severity for f in findings]
    order = {"error": 0, "warning": 1, "info": 2}
    assert severities == sorted(severities, key=lambda s: order[s]), severities
    # error (dangling) -> warning (shadowed allow) -> info (catch-all + conflict)
    assert "dangling-reference" in _codes(findings)
    assert "policy-shadowed-allow" in _codes(findings)
    assert "catch-all-deny" in _codes(findings)


def test_no_policies_skips_policy_checks():
    findings = analyze_model(parse_model(CLEAN_DSL))
    assert all(not f.code.startswith("policy") and f.code != "catch-all-deny" for f in findings)
