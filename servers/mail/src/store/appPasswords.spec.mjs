// Shared store-contract tests for app passwords (hashes only). The same cases
// must hold in every store implementation (memoryStore and sqliteStore).

export function runAppPasswordContract(makeStore, { test, assert }) {
  const seed = () => {
    const s = makeStore();
    const a = s.createAccount({ email: "me@mail.example.net", oidcSubject: "sub-1" });
    const b = s.createAccount({ email: "you@mail.example.net", oidcSubject: "sub-2" });
    return { s, accountId: a.id, otherId: b.id };
  };

  test("listAppPasswords is empty for a new account", () => {
    const { s, accountId } = seed();
    assert.deepEqual(s.listAppPasswords(accountId), []);
  });

  test("addAppPassword returns a record and list returns it with the hash", () => {
    const { s, accountId } = seed();
    const rec = s.addAppPassword(accountId, { label: "Phone", hash: "scrypt$h1" });
    assert.ok(rec.id);
    assert.equal(rec.label, "Phone");
    assert.equal(rec.hash, "scrypt$h1");
    assert.equal(typeof rec.createdAt, "number");
    assert.equal(rec.lastUsedAt, null);
    assert.deepEqual(s.listAppPasswords(accountId), [rec]);
  });

  test("records are scoped to their account", () => {
    const { s, accountId, otherId } = seed();
    const rec = s.addAppPassword(accountId, { label: "Phone", hash: "scrypt$h1" });
    assert.deepEqual(s.listAppPasswords(otherId), []);
    assert.equal(s.deleteAppPassword(otherId, rec.id), false);
    assert.equal(s.listAppPasswords(accountId).length, 1);
  });

  test("deleteAppPassword removes only that record", () => {
    const { s, accountId } = seed();
    const a = s.addAppPassword(accountId, { label: "A", hash: "h-a" });
    const b = s.addAppPassword(accountId, { label: "B", hash: "h-b" });
    assert.equal(s.deleteAppPassword(accountId, a.id), true);
    assert.equal(s.deleteAppPassword(accountId, a.id), false);
    assert.deepEqual(s.listAppPasswords(accountId).map((r) => r.id), [b.id]);
  });

  test("touchAppPassword sets lastUsedAt", () => {
    const { s, accountId } = seed();
    const a = s.addAppPassword(accountId, { label: "A", hash: "h-a" });
    s.touchAppPassword(accountId, a.id, 1234);
    assert.equal(s.listAppPasswords(accountId)[0].lastUsedAt, 1234);
  });

  test("list is ordered oldest first", () => {
    const { s, accountId } = seed();
    const ids = ["1", "2", "3"].map((n) => s.addAppPassword(accountId, { label: n, hash: n }).id);
    assert.deepEqual(s.listAppPasswords(accountId).map((r) => r.id), ids);
  });
}
