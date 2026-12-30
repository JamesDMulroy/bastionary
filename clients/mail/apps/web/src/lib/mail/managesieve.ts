// apps/web/src/lib/mail/managesieve.ts
//
// Server-side ManageSieve (RFC 5804) client. The web client keeps a
// person's rules on their own mail server: it compiles them to one Sieve
// script, stores it with PUTSCRIPT and makes it active with SETACTIVE.
// The rule JSON travels inside the script as a comment, so the mail server
// is the only store and GETSCRIPT gives the rules back.
//
// Login is AUTHENTICATE "PLAIN" with the person's address and their OIDC
// access token, the same token the web client already sends to JMAP.

import net from "node:net";
import tls from "node:tls";
import { MAIL_SERVER_HOST } from "@/lib/config/site";
import { type Rule, SIEVE_REQUIRE, ruleToSieve } from "@/lib/mail/rules";

export const RULES_SCRIPT_NAME = "bastionary";
const RULES_MARKER = "# bastionary-rules v1 ";
const TIMEOUT_MS = 10_000;

export interface ManageSieveConfig {
  host: string;
  port: number;
  /** "implicit" = TLS from the first byte (the mail server's default with a cert). */
  tls: "implicit" | "none";
  servername?: string;
}

export interface ManageSieveCredentials {
  user: string;
  token: string;
}

export class ManageSieveError extends Error {
  constructor(message: string) {
    super(message);
    this.name = "ManageSieveError";
  }
}

/** Reads MANAGESIEVE_* settings; null when rules have no mail server to go to. */
export function manageSieveConfigFromEnv(
  env: Record<string, string | undefined> = process.env,
): ManageSieveConfig | null {
  if (env.MANAGESIEVE_DISABLED === "1") return null;
  const host = env.MANAGESIEVE_HOST?.trim() || MAIL_SERVER_HOST;
  if (!host) return null;
  const port = Number.parseInt(env.MANAGESIEVE_PORT ?? "4190", 10);
  return {
    host,
    port: Number.isFinite(port) && port > 0 ? port : 4190,
    // Plain text carries the person's token, so production allows it only to this machine.
    tls:
      env.MANAGESIEVE_TLS === "none" &&
      (env.NODE_ENV !== "production" || /^(localhost|127\.\d+\.\d+\.\d+|::1)$/.test(host))
        ? "none"
        : "implicit",
    servername: env.MANAGESIEVE_SERVERNAME?.trim() || undefined,
  };
}

// ── Script format ─────────────────────────────────────────────────────────────

/** One script: a marker line with the rule JSON, then the enabled rules by priority. */
export function buildRulesScript(rules: Rule[]): string {
  const json = Buffer.from(JSON.stringify(rules), "utf8").toString("base64");
  const active = rules
    .filter((r) => r.enabled)
    .sort((a, b) => a.priority - b.priority)
    .map(ruleToSieve);
  return `${RULES_MARKER}${json}\r\n${SIEVE_REQUIRE}\r\n${active.join("\n").replace(/\r?\n/g, "\r\n")}`;
}

/** Rules stored in a script made by buildRulesScript; [] for any other script. */
export function parseRulesScript(script: string | null): Rule[] {
  if (!script) return [];
  const line = script.split(/\r?\n/, 1)[0] ?? "";
  if (!line.startsWith(RULES_MARKER)) return [];
  try {
    const parsed = JSON.parse(Buffer.from(line.slice(RULES_MARKER.length), "base64").toString("utf8"));
    return Array.isArray(parsed) ? (parsed as Rule[]) : [];
  } catch {
    return [];
  }
}

// ── Protocol ──────────────────────────────────────────────────────────────────

function quote(s: string): string {
  return `"${s.replace(/\\/g, "\\\\").replace(/"/g, '\\"')}"`;
}

interface Response {
  status: "OK" | "NO" | "BYE";
  text: string;
  /** Literal payloads ({N}) that came before the status line. */
  literals: string[];
}

/** A small reader: collects bytes and hands back one complete response at a time. */
class Session {
  private buffer = Buffer.alloc(0);
  private waiter: (() => void) | null = null;
  private failure: Error | null = null;

  constructor(private readonly socket: net.Socket) {
    socket.on("data", (chunk: Buffer) => {
      this.buffer = Buffer.concat([this.buffer, chunk]);
      this.waiter?.();
    });
    const fail = (err: Error) => {
      this.failure ??= err;
      this.waiter?.();
    };
    socket.on("error", fail);
    socket.on("close", () => fail(new ManageSieveError("connection closed")));
  }

