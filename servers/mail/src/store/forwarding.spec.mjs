// Shared store-contract tests for the per-account forwarding setting. The same
// cases must hold in every store implementation (memoryStore and sqliteStore).

export function runForwardingContract(makeStore, { test, assert }) {
  const seed = () => {
    const s = makeStore();
    const a = s.createAccount({ email: "me@mail.example.net", oidcSubject: "sub-1" });
    return { s, accountId: a.id };
  };

  test("getForwarding returns null when unset", () => {
    const { s, accountId } = seed();
    assert.equal(s.getForwarding(accountId), null);
  });

  test("setForwarding then getForwarding returns the same values", () => {
    const { s, accountId } = seed();
    s.setForwarding(accountId, { address: "away@example.com", keepCopy: false, verified: true });
    assert.deepEqual(s.getForwarding(accountId), {
      address: "away@example.com",
      keepCopy: false,
      verified: true,
    });
  });

  test("setForwarding defaults keepCopy to true and verified to false", () => {
    const { s, accountId } = seed();
    s.setForwarding(accountId, { address: "away@example.com" });
    assert.deepEqual(s.getForwarding(accountId), {
      address: "away@example.com",
      keepCopy: true,
      verified: false,
    });
  });

  test("setForwarding normalizes non-boolean flags to booleans", () => {
    const { s, accountId } = seed();
    s.setForwarding(accountId, { address: "away@example.com", keepCopy: 0, verified: 1 });
    const got = s.getForwarding(accountId);
    assert.strictEqual(got.keepCopy, false);
    assert.strictEqual(got.verified, true);
  });

  test("setForwarding again replaces the previous setting", () => {
    const { s, accountId } = seed();
    s.setForwarding(accountId, { address: "first@example.com", keepCopy: false, verified: true });
    s.setForwarding(accountId, { address: "second@example.com" });
    assert.deepEqual(s.getForwarding(accountId), {
      address: "second@example.com",
      keepCopy: true,
      verified: false,
    });
  });

  test("clearForwarding returns getForwarding to null", () => {
    const { s, accountId } = seed();
    s.setForwarding(accountId, { address: "away@example.com", keepCopy: true, verified: true });
    s.clearForwarding(accountId);
    assert.equal(s.getForwarding(accountId), null);
  });

  test("forwarding settings are isolated between accounts", () => {
    const { s, accountId } = seed();
    const other = s.createAccount({ email: "alice@mail.example.net", oidcSubject: "sub-alice" });
    s.setForwarding(accountId, { address: "mine@example.com", keepCopy: false, verified: true });
    assert.equal(s.getForwarding(other.id), null, "other account unaffected by set");

    s.setForwarding(other.id, { address: "alice@example.com" });
    s.clearForwarding(other.id);
    assert.deepEqual(s.getForwarding(accountId), {
      address: "mine@example.com",
      keepCopy: false,
      verified: true,
    }, "first account unaffected by other's clear");
  });

  test("stateOf Forwarding changes on set", () => {
    const { s, accountId } = seed();
    const before = s.stateOf(accountId, "Forwarding");
    s.setForwarding(accountId, { address: "away@example.com" });
    const after = s.stateOf(accountId, "Forwarding");
    assert.notEqual(after, before);
  });
}
