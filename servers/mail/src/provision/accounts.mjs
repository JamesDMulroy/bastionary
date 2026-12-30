const DEFAULT_MAILBOXES = [
  ["inbox", "Inbox"],
  ["drafts", "Drafts"],
  ["sent", "Sent"],
  ["trash", "Trash"],
  ["junk", "Junk"],
  ["archive", "Archive"],
];

const validEmail = (email) => {
  if (typeof email !== "string") return false;
  const at = email.indexOf("@");
  return at > 0 && at === email.lastIndexOf("@") && at < email.length - 1;
};

export function ensureDefaultMailboxes(store, accountId) {
  const have = new Set(store.listMailboxes(accountId).map((m) => m.role));
  const created = [];
  for (const [role, name] of DEFAULT_MAILBOXES) {
    if (have.has(role)) continue;
    store.createMailbox(accountId, { name, role });
    created.push(role);
  }
  return created;
}

export function provisionAccounts(store, list) {
  return list.map(({ email, displayName = null, oidcSubject = null }) => {
    if (!validEmail(email)) return { email, created: false, error: "bad_email" };
    let account = store.getAccountByEmail(email);
    const created = !account;
    if (!account) {
      account = store.createAccount({ email, oidcSubject, displayName });
    }
    ensureDefaultMailboxes(store, account.id);
    const want = email.toLowerCase();
    const hasIdentity = store.listIdentities(account.id).some((i) => (i.email ?? "").toLowerCase() === want);
    if (!hasIdentity) store.addIdentity(account.id, { email, name: displayName });
    return { email, accountId: account.id, created };
  });
}
