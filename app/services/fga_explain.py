"""FGA.EXPLAIN: why a check allowed or denied, step by step.

The trace comes from the authorization engine, so EXPLAIN and CHECK always
agree on the answer.
"""
from services.fga_service import engine_for


async def explain_check(db, *, object_type, object_id, relation, subject_type, subject_id,
                        namespace="default", max_depth=5):
    decision = await engine_for(db, max_depth=max_depth).explain(
        subject=f"{subject_type}:{subject_id}",
        action=relation,
        resource=f"{object_type}:{object_id}",
        namespace=namespace,
    )
    return {
        "allowed": decision.allowed,
        "object": f"{object_type}:{object_id}",
        "relation": relation,
        "subject": f"{subject_type}:{subject_id}",
        "trace": [
            {"depth": t.depth, "step": t.step, "kind": t.kind, "matched": t.matched}
            for t in decision.trace
        ],
        "reason": decision.reason,
    }