  /** Parses one response from the buffer, or null if it is not complete yet. */
  private take(): Response | null {
    const literals: string[] = [];
    let pos = 0;
    for (;;) {
      const end = this.buffer.indexOf("\r\n", pos);
      if (end === -1) return null;
      const line = this.buffer.subarray(pos, end).toString("utf8");
      const lit = line.match(/^\{(\d+)\+?\}$/);
      if (lit) {
        const n = Number.parseInt(lit[1] ?? "0", 10);
        const start = end + 2;
        if (this.buffer.length < start + n) return null;
        literals.push(this.buffer.subarray(start, start + n).toString("utf8"));
        pos = start + n;
        if (this.buffer.subarray(pos, pos + 2).toString() === "\r\n") pos += 2;
        continue;
      }
      pos = end + 2;
      const status = line.match(/^(OK|NO|BYE)\b\s*(.*)$/i);
      if (status) {
        this.buffer = this.buffer.subarray(pos);
        return {
          status: (status[1] ?? "NO").toUpperCase() as Response["status"],
          text: (status[2] ?? "").replace(/^\([^)]*\)\s*/, "").replace(/^"|"$/g, ""),
          literals,
        };
      }
    }
  }

  async read(): Promise<Response> {
    for (;;) {
      const r = this.take();
      if (r) return r;
      if (this.failure) throw this.failure;
      await new Promise<void>((resolve) => {
        this.waiter = resolve;
      });
      this.waiter = null;
    }
  }

  async command(line: string, literal?: string): Promise<Response> {
    if (literal === undefined) {
      this.socket.write(`${line}\r\n`);
    } else {
      this.socket.write(`${line} {${Buffer.byteLength(literal, "utf8")}+}\r\n${literal}\r\n`);
    }
    return this.read();
  }

  async ok(line: string, literal?: string): Promise<Response> {
    const r = await this.command(line, literal);
    if (r.status !== "OK") throw new ManageSieveError(r.text || `${line.split(" ")[0]} failed`);
    return r;
  }

  close(): void {
    try {
      this.socket.write("LOGOUT\r\n");
    } catch {
      /* already gone */
    }
    this.socket.destroy();
  }
}

export type Connect = (config: ManageSieveConfig) => net.Socket;

const defaultConnect: Connect = (config) =>
  config.tls === "implicit"
    ? tls.connect({ host: config.host, port: config.port, servername: config.servername ?? config.host })
    : net.connect({ host: config.host, port: config.port });

async function withSession<T>(
  config: ManageSieveConfig,
  creds: ManageSieveCredentials,
  fn: (s: Session) => Promise<T>,
  connect: Connect = defaultConnect,
): Promise<T> {
  const socket = connect(config);
  socket.setTimeout(TIMEOUT_MS, () => socket.destroy(new ManageSieveError("timed out")));
  const s = new Session(socket);
  try {
    const greeting = await s.read();
    if (greeting.status !== "OK") throw new ManageSieveError("mail server refused the connection");
    const plain = Buffer.from(`\0${creds.user}\0${creds.token}`, "utf8").toString("base64");
    const auth = await s.command(`AUTHENTICATE "PLAIN" ${quote(plain)}`);
    if (auth.status !== "OK") throw new ManageSieveError("mail server refused the sign-in");
    return await fn(s);
  } finally {
    s.close();
  }
}

/** Rules kept on the mail server for this person ([] when they have none yet). */
export async function loadRules(
  config: ManageSieveConfig,
  creds: ManageSieveCredentials,
  connect?: Connect,
): Promise<Rule[]> {
  return withSession(
    config,
    creds,
    async (s) => {
      const r = await s.command(`GETSCRIPT ${quote(RULES_SCRIPT_NAME)}`);
      if (r.status !== "OK") return [];
      return parseRulesScript(r.literals[0] ?? null);
    },
    connect,
  );
}

/** Stores the rules as the person's active script. Throws ManageSieveError if refused. */
export async function saveRules(
  config: ManageSieveConfig,
  creds: ManageSieveCredentials,
  rules: Rule[],
  connect?: Connect,
): Promise<void> {
  await withSession(
    config,
    creds,
    async (s) => {
      await s.ok(`PUTSCRIPT ${quote(RULES_SCRIPT_NAME)}`, buildRulesScript(rules));
      await s.ok(`SETACTIVE ${quote(RULES_SCRIPT_NAME)}`);
    },
    connect,
  );
}
