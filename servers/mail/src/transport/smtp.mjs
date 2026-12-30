// SMTP client — the outbound transport behind EmailSubmission. Two modes:
//
//   createSmtpTransport({ host, port, auth })  hand every message to one relay
//     (smarthost), with implicit TLS on 465, STARTTLS elsewhere, AUTH PLAIN/LOGIN.
//   createMxTransport({ ehloName })  deliver straight to each recipient domain's
//     MX hosts on port 25, using STARTTLS whenever the receiver offers it.
//
// Speaks RFC 5321 (EHLO, MAIL FROM, RCPT TO, DATA with dot-stuffing, QUIT),
// RFC 3207 STARTTLS and RFC 4954 AUTH. A refused reply throws an Error whose
// `smtpCode` is the server's numeric code, so the queue can tell a permanent
// (5xx) failure from a temporary one. Dependency-free (node:net, node:tls).
//
// Kept behind the transport contract `send({mailFrom, rcptTo, raw}) -> {code,text}`
// so EmailSubmission neither knows nor cares how bytes reach the wire (a capture
// transport is swapped in for tests/verification).

import { promises as dns } from "node:dns";
import net from "node:net";
import tls from "node:tls";
import { createDkimSignerFromEnv } from "../deliverability/dkim.mjs";
import { matchesAny } from "../inbound/cidr.mjs";

const CRLF = "\r\n";

// SMTP envelope addresses go straight into MAIL FROM/RCPT TO command lines that
// are terminated by CRLF. Any CR/LF/NUL/control/space char in an address would
// let a caller inject additional SMTP commands (envelope tampering, silent BCC,
// message smuggling). Reject anything outside printable ASCII — the same guard
// the inbound server applies (SMTPUTF8 is not advertised). Defense-in-depth: the
// submission path validates too, but this guarantees no address can ever reach
// the wire unchecked, regardless of caller.
function assertEnvelopeAddress(address, role) {
  if (typeof address !== "string" || address === "" || /[^\x21-\x7e]/.test(address)) {
    throw new Error(`smtp: illegal ${role} address (empty, control chars or non-ASCII not allowed)`);
  }
  return address;
}

// Dot-stuff per RFC 5321 §4.5.2 (a line starting with "." gets an extra "."),
// and guarantee the terminating <CRLF>.<CRLF>.
function dotStuff(raw) {
  if (typeof raw !== "string") throw new TypeError("dotStuff needs a string");
  // Normalize any CR/CRLF/LF to a single canonical CRLF (collapse to LF first,
  // then expand once) so existing CRLFs don't become CR CRLF.
  const body = raw.replace(/\r\n?/g, "\n").replace(/\n/g, CRLF);
  const stuffed = body.replace(/(^|\r\n)\./g, "$1..");
  return `${stuffed}${stuffed.endsWith(CRLF) ? "" : CRLF}.${CRLF}`;
}


// A hostile or broken server could stream an endless reply; stop reading past
// these bounds instead of growing memory without limit.
const MAX_REPLY_BUFFER = 64 * 1024;
const MAX_REPLY_LINES = 1000;

// Addresses an MX record must never point outbound delivery at: an attacker who
// controls a domain's DNS could otherwise make this server talk SMTP to its own
// loopback, the LAN or cloud metadata services.
const NON_PUBLIC_RANGES = [
  "0.0.0.0/8", "10.0.0.0/8", "100.64.0.0/10", "127.0.0.0/8", "169.254.0.0/16",
  "172.16.0.0/12", "192.0.0.0/24", "192.0.2.0/24", "192.168.0.0/16", "198.18.0.0/15",
  "198.51.100.0/24", "203.0.113.0/24", "224.0.0.0/4", "240.0.0.0/4",
  "::/128", "::1/128", "64:ff9b:1::/48", "2001:db8::/32", "fc00::/7", "fe80::/10", "ff00::/8",
];
// An IPv4-mapped IPv6 address (::ffff:a.b.c.d) is matched as its IPv4 address.

function isPublicAddress(address) {
  if (typeof address !== "string" || !net.isIP(address)) return false;
  return !matchesAny(address, NON_PUBLIC_RANGES);
}

const lookupAll = (host) => dns.lookup(host, { all: true, verbatim: true });

const isLoopback = (h) => h === "localhost" || h === "::1" || /^127\./.test(h);

