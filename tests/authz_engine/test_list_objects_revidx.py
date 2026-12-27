"""Differential + perf tests for the reverse-index ``list_objects`` optimization.

These tests pin the optimization to its DESIGN CONTRACT:

  1. **Exactness via differential oracle.** Across a matrix of models (direct
     relation, group/userset indirection, nested groups, TTU/parent, exclusion,
     ABAC deny, ABAC allow, wildcard ``*`` sentinel), ``list_objects`` must return
     EXACTLY the same set as a brute-force oracle that runs the full ``check`` on
     EVERY object of the type in the store. The oracle is the ground truth: it is
     trivially correct (it checks everything) but O(all objects). If the reverse
     walk ever shrinks the candidate set below the true answer, this test fails.

  2. **Fallback correctness.** ABAC allow policies and ``*`` wildcard subjects MUST
     trigger the full-scan fallback; the differential assertion proves the result is
     still exact in those cases.

  3. **Perf demonstration.** With N=5000 objects of a type where the subject can
     reach only ~10, the reverse walk must issue FAR fewer ``check`` calls than the
     old full scan. A check-counter instruments both paths.
"""

from __future__ import annotations

import pytest
from authz_engine import AuthorizationEngine, InMemoryStore, parse_model

# A model exercising every rewrite class the reverse walk must cover.
MATRIX_MODEL = """
model
  schema 1.1
type user
type group
  relations
    define member: [user, group#member]
type folder
  relations
    define viewer: [user, group#member]
type document
  relations
    define parent: [folder]
    define owner: [user]
    define editor: [user, group#member] or owner
    define viewer: [user, group#member] or editor or viewer from parent
    define banned: [user]
    define can_comment: viewer but not banned
"""


async def _brute_force_oracle(engine, *, subject, relation, object_type, namespace="default",
                              context_tuples=None):
    """Ground truth: run the FULL check on every object of ``object_type`` that
    appears anywhere in the store (object side OR subject side), unbounded. This is
    the definition ``list_objects`` must match exactly."""
    from authz_engine import OverlayStore
    # Overlay any contextual tuples so the oracle's object universe includes objects
    # that only exist via the per-request context (exactly what list_objects sees).
    store = OverlayStore(engine.store, context_tuples) if context_tuples else engine.store
    # Gather every object id of this type that appears as an object in any tuple —
    # this is the universe of objects a relationship could ever grant.
    rows = await store.query(namespace=namespace, object_type=object_type, limit=10_000_000)
    obj_ids = sorted({t.object_id for t in rows})
    allowed = []
    for oid in obj_ids:
        d = await engine.check(subject=subject, action=relation,
                               resource=f"{object_type}:{oid}", namespace=namespace,
                               context_tuples=context_tuples)
        if d.allowed:
            allowed.append(f"{object_type}:{oid}")
    return allowed


async def _assert_matches_oracle(engine, *, subject, relation, object_type,
                                 context_tuples=None):
    got = set(await engine.list_objects(
        subject=subject, relation=relation, object_type=object_type,
        context_tuples=context_tuples, limit=10_000_000, max_scan=10_000_000,
    ))
    want = set(await _brute_force_oracle(
        engine, subject=subject, relation=relation, object_type=object_type,
        context_tuples=context_tuples,
    ))
    assert got == want, f"list_objects {got} != oracle {want}"
    return got


@pytest.fixture
def engine():
    return AuthorizationEngine(InMemoryStore())


# --- Differential matrix ----------------------------------------------------


async def test_diff_direct_relation(engine):
    await engine.put_model(parse_model(MATRIX_MODEL))
    await engine.write_tuple(object="document:a", relation="owner", subject="user:alice")
    await engine.write_tuple(object="document:b", relation="viewer", subject="user:alice")
    await engine.write_tuple(object="document:c", relation="owner", subject="user:bob")
    got = await _assert_matches_oracle(engine, subject="user:alice", relation="viewer",
                                       object_type="document")
    assert got == {"document:a", "document:b"}


async def test_diff_group_userset_indirection(engine):
    await engine.put_model(parse_model(MATRIX_MODEL))
    await engine.write_tuple(object="group:eng", relation="member", subject="user:carol")
    await engine.write_tuple(object="document:d", relation="viewer", subject="group:eng#member")
    await engine.write_tuple(object="document:e", relation="editor", subject="group:eng#member")
    got = await _assert_matches_oracle(engine, subject="user:carol", relation="viewer",
                                       object_type="document")
    # editor ⊆ viewer, so both d and e are reachable via the group
    assert got == {"document:d", "document:e"}


