// ManageSieve (RFC 5804 subset) SERVER — the missing half of delivery-time rules.
//
// The web client already authors rules, compiles them to Sieve, and pushes the
// script over ManageSieve (apps/web/src/lib/mail/managesieve.ts) whenever
// MANAGESIEVE_* env is configured. This server accepts that push: it stores
// scripts per authenticated account and marks one active; the inbound delivery
// path (inbound/deliver.mjs) then applies the active script to each arriving
// message. Coverage is exactly the subset the client speaks: capability
// greeting, AUTHENTICATE PLAIN, PUTSCRIPT (non-synchronizing literal),
// SETACTIVE, LISTSCRIPTS, GETSCRIPT, CAPABILITY, LOGOUT.
//
// TLS: pass tlsOptions ({key, cert}) for IMPLICIT TLS from the first byte
// (client mode MANAGESIEVE_TLS=implicit). Without tlsOptions the server is
// plaintext — dev/test only; the client always validates certificates and
// never connects insecurely, so production deployments must provide a cert.

import net from "node:net";
import tls from "node:tls";
import { validateInstallableSieve } from "./sieve.mjs";

const CRLF = "\r\n";

/** Quote + escape for an emitted ManageSieve quoted-string. */
function quote(s) {
  return `"${String(s).replace(/\\/g, "\\\\").replace(/"/g, '\\"')}"`;
}

/**
 * Parse one command line: verb, quoted-string args, optional trailing
 * `{N+}` / `{N}` literal announcement. Exported for unit tests.
 */
export function parseCommandLine(line) {
  let rest = String(line ?? "");
  let literalLength = null;
  const lit = rest.match(/\{(\d+)\+?\}\s*$/);
  if (lit) {
    literalLength = Number.parseInt(lit[1], 10);
    rest = rest.slice(0, lit.index);
  }
  const verbMatch = rest.match(/^\s*(\S+)\s*/);
  const verb = (verbMatch?.[1] ?? "").toUpperCase();
  rest = rest.slice(verbMatch?.[0].length ?? 0);

  const args = [];
  let i = 0;
  while (i < rest.length) {
    const ch = rest[i];
    if (/\s/.test(ch)) {
      i++;
      continue;
    }
    if (ch === '"') {
      let out = "";
      i++;
      while (i < rest.length && rest[i] !== '"') {
        if (rest[i] === "\\" && i + 1 < rest.length) {
          out += rest[i + 1];
          i += 2;
        } else {
          out += rest[i];
          i++;
        }
      }
      i++; // closing quote (or end)
      args.push(out);
    } else {
      let j = i;
      while (j < rest.length && !/\s/.test(rest[j])) j++;
      args.push(rest.slice(i, j));
      i = j;
    }
  }
  return { verb, args, literalLength };
}

const IDLE_TIMEOUT_MS = 60_000;