// One SMTP conversation over one connection. `tlsMode`:
//   "implicit"      TLS from the first byte (port 465), certificate verified
//   "starttls"      STARTTLS is required and the certificate verified
//   "opportunistic" STARTTLS when offered, certificate not verified (MX delivery)
//   "none"          plain text
async function smtpSession({ host, connectTo, port, tlsMode, servername, ehloName, timeoutMs, auth, mailFrom, recipients, data, tlsOptions = {} }) {
  let socket;
  let buffer = "";
  let lines = [];
  let waiting = null;
  let failure = null;

  const onData = (chunk) => {
    if (failure) return;
    buffer += chunk.toString("utf8");
    const parts = buffer.split(CRLF);
    buffer = parts.pop() ?? "";
    if (buffer.length > MAX_REPLY_BUFFER || lines.length + parts.length > MAX_REPLY_LINES + 1) {
      onError(new Error(`smtp ${host}: reply too long`));
      socket?.destroy();
      return;
    }
    for (const line of parts) {
      lines.push(line);
      if (lines.length > MAX_REPLY_LINES) {
        onError(new Error(`smtp ${host}: reply too long`));
        socket?.destroy();
        return;
      }
      if (/^\d{3} /.test(line)) {
        const reply = { code: Number(line.slice(0, 3)), text: lines.join("\n"), lines };
        lines = [];
        const w = waiting;
        waiting = null;
        if (w) w.resolve(reply);
      }
    }
  };
  const onError = (err) => {
    failure = err instanceof Error ? err : new Error(String(err));
    const w = waiting;
    waiting = null;
    if (w) w.reject(failure);
  };
  const attach = (s) => {
    s.setTimeout(timeoutMs);
    s.on("data", onData);
    s.on("error", onError);
    s.on("timeout", () => onError(new Error("smtp timeout")));
    s.on("close", () => onError(new Error("smtp connection closed")));
  };
  const nextReply = () =>
    new Promise((resolve, reject) => {
      if (failure) return reject(failure);
      waiting = { resolve, reject };
    });
  const expect = async (okCodes, what) => {
    const r = await nextReply();
    if (!okCodes.includes(r.code)) {
      const err = new Error(`smtp ${host}: ${what} refused: ${r.code} ${r.text.trim()}`);
      err.smtpCode = r.code;
      throw err;
    }
    return r;
  };
  const write = (text) => new Promise((res, rej) => socket.write(text, (e) => (e ? rej(e) : res())));
  const cmd = (line) => write(`${line}${CRLF}`);
  const ehlo = async () => {
    await cmd(`EHLO ${ehloName}`);
    const r = await expect([250], "EHLO");
    return r.lines.map((l) => l.slice(4).trim().toUpperCase());
  };
  const secureOpts = (verify) => ({
    servername: servername ?? (net.isIP(host) ? undefined : host),
    rejectUnauthorized: verify,
    minVersion: "TLSv1.2",
    ...tlsOptions,
  });

  try {
    socket = await new Promise((resolve, reject) => {
      const s = tlsMode === "implicit"
        ? tls.connect({ host: connectTo ?? host, port, ...secureOpts(true) }, () => resolve(s))
        : net.createConnection({ host: connectTo ?? host, port }, () => resolve(s));
      s.once("error", reject);
      attach(s);
    });
    await expect([220], "greeting");
    let caps = await ehlo();

    const offersTls = caps.includes("STARTTLS");
    if (tlsMode === "starttls" || (tlsMode === "opportunistic" && offersTls)) {
      if (!offersTls) throw new Error(`smtp ${host}: STARTTLS required but not offered`);
      await cmd("STARTTLS");
      await expect([220], "STARTTLS");
      const plain = socket;
      plain.removeListener("data", onData);
      socket = await new Promise((resolve, reject) => {
        const s = tls.connect({ socket: plain, ...secureOpts(tlsMode === "starttls") }, () => resolve(s));
        s.once("error", reject);
      });
      attach(socket);
      buffer = "";
      lines = [];
      caps = await ehlo();
    }

    if (auth) {
      const secure = socket instanceof tls.TLSSocket;
      if (!secure && !isLoopback(host)) throw new Error(`smtp ${host}: refusing AUTH over an unencrypted connection`);
      const mechs = (caps.find((c) => c.startsWith("AUTH ") || c.startsWith("AUTH=")) ?? "").slice(5).split(/\s+/);
      if (mechs.includes("PLAIN")) {
        await cmd(`AUTH PLAIN ${Buffer.from(`\0${auth.user}\0${auth.pass}`).toString("base64")}`);
        await expect([235], "AUTH PLAIN");
      } else if (mechs.includes("LOGIN")) {
        await cmd("AUTH LOGIN");
        await expect([334], "AUTH LOGIN");
        await cmd(Buffer.from(auth.user).toString("base64"));
        await expect([334], "AUTH LOGIN user");
        await cmd(Buffer.from(auth.pass).toString("base64"));
        await expect([235], "AUTH LOGIN password");
      } else {
        throw new Error(`smtp ${host}: server offers no AUTH PLAIN or LOGIN`);
      }
    }

    await cmd(`MAIL FROM:<${mailFrom ?? ""}>`);
    await expect([250], "MAIL FROM");
    for (const rcpt of recipients) {
      await cmd(`RCPT TO:<${rcpt}>`);
      await expect([250, 251], `RCPT TO <${rcpt}>`);
    }
    await cmd("DATA");
    await expect([354], "DATA");
    await write(dotStuff(data));
    const done = await expect([250], "message");
    await cmd("QUIT").catch(() => {});
    socket.end();
    return { code: done.code, text: done.text.trim() };
  } finally {
    try {
      socket?.destroy();
    } catch {
      // already closed
    }
  }
}