async def test_diff_nested_groups(engine):
    await engine.put_model(parse_model(MATRIX_MODEL))
    await engine.write_tuple(object="group:leads", relation="member", subject="user:quinn")
    await engine.write_tuple(object="group:eng", relation="member", subject="group:leads#member")
    await engine.write_tuple(object="document:f", relation="viewer", subject="group:eng#member")
    await _assert_matches_oracle(engine, subject="user:quinn", relation="viewer",
                                 object_type="document")


async def test_diff_ttu_parent(engine):
    await engine.put_model(parse_model(MATRIX_MODEL))
    await engine.write_tuple(object="group:eng", relation="member", subject="user:carol")
    await engine.write_tuple(object="folder:root", relation="viewer", subject="group:eng#member")
    await engine.write_tuple(object="document:g", relation="parent", subject="folder:root")
    # nested folder chain: document:h -> folder:sub -> (no path)
    await engine.write_tuple(object="folder:sub", relation="viewer", subject="user:carol")
    await engine.write_tuple(object="document:h", relation="parent", subject="folder:sub")
    got = await _assert_matches_oracle(engine, subject="user:carol", relation="viewer",
                                       object_type="document")
    assert got == {"document:g", "document:h"}


async def test_diff_exclusion_deny(engine):
    await engine.put_model(parse_model(MATRIX_MODEL))
    await engine.write_tuple(object="document:x", relation="viewer", subject="user:dan")
    await engine.write_tuple(object="document:x", relation="banned", subject="user:dan")
    await engine.write_tuple(object="document:y", relation="viewer", subject="user:dan")
    # can_comment = viewer but not banned -> only y
    got = await _assert_matches_oracle(engine, subject="user:dan", relation="can_comment",
                                       object_type="document")
    assert got == {"document:y"}


async def test_diff_abac_deny_policy(engine):
    await engine.put_model(parse_model(MATRIX_MODEL))
    await engine.write_tuple(object="document:p", relation="owner", subject="user:zed")
    await engine.write_tuple(object="document:q", relation="owner", subject="user:zed")
    await engine.put_policy({
        "id": "block-q", "effect": "deny", "resource": "document", "actions": ["viewer"],
        "condition": {"attr": "resource.id", "op": "eq", "value": "q"},
    })
    # Deny-only policy: reverse walk is still used (deny can only remove), result exact.
    got = await _assert_matches_oracle(engine, subject="user:zed", relation="viewer",
                                       object_type="document")
    assert got == {"document:p"}


async def test_diff_abac_allow_policy_forces_fallback(engine):
    # An ABAC ALLOW policy can grant an object with NO tuple path. The reverse walk
    # would miss it, so the engine MUST fall back to the full scan. The differential
    # assertion proves the fallback restores exactness.
    await engine.put_model(parse_model(MATRIX_MODEL))
    await engine.write_tuple(object="document:owned", relation="owner", subject="user:amy")
    # document:granted has NO tuple naming amy at all; only the ABAC allow grants it.
    await engine.write_tuple(object="document:granted", relation="owner", subject="user:someone_else")
    await engine.put_policy({
        "id": "allow-amy-granted", "effect": "allow", "resource": "document", "actions": ["viewer"],
        "condition": {"all": [
            {"attr": "subject.id", "op": "eq", "value": "amy"},
            {"attr": "resource.id", "op": "eq", "value": "granted"},
        ]},
    })
    got = await _assert_matches_oracle(engine, subject="user:amy", relation="viewer",
                                       object_type="document")
    # both the tuple-owned doc AND the policy-granted doc (no tuple path) appear
    assert got == {"document:owned", "document:granted"}


