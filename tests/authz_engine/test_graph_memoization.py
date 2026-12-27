"""Regression: the ReBAC graph evaluator must not re-resolve the same node once
per path (exponential fan-out), and the per-request memo that prevents it must
stay SOUND in the presence of cycles.

Pre-fix, a check over a layered DAG with B^L distinct paths but only ~B*L
distinct nodes issued ~B^L store lookups (measured: 128 tuples -> 174k lookups,
~3.9s; 200+ tuples -> >120s). A single `check` is reachable by any non-admin key
and amplified up to 1000x by batch-check, so this was a DoS in the core product.
The fix adds a cycle-aware per-request resolution memo + a fail-closed budget.
"""


from authz_engine import AuthorizationEngine, InMemoryStore, parse_model


class CountingStore(InMemoryStore):
    """InMemoryStore that counts graph-node lookups (list_for_object calls)."""

    def __init__(self) -> None:
        super().__init__()
        self.lookups = 0

    async def list_for_object(self, **kwargs):
        self.lookups += 1
        return await super().list_for_object(**kwargs)


DIAMOND_MODEL = """
model
  schema 1.1
type user
type folder
  relations
    define parent: [folder]
    define viewer: [user] or viewer from parent
"""


async def _build_lattice(engine, levels: int, width: int = 2) -> str:
    """A layered DAG: each node at level i has `parent` tuples to EVERY node at
    level i-1. Path count is width**levels but distinct nodes is width*levels, so
    it isolates the re-resolution blowup. Returns a top-level object ref."""
    await engine.put_model(parse_model(DIAMOND_MODEL))
    for i in range(1, levels + 1):
        for a in range(width):
            for b in range(width):
                await engine.write_tuple(
                    object=f"folder:l{i}_n{a}",
                    relation="parent",
                    subject=f"folder:l{i-1}_n{b}",
                )
    return f"folder:l{levels}_n0"


async def test_no_exponential_re_resolution_on_deny():
    # No granting tuple anywhere -> forces a FULL traversal -> DENY. This is the
    # worst case: pre-fix it issued O(width**levels) lookups.
    store = CountingStore()
    engine = AuthorizationEngine(store)
    top = await _build_lattice(engine, levels=18, width=2)  # 2**18 = 262144 paths
    store.lookups = 0  # ignore the writes above; count only the check
    d = await engine.check(subject="user:nobody", action="viewer", resource=top)
    assert not d.allowed
    # Distinct nodes is ~width*levels*2 relations; memoization keeps lookups
    # linear. Pre-fix this was ~262144+. A few hundred is a generous ceiling.
    assert store.lookups < 500, f"expected bounded lookups, got {store.lookups}"


async def test_diamond_grant_still_resolves_correctly():
    # Same lattice but a real grant at the bottom: memoized DENY of sibling
    # subtrees must NOT mask the genuine ALLOW path.
    engine = AuthorizationEngine(InMemoryStore())
    top = await _build_lattice(engine, levels=12, width=2)
    await engine.write_tuple(
        object="folder:l0_n1", relation="viewer", subject="user:granted"
    )
    assert (await engine.check(subject="user:granted", action="viewer", resource=top)).allowed
    assert not (await engine.check(subject="user:other", action="viewer", resource=top)).allowed


async def test_cycle_aware_memo_stays_sound():
    # A cycle among folders must not let the memo cache a stack-dependent cutoff
    # and return a wrong answer. parent cycle f0<->f1<->f2; only f_grant (outside
    # the cycle) actually grants the user via a parent edge.
    engine = AuthorizationEngine(InMemoryStore())
    await engine.put_model(parse_model(DIAMOND_MODEL))
    # 3-node parent cycle
    await engine.write_tuple(object="folder:c0", relation="parent", subject="folder:c1")
    await engine.write_tuple(object="folder:c1", relation="parent", subject="folder:c2")
    await engine.write_tuple(object="folder:c2", relation="parent", subject="folder:c0")
    # a granting folder reachable from c0
    await engine.write_tuple(object="folder:c0", relation="parent", subject="folder:g")
    await engine.write_tuple(object="folder:g", relation="viewer", subject="user:alice")
    # alice reaches viewer on every cycle node via folder:g — cycles must not
    # cause a wrong DENY, and must not hang.
    for n in ("c0", "c1", "c2"):
        assert (await engine.check(subject="user:alice", action="viewer", resource=f"folder:{n}")).allowed
    # bob has no grant anywhere -> DENY on every node, no infinite loop.
    for n in ("c0", "c1", "c2"):
        assert not (await engine.check(subject="user:bob", action="viewer", resource=f"folder:{n}")).allowed


async def test_memo_not_poisoned_by_depth_exhausted_sibling():
    # Regression for a memo soundness bug (found in adversarial review): a node's
    # result depends on the remaining depth budget, so a False produced by hitting
    # max_depth on a LONG arm must not be cached and then served on a SHORT arm
    # where the same node legitimately resolves True.
    #
    # `access: r3 or r1` is a Union evaluated in DSL order (r3 first — the LONG
    # arm — then r1, the SHORT arm), so the trigger order is deterministic
    # regardless of store iteration. Relation `r1` (on doc:x) is the shared node:
    #   - via r3 (first):  access(0)->r3(1)->r2(2)->r1(3)->r0(4 > max=3) EXHAUSTED
    #                      -> r1@depth3 = False
    #   - via r1 (second): access(0)->r1(1)->r0(2)->g(3 <= max) = grant
    #                      -> r1@depth1 = True
    # Correct answer = True. A depth-blind memo caches r1=False from the long arm
    # and wrongly DENIES; the depth-keyed memo recomputes r1 at depth 1 -> True.
    model = """
model
  schema 1.1
type user
type doc
  relations
    define g: [user]
    define r0: g
    define r1: r0
    define r2: r1
    define r3: r2
    define access: r3 or r1
"""
    eng = AuthorizationEngine(InMemoryStore(), max_depth=3)
    await eng.put_model(parse_model(model))
    await eng.write_tuple(object="doc:x", relation="g", subject="user:u")
    d = await eng.check(subject="user:u", action="access", resource="doc:x")
    assert d.allowed, "short-arm grant must win; memo must not cache a depth-exhausted DENY"
    # explain (memo disabled) must agree with check (memo enabled).
    e = await eng.explain(subject="user:u", action="access", resource="doc:x")
    assert e.allowed == d.allowed


async def test_resolution_budget_fails_closed():
    # With a tiny budget, an over-large traversal must DENY (fail closed), never
    # error or allow.
    from authz_engine.rebac import check_relation
    store = InMemoryStore()
    engine = AuthorizationEngine(store)
    top = await _build_lattice(engine, levels=8, width=2)
    o_type, o_id = top.split(":", 1)
    model = await store.get_model("default")
    allowed = await check_relation(
        store, model, object_type=o_type, object_id=o_id, relation="viewer",
        subject_type="user", subject_id="nobody", namespace="default",
        max_resolutions=3,
    )
    assert allowed is False