function prepare({ mailFrom, rcptTo, raw }, dkimSigner) {
  const recipients = (Array.isArray(rcptTo) ? rcptTo : []).map((r) => (typeof r === "string" ? r : r.email));
  if (!recipients.length) throw new Error("no recipients");
  // Reject any envelope address that could inject SMTP commands before we open
  // the connection (fail-closed: nothing is sent if any address is illegal).
  if ((mailFrom ?? "") !== "") assertEnvelopeAddress(mailFrom, "MAIL FROM");
  recipients.forEach((r) => assertEnvelopeAddress(r, "RCPT TO"));
  return { recipients, data: dkimSigner ? dkimSigner.sign(raw) : raw };
}

export function createSmtpTransport(options = {}) {
  const {
    host = "127.0.0.1",
    port = 25,
    ehloName = "localhost",
    timeoutMs = 30000,
    auth = null,
    tls: tlsSetting = null,
    servername,
    tlsOptions,
    dkimSigner: configuredSigner,
    env = process.env,
    logger = console,
  } = options;
  const dkimSigner = configuredSigner === undefined
    ? createDkimSignerFromEnv({ env, logger })
    : configuredSigner;
  const tlsMode = tlsSetting ?? (port === 465 ? "implicit" : auth ? "starttls" : isLoopback(host) ? "none" : "opportunistic");

  return {
    kind: "smtp",
    async send({ mailFrom, rcptTo, raw }) {
      const { recipients, data } = prepare({ mailFrom, rcptTo, raw }, dkimSigner);
      return smtpSession({ host, port, tlsMode, servername, ehloName, timeoutMs, auth, mailFrom, recipients, data, tlsOptions });
    },
  };
}

// Direct delivery: look up each recipient domain's MX hosts (RFC 5321 §5.1, with
// the implicit-MX fallback to the domain itself) and try them in preference order.
// All recipients of one call must share a domain; the queue splits by domain.
export function createMxTransport(options = {}) {
  const {
    ehloName,
    port = 25,
    timeoutMs = 60000,
    resolveMx = (d) => dns.resolveMx(d),
    dkimSigner: configuredSigner,
    env = process.env,
    logger = console,
    tlsOptions,
    resolveAddresses = lookupAll,
    allowPrivateTargets = false,
  } = options;
  if (!ehloName) throw new Error("createMxTransport: ehloName (this server's public host name) is required");
  const dkimSigner = configuredSigner === undefined
    ? createDkimSignerFromEnv({ env, logger })
    : configuredSigner;

  return {
    kind: "mx",
    async send({ mailFrom, rcptTo, raw }) {
      const { recipients, data } = prepare({ mailFrom, rcptTo, raw }, dkimSigner);
      const domains = new Set(recipients.map((r) => r.slice(r.lastIndexOf("@") + 1).toLowerCase()));
      if (domains.size !== 1) throw new Error("createMxTransport: recipients must share one domain");
      const [domain] = domains;
      let hosts;
      try {
        const mx = await resolveMx(domain);
        hosts = mx.sort((a, b) => a.priority - b.priority).map((m) => m.exchange);
      } catch (err) {
        if (err?.code === "ENODATA" || err?.code === "ENOTFOUND") hosts = err.code === "ENODATA" ? [domain] : [];
        else throw err;
      }
      // RFC 7505 null MX: the domain accepts no mail.
      if (!hosts.length || (hosts.length === 1 && (hosts[0] === "" || hosts[0] === "."))) {
        const err = new Error(`smtp: ${domain} accepts no mail (no MX or null MX)`);
        err.smtpCode = 550;
        throw err;
      }
      let last;
      for (const host of hosts) {
        try {
          let connectTo = host;
          if (!allowPrivateTargets) {
            const found = net.isIP(host) ? [{ address: host }] : await resolveAddresses(host);
            const addresses = (found ?? []).map((a) => (typeof a === "string" ? a : a?.address));
            if (!addresses.length) throw new Error(`smtp: MX ${host} has no address`);
            const refused = addresses.find((a) => !isPublicAddress(a));
            if (refused) throw new Error(`smtp: MX ${host} resolves to non-public address ${refused}; refusing to connect`);
            connectTo = addresses[0];
          }
          return await smtpSession({
            host, connectTo, port, tlsMode: "opportunistic", ehloName, timeoutMs, auth: null, mailFrom, recipients, data, tlsOptions,
          });
        } catch (err) {
          last = err;
          // A 5xx from a reachable MX is the domain's answer; do not try the backups.
          if (err.smtpCode >= 500) throw err;
        }
      }
      throw last;
    },
  };
}

function isEnvelopeAddress(address) {
  if (typeof address !== "string") return false;
  if (address.length < 3 || address.length > 254) return false;
  if (/[^\x21-\x7e]/.test(address)) return false;
  const at = address.indexOf("@");
  return at > 0 && at < address.length - 1 && at === address.lastIndexOf("@");
}

export { dotStuff, assertEnvelopeAddress, isEnvelopeAddress, isPublicAddress, MAX_REPLY_BUFFER, MAX_REPLY_LINES };