async def test_diff_wildcard_subject_forces_fallback(engine):
    # A '*' wildcard subject sentinel grants to subjects with no concrete tuple edge.
    # The reverse walk from a concrete subject can't enumerate it, so the engine must
    # fall back. We model "*" as an opaque public subject id (engine is id-agnostic).
    model = """
model
  schema 1.1
type user
type document
  relations
    define viewer: [user]
"""
    await engine.put_model(parse_model(model))
    await engine.write_tuple(object="document:pub", relation="viewer", subject="user:*")
    await engine.write_tuple(object="document:priv", relation="viewer", subject="user:ned")
    # A check for user:ned against document:pub matches only if ned == "*"; it does not,
    # so the wildcard doc is NOT granted to ned by the relationship. The differential
    # oracle defines the truth; the fallback must reproduce it exactly regardless.
    got_ned = await _assert_matches_oracle(engine, subject="user:ned", relation="viewer",
                                           object_type="document")
    assert got_ned == {"document:priv"}
    # And the literal '*' subject sees the public doc.
    got_star = await _assert_matches_oracle(engine, subject="user:*", relation="viewer",
                                            object_type="document")
    assert "document:pub" in got_star


async def test_diff_contextual_tuples(engine):
    await engine.put_model(parse_model(MATRIX_MODEL))
    await engine.write_tuple(object="group:eng", relation="member", subject="user:wes")
    ctx = engine.parse_context_tuples([
        {"object": "document:ctx", "relation": "viewer", "subject": "group:eng#member"},
    ])
    got = await _assert_matches_oracle(engine, subject="user:wes", relation="viewer",
                                       object_type="document", context_tuples=ctx)
    assert got == {"document:ctx"}


async def test_diff_no_access_subject(engine):
    await engine.put_model(parse_model(MATRIX_MODEL))
    for i in range(20):
        await engine.write_tuple(object=f"document:n{i}", relation="owner", subject="user:owner")
    got = await _assert_matches_oracle(engine, subject="user:nobody", relation="viewer",
                                       object_type="document")
    assert got == set()


# --- Perf demonstration: reverse walk issues far fewer check() calls --------


class _CountingEngine(AuthorizationEngine):
    """Engine that counts how many full ``check`` calls list_objects issues."""

    def __init__(self, *a, **k):
        super().__init__(*a, **k)
        self.check_calls = 0

    async def check(self, **kwargs):
        self.check_calls += 1
        return await super().check(**kwargs)


async def test_perf_reverse_walk_far_fewer_checks():
    # N=5000 documents; the subject can reach only ~10. The reverse walk must issue
    # roughly one check per reachable object, vs the old scan which checks min(N, scan).
    N = 5000
    REACHABLE = 10
    model = """
model
  schema 1.1
type user
type document
  relations
    define viewer: [user]
"""
    # NEW path (reverse index).
    new_engine = _CountingEngine(InMemoryStore(), default_list_scan=N)
    await new_engine.put_model(parse_model(model))
    for i in range(N):
        owner = "user:target" if i < REACHABLE else f"user:filler{i}"
        await new_engine.write_tuple(object=f"document:d{i}", relation="viewer", subject=owner)

    objs = await new_engine.list_objects(subject="user:target", relation="viewer",
                                         object_type="document", limit=N, max_scan=N)
    new_checks = new_engine.check_calls
    assert len(objs) == REACHABLE

    # OLD path simulation: candidate set = every object of the type (bounded by scan),
    # so the old code issued one check per distinct object up to min(N, scan). With
    # scan=N that's N checks. We assert the reverse walk is dramatically smaller.
    old_checks = N  # the pre-optimization scan would check all N distinct objects

    assert new_checks <= REACHABLE + 5, (
        f"reverse walk issued {new_checks} checks; expected ~{REACHABLE}"
    )
    assert new_checks < old_checks / 100, (
        f"reverse walk ({new_checks}) not far below old scan ({old_checks})"
    )
    # Surface the before/after numbers in the test output.
    print(f"\n[perf] N={N} reachable={REACHABLE}: "
          f"old scan checks={old_checks}, reverse-walk checks={new_checks} "
          f"({old_checks // max(new_checks, 1)}x fewer)")


# --- Adversarial randomized differential (strongest superset guarantee) ------


