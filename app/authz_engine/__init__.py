"""Bastionary authorization engine — the shared core behind the Bastionary service.

Storage- and identity-agnostic fine-grained authorization: RBAC + ABAC +
ReBAC/FGA (Google-Zanzibar relationship tuples) behind one ``check`` and one
``explain``. Embed it directly (``InMemoryStore``) or back it with the
SQLAlchemy store in the Bastionary service.

    from authz_engine import AuthorizationEngine, InMemoryStore, parse_model

    engine = AuthorizationEngine(InMemoryStore())
    await engine.put_model(parse_model(MODEL_TEXT))
    await engine.write_tuple(object="document:readme", relation="viewer", subject="user:alice")
    decision = await engine.check(subject="user:alice", action="viewer", resource="document:readme")
    assert decision.allowed
"""

from .abac import eval_condition
from .abac import evaluate as evaluate_policies
from .analyze import Finding, analyze_model
from .assertions import AssertionResult, run_assertions
from .assertions import summarize as summarize_assertions
from .dsl import DSLParseError, parse_model, to_dsl
from .engine import AuthorizationEngine
from .expand import list_subjects
from .model import (
    AuthorizationModel,
    ComputedUserset,
    Exclusion,
    Intersection,
    This,
    TupleToUserset,
    TypeModel,
    Union,
    validate_references,
)
from .rebac import check_relation, explain_relation
from .store import InMemoryStore, ModelStore, OverlayStore, PolicyStore, Store, TupleStore
from .types import Decision, Effect, TraceStep, Tuple

__version__ = "0.1.0"

__all__ = [
    "AssertionResult",
    "AuthorizationEngine",
    "AuthorizationModel",
    "ComputedUserset",
    "DSLParseError",
    "Decision",
    "Effect",
    "Exclusion",
    "Finding",
    "InMemoryStore",
    "Intersection",
    "ModelStore",
    "OverlayStore",
    "PolicyStore",
    "Store",
    "This",
    "TraceStep",
    "Tuple",
    "TupleStore",
    "TupleToUserset",
    "TypeModel",
    "Union",
    "__version__",
    "analyze_model",
    "check_relation",
    "eval_condition",
    "evaluate_policies",
    "explain_relation",
    "list_subjects",
    "parse_model",
    "run_assertions",
    "summarize_assertions",
    "to_dsl",
    "validate_references",
]
