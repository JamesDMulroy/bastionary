import { afterAll, beforeAll, describe, expect, it } from "vitest";
// The real ManageSieve server from servers/mail, so the client is checked
// against the protocol the mail server actually speaks.
import { createManageSieveServer } from "../../../../../servers/mail/src/rules/manageSieveServer.mjs";
import { evaluateSieve } from "../../../../../servers/mail/src/rules/sieve.mjs";
import {
  type ManageSieveConfig,
  ManageSieveError,
  buildRulesScript,
  loadRules,
  manageSieveConfigFromEnv,
  parseRulesScript,
  saveRules,
} from "../src/lib/mail/managesieve";
import type { Rule } from "../src/lib/mail/rules";

const TOKEN = "token-for-alice";
const USER = "alice@example.com";

function makeStore() {
  const scripts = new Map<string, Map<string, string>>();
  const active = new Map<string, string | null>();
  return {
    scripts,
    active,
    putSieveScript(account: string, name: string, content: string) {
      if (!scripts.has(account)) scripts.set(account, new Map());
      scripts.get(account)?.set(name, content);
    },
    setActiveSieveScript(account: string, name: string | null) {
      if (name !== null && !scripts.get(account)?.has(name)) return false;
      active.set(account, name);
      return true;
    },
    listSieveScripts(account: string) {
      return [...(scripts.get(account)?.keys() ?? [])].map((name) => ({
        name,
        active: active.get(account) === name,
      }));
    },
    getSieveScript(account: string, name: string) {
      return scripts.get(account)?.get(name) ?? null;
    },
  };
}

function rule(over: Partial<Rule> = {}): Rule {
  return {
    id: "r1",
    name: 'Receipts "from" shops',
    enabled: true,
    priority: 10,
    condition: { field: "subject", op: "contains", value: 'receipt "#1"' },
    actions: [{ kind: "addLabel", label: "receipts" }, { kind: "markRead" }],
    createdAt: "2026-12-30T00:00:00.000Z",
    updatedAt: "2026-12-30T00:00:00.000Z",
    ...over,
  } as Rule;
}

const store = makeStore();
let server: { listen(port: number): Promise<{ port: number }>; close(): Promise<void> };
let config: ManageSieveConfig;

beforeAll(async () => {
  server = createManageSieveServer({
    store,
    authenticate: async (user: string, password: string) =>
      user === USER && password === TOKEN ? "acct-alice" : null,
  });
  const { port } = await server.listen(0);
  config = { host: "127.0.0.1", port, tls: "none" };
});

afterAll(async () => {
  await server.close();
});

describe("ManageSieve rules store", () => {
  it("returns no rules before any are saved", async () => {
    expect(await loadRules(config, { user: USER, token: TOKEN })).toEqual([]);
  });

  it("installs the rules as the active script the mail server accepts, and reads them back", async () => {
    const rules = [rule(), rule({ id: "r2", name: "Off", enabled: false, priority: 1 })];
    await saveRules(config, { user: USER, token: TOKEN }, rules);
    expect(store.active.get("acct-alice")).toBe("bastionary");
    const script = store.getSieveScript("acct-alice", "bastionary") ?? "";
    expect(script).toContain('header :contains "Subject" "receipt \\"#1\\""');
    expect(script).toContain('addflag "$receipts";');
    expect(script).not.toContain("Off (priority");
    expect(await loadRules(config, { user: USER, token: TOKEN })).toEqual(rules);
  });

  it("saves several rules as one script with one require, which the server runs", async () => {
    const rules = [
      rule({ id: "a", name: "Shop", priority: 1, condition: { field: "from", op: "endsWith", value: "@shop.test" }, actions: [{ kind: "addLabel", label: "shop" }] }),
      rule({ id: "b", name: "Big", priority: 2, condition: { field: "size", op: "gte", value: 1000 }, actions: [{ kind: "star" }] }),
      rule({ id: "c", name: "Body", priority: 3, condition: { field: "body", op: "contains", value: "x" }, actions: [{ kind: "delete" }] }),
    ];
    await saveRules(config, { user: USER, token: TOKEN }, rules);
    const script = store.getSieveScript("acct-alice", "bastionary") ?? "";
    expect(script.match(/^require /gm)).toHaveLength(1);
    expect(script).toContain('address :all :matches "From" "*@shop.test"');
    expect(script).toContain("size :over 999");
    expect(script).not.toContain("discard;");
    const hit = evaluateSieve(script, { from: [{ email: "a@shop.test" }], size: 1000, subject: "hi" });
    expect(hit.addKeywords).toEqual(expect.arrayContaining(["$shop", "$flagged"]));
    expect(hit.discard).toBe(false);
    const miss = evaluateSieve(script, { from: [{ email: "a@other.test" }], size: 999, subject: "hi" });
    expect(miss.matched).toBe(false);
  });

  it("refuses a wrong token", async () => {
    await expect(loadRules(config, { user: USER, token: "wrong" })).rejects.toBeInstanceOf(
      ManageSieveError,
    );
  });

  it("passes on the mail server's refusal of a forward", async () => {
    const forward = rule({ id: "r3", actions: [{ kind: "forward", to: "x@example.net" }] });
    await expect(saveRules(config, { user: USER, token: TOKEN }, [forward])).rejects.toThrow(
      /verified destination/,
    );
  });

  it("keeps a rule name on its comment line", () => {
    const script = buildRulesScript([rule({ name: "evil\nredirect \"x@y\";" })]);
    expect(script).not.toMatch(/^redirect/m);
    expect(parseRulesScript(script)[0]?.name).toBe("evil\nredirect \"x@y\";");
    expect(parseRulesScript('require ["fileinto"];')).toEqual([]);
  });

  it("reads its settings from the environment", () => {
    expect(manageSieveConfigFromEnv({ MANAGESIEVE_DISABLED: "1" })).toBeNull();
    expect(
      manageSieveConfigFromEnv({ MANAGESIEVE_HOST: "mail.example.com", MANAGESIEVE_TLS: "none" }),
    ).toEqual({ host: "mail.example.com", port: 4190, tls: "none", servername: undefined });
    const prod = { NODE_ENV: "production", MANAGESIEVE_TLS: "none" };
    expect(manageSieveConfigFromEnv({ ...prod, MANAGESIEVE_HOST: "mail.example.com" })?.tls).toBe("implicit");
    expect(manageSieveConfigFromEnv({ ...prod, MANAGESIEVE_HOST: "127.0.0.1" })?.tls).toBe("none");
  });
});