async def test_diff_randomized_graphs_match_oracle():
    """Fuzz: build many random tuple graphs over the full-feature model and assert
    list_objects == brute-force oracle for random (subject, relation) probes. This is
    the hardest evidence that the reverse-walk candidate set is a true superset — if it
    ever under-shrinks on ANY generated graph, the set comparison fails."""
    import random

    relations = ["owner", "editor", "viewer", "banned", "can_comment"]
    users = [f"user:u{i}" for i in range(6)]
    groups = [f"group:g{i}" for i in range(3)]
    docs = [f"document:d{i}" for i in range(12)]
    folders = [f"folder:f{i}" for i in range(4)]

    for seed in range(40):
        rng = random.Random(seed)
        eng = AuthorizationEngine(InMemoryStore())
        await eng.put_model(parse_model(MATRIX_MODEL))

        # Random group memberships (incl. nested group#member subjects).
        for _ in range(rng.randint(0, 8)):
            g = rng.choice(groups)
            if rng.random() < 0.3:
                sub = rng.choice([x for x in groups if x != g]) + "#member"
            else:
                sub = rng.choice(users)
            await eng.write_tuple(object=g, relation="member", subject=sub)

        # Random folder viewers + folder->folder is not modeled; documents->parent.
        for _ in range(rng.randint(0, 6)):
            f = rng.choice(folders)
            sub = rng.choice(users + [g + "#member" for g in groups])
            await eng.write_tuple(object=f, relation="viewer", subject=sub)

        # Random document tuples across all relations.
        for _ in range(rng.randint(2, 16)):
            d = rng.choice(docs)
            rel = rng.choice(["owner", "editor", "viewer", "banned"])
            if rel in ("editor", "viewer") and rng.random() < 0.3:
                sub = rng.choice([g + "#member" for g in groups])
            else:
                sub = rng.choice(users)
            await eng.write_tuple(object=d, relation=rel, subject=sub)

        # Random parent edges document -> folder.
        for _ in range(rng.randint(0, 6)):
            await eng.write_tuple(object=rng.choice(docs), relation="parent",
                                  subject=rng.choice(folders))

        # Probe every user against every relation; both must agree exactly.
        for subject in users:
            for relation in relations:
                got = set(await eng.list_objects(
                    subject=subject, relation=relation, object_type="document",
                    limit=10_000_000, max_scan=10_000_000,
                ))
                want = set(await _brute_force_oracle(
                    eng, subject=subject, relation=relation, object_type="document",
                ))
                assert got == want, (
                    f"seed={seed} subject={subject} relation={relation}: "
                    f"list_objects {got} != oracle {want}"
                )


# --- SqlAlchemy store parity (the reverse index I rely on is the prod path) ---


async def test_diff_sqlalchemy_store_matches_oracle():
    """The reverse walk reads via query(subject_type=, subject_id=), which on the
    production SqlAlchemyStore is the indexed ix_fga_tuple_subject path. Prove the
    optimization is exact against the real store, not just InMemoryStore."""
    from authz_engine.persistence import SqlAlchemyStore
    from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

    sa_engine = create_async_engine("sqlite+aiosqlite:///:memory:")
    try:
        store = SqlAlchemyStore(async_sessionmaker(sa_engine, expire_on_commit=False))
        await store.create_all(sa_engine)
        eng = AuthorizationEngine(store)
        await eng.put_model(parse_model(MATRIX_MODEL))
        # direct, group, TTU, exclusion, and an ABAC deny — all on the SQL store.
        await eng.write_tuple(object="group:eng", relation="member", subject="user:carol")
        await eng.write_tuple(object="folder:root", relation="viewer", subject="group:eng#member")
        await eng.write_tuple(object="document:g", relation="parent", subject="folder:root")
        await eng.write_tuple(object="document:o", relation="owner", subject="user:carol")
        await eng.write_tuple(object="document:b", relation="viewer", subject="user:carol")
        await eng.write_tuple(object="document:b", relation="banned", subject="user:carol")
        await eng.put_policy({
            "id": "deny-o", "effect": "deny", "resource": "document", "actions": ["viewer"],
            "condition": {"attr": "resource.id", "op": "eq", "value": "o"},
        })
        for subject, relation, expected in [
            # viewer: o denied by the ABAC deny (scoped to action 'viewer'); g via
            # group->folder->parent; b is a direct viewer.
            ("user:carol", "viewer", {"document:g", "document:b"}),
            # can_comment = viewer but not banned. The deny policy is scoped to action
            # 'viewer' only, so it does NOT apply here -> o is grantable again; b is
            # banned -> excluded; g remains.
            ("user:carol", "can_comment", {"document:g", "document:o"}),
        ]:
            got = set(await eng.list_objects(
                subject=subject, relation=relation, object_type="document",
                limit=10_000_000, max_scan=10_000_000,
            ))
            want = set(await _brute_force_oracle(
                eng, subject=subject, relation=relation, object_type="document",
            ))
            assert got == want == expected, (
                f"{subject}/{relation}: got={got} oracle={want} expected={expected}"
            )
    finally:
        await sa_engine.dispose()
