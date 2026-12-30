import { readFileSync } from "node:fs";
import { createMemoryStore } from "../store/memoryStore.mjs";
import { splitMbox } from "./mbox.mjs";
import { importMessages } from "./importMessages.mjs";

const fail = (msg) => {
  console.error(msg);
  process.exit(1);
};

const args = process.argv.slice(2);
const apply = args.includes("--apply");
const pos = args.filter((a) => !a.startsWith("--"));
if (pos.length !== 3 || args.some((a) => a.startsWith("--") && a !== "--apply")) {
  fail("usage: node importCli.mjs <email> <mailbox-role> <file.mbox> [--apply]");
}
const [email, role, file] = pos;

let text;
try {
  text = readFileSync(file, "utf8");
} catch {
  fail("cannot read mbox file");
}

let store;
if (apply && process.env.MAILSERVER_DB) {
  const { createSqliteStore } = await import("../store/sqliteStore.mjs");
  store = createSqliteStore(process.env.MAILSERVER_DB);
} else {
  store = createMemoryStore();
  console.log(apply ? "applying to in-memory store (MAILSERVER_DB not set)" : "dry run: throwaway memory store, nothing persisted (use --apply)");
}

const account = store.getAccountByEmail(email);
if (!account) fail(`account not found: ${email}`);
const mailbox = store.mailboxByRole(account.id, role);
if (!mailbox) fail(`mailbox with role not found: ${role}`);

const { imported, skipped } = importMessages(store, account.id, mailbox.id, splitMbox(text));
console.log(`imported ${imported} skipped ${skipped}`);
