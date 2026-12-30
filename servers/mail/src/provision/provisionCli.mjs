import { readFileSync } from "node:fs";
import { createMemoryStore } from "../store/memoryStore.mjs";
import { provisionAccounts } from "./accounts.mjs";

const usage = () => {
  console.error("usage: node provisionCli.mjs <accounts.json> [--apply]");
  process.exit(1);
};

const args = process.argv.slice(2);
const apply = args.includes("--apply");
const files = args.filter((a) => !a.startsWith("--"));
if (files.length !== 1 || args.some((a) => a.startsWith("--") && a !== "--apply")) usage();

let list;
try {
  list = JSON.parse(readFileSync(files[0], "utf8"));
} catch {
  console.error("cannot read accounts file as JSON");
  process.exit(1);
}
if (!Array.isArray(list)) usage();

let store;
if (apply && process.env.MAILSERVER_DB) {
  const { createSqliteStore } = await import("../store/sqliteStore.mjs");
  store = createSqliteStore(process.env.MAILSERVER_DB);
} else {
  store = createMemoryStore();
  console.log(apply ? "applying to in-memory store (MAILSERVER_DB not set)" : "dry run: throwaway memory store, nothing persisted (use --apply)");
}

for (const r of provisionAccounts(store, list)) {
  console.log(`${r.email} ${r.error ? "error" : r.created ? "created" : "exists"}`);
}
