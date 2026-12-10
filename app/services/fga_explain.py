from sqlalchemy import select, and_
from services.fga_service import FGATuple

async def _explain(db, object_type, object_id, relation, subject_type, subject_id, namespace, depth, max_depth, visited, trace):
    if depth > max_depth:
        trace.append({"depth": depth, "step": "max depth reached", "kind": "direct", "matched": False})
        return False
    key = (object_type, object_id, relation, subject_type, subject_id)
    if key in visited:
        trace.append({"depth": depth, "step": "cycle detected, already visited", "kind": "direct", "matched": False})
        return False
    visited.add(key)
    direct_stmt = select( FGATuple).where(and_(
        FGATuple.namespace == namespace,
        FGATuple.object_type == object_type,
        FGATuple.object_id == object_id,
        FGATuple.relation == relation,
        FGATuple.subject_type == subject_type,
        FGATuple.subject_id == subject_id,
        FGATuple.subject_relation.is_(None),
    ))
    direct = (await db.execute(direct_stmt)).scalars().first()
    trace.append({
        "depth": depth,
        "step": f"direct tuple {object_type}:{object_id}#{relation}@{subject_type}:{subject_id}",
        "kind": "direct",
        "matched": direct is not None,
    })
    if direct is not None:
        return True
    userset_stmt = select( FGATuple).where(and_(
        FGATuple.namespace == namespace,
        FGATuple.object_type == object_type,
        FGATuple.object_id == object_id,
        FGATuple.relation == relation,
        FGATuple.subject_relation.isnot(None),
    ))
    usersets = (await db.execute(userset_stmt)).scalars().all()
    for ut in usersets:
        trace.append({
            "depth": depth,
            "step": f"expand userset {ut.subject_type}:{ut.subject_id}#{ut.subject_relation}",
            "kind": "userset",
            "matched": False,
        })
        if await _explain(db, ut.subject_type, ut.subject_id, ut.subject_relation, subject_type, subject_id, namespace, depth + 1, max_depth, visited, trace):
            trace.append({"depth": depth, "step": "userset path resolved", "kind": "userset", "matched": True})
            return True
    return False

async def explain_check(db, *, object_type, object_id, relation, subject_type, subject_id, namespace="default", max_depth=5):
    trace = []
    allowed = await _explain(db, object_type, object_id, relation, subject_type, subject_id, namespace, 0, max_depth, set(), trace)
    reason = "Direct or userset relation tuple matched" if allowed else "No matching relation tuple or userset path found"
    return {
        "allowed": allowed,
        "object": f"{object_type}:{object_id}",
        "relation": relation,
        "subject": f"{subject_type}:{subject_id}",
        "trace": trace,
        "reason": reason,
    }