export function createManageSieveServer({ store, authenticate, tlsOptions = null, compile = null }) {
  const compileFn =
    compile ??
    ((script) => {
      validateInstallableSieve(script); // syntax + exfiltration policy
    });

  function greeting(socket) {
    socket.write(`${quote("IMPLEMENTATION")} ${quote("Bastionary Mail")}${CRLF}`);
    socket.write(`${quote("SIEVE")} ${quote("fileinto imap4flags")}${CRLF}`);
    socket.write(`${quote("SASL")} ${quote("PLAIN")}${CRLF}`);
    socket.write(`${quote("VERSION")} ${quote("1.0")}${CRLF}`);
    socket.write(`OK ${quote("Bastionary Mail ManageSieve ready")}${CRLF}`);
  }

  function handleConnection(socket) {
    socket.setTimeout(IDLE_TIMEOUT_MS, () => socket.destroy());
    socket.on("error", () => socket.destroy());

    let buffer = Buffer.alloc(0);
    let accountId = null;
    // When a command announced a literal we collect exactly that many bytes
    // (plus the trailing CRLF) before dispatching the pending command.
    let pending = null; // { cmd, remaining }
    let literalChunks = [];
    // True while an async authenticate() is pending: input waits in the buffer.
    let busy = false;

    const reply = (line) => {
      if (!socket.destroyed) socket.write(`${line}${CRLF}`);
    };

    function dispatch(cmd, literal) {
      const { verb, args } = cmd;
      try {
        if (verb === "CAPABILITY") return greeting(socket);
        if (verb === "LOGOUT") {
          reply(`OK ${quote("bye")}`);
          socket.end();
          return;
        }
        if (verb === "AUTHENTICATE") {
          // AUTHENTICATE "PLAIN" "<base64>" — base64 may also arrive as a literal.
          const mech = (args[0] ?? "").toUpperCase();
          const b64 = literal != null ? literal.toString("utf8").trim() : (args[1] ?? "");
          if (mech !== "PLAIN" || !b64) return reply(`NO ${quote("authentication failed")}`);
          let user = "";
          let password = "";
          try {
            const parts = Buffer.from(b64, "base64").toString("utf8").split("\0");
            user = parts[1] ?? "";
            password = parts[2] ?? "";
          } catch {
            return reply(`NO ${quote("authentication failed")}`);
          }
          const resolved = authenticate(user, password);
          if (resolved && typeof resolved.then === "function") {
            busy = true;
            resolved
              .then((id) => {
                if (!id) return reply(`NO ${quote("authentication failed")}`);
                accountId = id;
                return reply(`OK ${quote("authenticated")}`);
              }, () => reply(`NO ${quote("authentication failed")}`))
              .finally(() => {
                busy = false;
                try {
                  drain();
                } catch {
                  socket.destroy();
                }
              });
            return;
          }
          if (!resolved) return reply(`NO ${quote("authentication failed")}`);
          accountId = resolved;
          return reply(`OK ${quote("authenticated")}`);
        }
        if (!accountId) return reply(`NO ${quote("authenticate first")}`);

        if (verb === "PUTSCRIPT") {
          const name = args[0];
          const content = literal != null ? literal.toString("utf8") : (args[1] ?? "");
          if (!name) return reply(`NO ${quote("script name required")}`);
          try {
            compileFn(content);
          } catch (err) {
            return reply(`NO ${quote(err?.message ?? "script rejected")}`);
          }
          store.putSieveScript(accountId, name, content);
          return reply(`OK ${quote("script stored")}`);
        }
        if (verb === "SETACTIVE") {
          const name = args[0] ?? "";
          const ok = store.setActiveSieveScript(accountId, name === "" ? null : name);
          if (!ok) return reply(`NO (NONEXISTENT) ${quote("no such script")}`);
          return reply(`OK ${quote("setactive completed")}`);
        }
        if (verb === "LISTSCRIPTS") {
          for (const s of store.listSieveScripts(accountId)) {
            reply(`${quote(s.name)}${s.active ? " ACTIVE" : ""}`);
          }
          return reply(`OK ${quote("listscripts completed")}`);
        }
        if (verb === "GETSCRIPT") {
          const content = store.getSieveScript(accountId, args[0] ?? "");
          if (content == null) return reply(`NO (NONEXISTENT) ${quote("no such script")}`);
          const bytes = Buffer.byteLength(content, "utf8");
          socket.write(`{${bytes}}${CRLF}${content}${CRLF}`);
          return reply(`OK ${quote("getscript completed")}`);
        }
        return reply(`NO ${quote("unknown command")}`);
      } catch {
        return reply(`NO ${quote("internal error")}`);
      }
    }

    function drain() {
      for (;;) {
        if (busy) return;
        if (pending) {
          if (buffer.length < pending.remaining) return; // wait for the full literal
          literalChunks.push(buffer.subarray(0, pending.remaining));
          buffer = buffer.subarray(pending.remaining);
          const cmd = pending.cmd;
          pending = null;
          const literal = Buffer.concat(literalChunks);
          literalChunks = [];
          // Swallow the CRLF that follows a literal payload (client sends one).
          if (buffer.length >= 2 && buffer[0] === 0x0d && buffer[1] === 0x0a) {
            buffer = buffer.subarray(2);
          }
          dispatch(cmd, literal);
          continue;
        }
        const idx = buffer.indexOf(CRLF);
        if (idx === -1) {
          // Guard runaway lines (no CRLF): 64 KiB cap.
          if (buffer.length > 64 * 1024) socket.destroy();
          return;
        }
        const line = buffer.subarray(0, idx).toString("utf8");
        buffer = buffer.subarray(idx + 2);
        if (!line.trim()) continue;
        const cmd = parseCommandLine(line);
        if (cmd.literalLength != null && cmd.literalLength >= 0) {
          if (cmd.literalLength > 1024 * 1024) {
            reply(`NO ${quote("literal too large")}`);
            socket.destroy();
            return;
          }
          pending = { cmd, remaining: cmd.literalLength };
          continue;
        }
        dispatch(cmd, null);
      }
    }

    socket.on("data", (chunk) => {
      buffer = Buffer.concat([buffer, chunk]);
      try {
        drain();
      } catch {
        socket.destroy();
      }
    });

    greeting(socket);
  }

  const server = tlsOptions ? tls.createServer(tlsOptions, handleConnection) : net.createServer(handleConnection);
  server.on("error", () => {});

  return {
    server,
    listen(port, host = "127.0.0.1") {
      return new Promise((resolve, reject) => {
        server.once("error", reject);
        server.listen(port, host, () => {
          server.removeListener("error", reject);
          resolve({ port: server.address().port });
        });
      });
    },
    close() {
      return new Promise((resolve) => server.close(() => resolve()));
    },
  };
}
