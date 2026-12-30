// Inbound SMTP receiver (node:net) — the MX listener that accepts mail from
// other servers and hands complete messages to the injected delivery function.
// Parsing is deliberately byte-oriented and CRLF-strict: accepting bare LF is a
// cross-server interpretation hazard (SMTP smuggling), while decoding before
// finding record boundaries can make byte limits ineffective.

import net from "node:net";
import tls from "node:tls";

const CRLF = "\r\n";
const CRLF_BYTES = Buffer.from(CRLF, "ascii");
const EMPTY = Buffer.alloc(0);

const DEFAULT_MAX_COMMAND_LINE_BYTES = 512; // RFC 5321 §4.5.3.1.4, including CRLF
const DEFAULT_MAX_DATA_LINE_BYTES = 1000; // RFC 5321 §4.5.3.1.6, after unstuffing
const DEFAULT_MAX_MESSAGE_BYTES = 50 * 1024 * 1024;
const DEFAULT_MAX_RECIPIENTS = 100;
const DEFAULT_MAX_DATA_LINES = 1_000_000;
const DEFAULT_IDLE_TIMEOUT_MS = 5 * 60 * 1000;
const DATA_BLOCK_BYTES = 64 * 1024;
const DEFAULT_MAX_CONNECTIONS = 200;
const DEFAULT_MAX_CONNECTIONS_PER_IP = 10;
// All connections together may hold at most this much message data in memory.
const DEFAULT_MAX_BUFFERED_BYTES = 256 * 1024 * 1024;

// Connections from one IPv6 /64 count as one client; IPv4 counts per address.
function clientKey(address) {
  const ip = String(address ?? "").replace(/^::ffff:/i, "");
  if (!ip.includes(":")) return ip || "unknown";
  return ip.split(":").slice(0, 4).join(":");
}

function lineStatus(buffer) {
  const crlf = buffer.indexOf(CRLF_BYTES);
  const lf = buffer.indexOf(0x0a);
  if (lf !== -1 && (lf === 0 || buffer[lf - 1] !== 0x0d)) return { malformed: true };
  const cr = buffer.indexOf(0x0d);
  if (cr !== -1 && cr + 1 < buffer.length && buffer[cr + 1] !== 0x0a) return { malformed: true };
  return crlf === -1 ? null : { end: crlf };
}

function parsePath(line, command) {
  const match = line.match(new RegExp(`^${command}\\s*:\\s*<([^>]*)>(?:[ \\t]+.*)?$`, "i"));
  if (!match) return null;
  const address = match[1];
  if (/[^\x21-\x7e]/.test(address)) return null; // SMTPUTF8 is not advertised.
  return address;
}

export function createInboundSmtpServer({
  canAccept,
  deliver,
  hostname = "bastionary.local",
  maxCommandLineBytes = DEFAULT_MAX_COMMAND_LINE_BYTES,
  maxDataLineBytes = DEFAULT_MAX_DATA_LINE_BYTES,
  maxMessageBytes = DEFAULT_MAX_MESSAGE_BYTES,
  maxRecipients = DEFAULT_MAX_RECIPIENTS,
  maxDataLines = DEFAULT_MAX_DATA_LINES,
  idleTimeoutMs = DEFAULT_IDLE_TIMEOUT_MS,
  // { key, cert } (PEM) or a tls.SecureContext. When set, STARTTLS is offered.
  tlsOptions = null,
  maxConnections = DEFAULT_MAX_CONNECTIONS,
  maxConnectionsPerIp = DEFAULT_MAX_CONNECTIONS_PER_IP,
  maxBufferedBytes = DEFAULT_MAX_BUFFERED_BYTES,
  // Optional: a rate limiter ({ take(key) -> { ok } }, see rateLimit.mjs), keyed
  // by client, that caps how often one client may connect.
  connectionLimiter = null,
  // Optional: a greylist ({ check(ip, from, to) -> { action } }, see greylist.mjs).
  greylist = null,
}) {
  let secureContext = null;
  if (tlsOptions) secureContext = tlsOptions.context ?? tls.createSecureContext({ minVersion: "TLSv1.2", ...tlsOptions });
  let activeConnections = 0;
  const perClient = new Map(); // clientKey -> open connections
  let bufferedBytes = 0; // message data held by every connection together

  const server = net.createServer((socket) => {
    const client = clientKey(socket.remoteAddress);
    const open = perClient.get(client) ?? 0;
    let refused = null;
    if ((maxConnections > 0 && activeConnections >= maxConnections) || (maxConnectionsPerIp > 0 && open >= maxConnectionsPerIp)) refused = "421 4.7.0 Too many connections, try again later";
    else if (connectionLimiter && !connectionLimiter.take(client).ok) refused = "421 4.7.0 Connection rate exceeded, try again later";
    if (refused) {
      socket.on("error", () => {});
      socket.resume(); // drain anything the client sends so its FIN is seen
      socket.end(`${refused}${CRLF}`, () => socket.destroy());
      socket.setTimeout(10_000, () => socket.destroy());
      return;
    }
    activeConnections++;
    perClient.set(client, open + 1);
    let held = 0; // this connection's share of bufferedBytes
    const reserve = (bytes) => {
      if (bufferedBytes + bytes > maxBufferedBytes) return false;
      bufferedBytes += bytes;
      held += bytes;
      return true;
    };
    const releaseHeld = () => {
      bufferedBytes -= held;
      held = 0;
    };
    socket.on("close", () => {
      releaseHeld();
      activeConnections--;
      const left = (perClient.get(client) ?? 1) - 1;
      if (left > 0) perClient.set(client, left);
      else perClient.delete(client);
    });

    let conn = socket; // becomes the TLSSocket after STARTTLS
    let secure = false;
    let mailFrom = null;
    let hasMailFrom = false;
    let rcptTo = [];
    let greeted = false;
    let helo = null;
    let inData = false;
    let delivering = false;
    let dataChunks = [];
    let dataBytes = 0;
    let dataLines = 0;
    let dataBlock = null;
    let dataBlockBytes = 0;
    let buffer = EMPTY;
    let closed = false;

    const write = (line) => conn.write(`${line}${CRLF}`);
    const closeWith = (line) => {
      if (closed) return;
      closed = true;
      conn.end(`${line}${CRLF}`);
    };
    const resetTransaction = () => {
      mailFrom = null;
      hasMailFrom = false;
      rcptTo = [];
    };
    const resetData = () => {
      inData = false;
      dataChunks = [];
      dataBytes = 0;
      dataLines = 0;
      dataBlock = null;
      dataBlockBytes = 0;
      releaseHeld();
    };
    // A new data block, counted against the shared budget; null when it is spent.
    const newDataBlock = (size) => (reserve(size) ? Buffer.allocUnsafe(size) : null);

    socket.setTimeout(idleTimeoutMs);
    write(`220 ${hostname} ESMTP Bastionary Mail`);

    const finishData = () => {
      // The CRLF immediately preceding the terminator belongs to the SMTP
      // terminator, not the RFC 5322 message.
      const chunks = dataBlockBytes ? [...dataChunks, dataBlock.subarray(0, dataBlockBytes)] : dataChunks;
      const combined = Buffer.concat(chunks, dataBytes);
      const rawBytes = combined.length >= 2 ? combined.subarray(0, combined.length - 2) : combined;
      // The message stays in memory until delivery ends, so its share of the
      // budget is released then, not here.
      const deliveringHeld = held;
      held = 0;
      resetData();
      delivering = true;
      conn.pause();
      const transaction = {
        mailFrom,
        rcptTo: [...rcptTo],
        raw: rawBytes.toString("utf8"),
        remoteAddress: socket.remoteAddress ?? null,
        helo,
        tls: secure,
      };
      Promise.resolve()
        .then(() => deliver(transaction))
        .then((results) => {
          if (!Array.isArray(results)) throw new Error("delivery returned no result list");
          const stored = results.filter((result) => result?.stored).length;
          write(`250 2.0.0 Ok: queued ${stored}/${transaction.rcptTo.length} delivered`);
        })
        .catch((error) => {
          const code = Number(error?.smtpCode);
          if (code >= 500 && code <= 599) write(`${code} ${error.smtpMessage ?? "5.6.0 Message content rejected"}`);
          else if (code >= 400 && code <= 499 && error.smtpMessage) write(`${code} ${error.smtpMessage}`);
          else write("451 4.3.0 Temporary failure storing message");
        })
        .finally(() => {
          bufferedBytes -= deliveringHeld;
          resetTransaction();
          delivering = false;
          if (!closed) {
            conn.resume();
            processBuffer();
          }
        });
    };

    const handleCommand = (lineBytes) => {
      if (lineBytes.length + 2 > maxCommandLineBytes) return closeWith("500 5.5.2 Command line too long");
      const line = lineBytes.toString("ascii");
      if (/[^\x20-\x7e]/.test(line)) return closeWith("500 5.5.2 Invalid command octet");

      const [verb = ""] = line.split(/[ \t]/, 1);
      const upperVerb = verb.toUpperCase();
      if (upperVerb === "EHLO" || upperVerb === "HELO") {
        if (!/^(?:EHLO|HELO)[ \t]+[^ \t]+$/i.test(line)) return write("501 5.5.4 Invalid HELO argument");
        greeted = true;
        helo = line.replace(/^(?:EHLO|HELO)[ \t]+/i, "");
        resetTransaction();
        write(`250-${hostname}`);
        write(`250-SIZE ${maxMessageBytes}`);
        if (secureContext && !secure) write("250-STARTTLS");
        write("250 8BITMIME");
        return;
      }
      if (upperVerb === "MAIL") {
        if (!greeted) return write("503 5.5.1 Send HELO/EHLO first");
        const address = parsePath(line, "MAIL FROM");
        if (address === null) return write("501 5.5.4 Invalid reverse-path");
        mailFrom = address || null; // <> is the valid null reverse-path.
        hasMailFrom = true;
        rcptTo = [];
        return write("250 2.1.0 Ok");
      }
      if (upperVerb === "RCPT") {
        if (!hasMailFrom) return write("503 5.5.1 Need MAIL FROM first");
        const address = parsePath(line, "RCPT TO");
        if (!address) return write("501 5.5.4 Invalid forward-path");
        if (rcptTo.length >= maxRecipients) return write("452 4.5.3 Too many recipients");
        let accepted;
        try {
          accepted = canAccept(address);
        } catch {
          return write("451 4.3.0 Temporary recipient lookup failure");
        }
        // canAccept may answer with its own reply (for example a full mailbox).
        if (accepted && typeof accepted === "object" && accepted.reply) return write(accepted.reply);
        if (!accepted) return write("550 5.1.1 No such user here");
        if (greylist && greylist.check(socket.remoteAddress ?? "", mailFrom ?? "", address).action === "defer") {
          return write("451 4.7.1 Greylisted, please try again later");
        }
        rcptTo.push(address);
        return write("250 2.1.5 Ok");
      }
      if (upperVerb === "DATA") {
        if (line.toUpperCase() !== "DATA") return write("501 5.5.4 DATA takes no arguments");
        if (!hasMailFrom || rcptTo.length === 0) return write("503 5.5.1 Need MAIL FROM and RCPT TO first");
        dataChunks = [];
        dataBytes = 0;
        dataLines = 0;
        dataBlock = newDataBlock(Math.min(DATA_BLOCK_BYTES, maxMessageBytes + 2));
        dataBlockBytes = 0;
        if (!dataBlock) return write("452 4.3.1 Insufficient system storage, try again later");
        inData = true;
        return write("354 End data with <CR><LF>.<CR><LF>");
      }
      if (upperVerb === "STARTTLS") {
        if (!secureContext || secure) return write("502 5.5.1 STARTTLS not available");
        if (line.toUpperCase() !== "STARTTLS") return write("501 5.5.4 STARTTLS takes no arguments");
        if (!greeted) return write("503 5.5.1 Send EHLO first");
        write("220 2.0.0 Ready to start TLS");
        // Anything pipelined after STARTTLS arrived in plaintext: discard it so
        // it can never be read as if it came over TLS (command injection).
        buffer = EMPTY;
        socket.removeListener("data", onData);
        const secured = new tls.TLSSocket(socket, { isServer: true, secureContext });
        conn = secured;
        secured.on("secure", () => {
          secure = true;
          // RFC 3207 §4.2: forget everything learned before the handshake.
          greeted = false;
          helo = null;
          resetTransaction();
        });
        secured.on("data", onData);
        secured.on("error", () => secured.destroy());
        return;
      }
      if (upperVerb === "RSET") {
        if (line.toUpperCase() !== "RSET") return write("501 5.5.4 RSET takes no arguments");
        resetTransaction();
        return write("250 2.0.0 Ok");
      }
      if (upperVerb === "NOOP") return write("250 2.0.0 Ok");
      if (upperVerb === "QUIT") {
        if (line.toUpperCase() !== "QUIT") return write("501 5.5.4 QUIT takes no arguments");
        return closeWith(`221 2.0.0 ${hostname} closing connection`);
      }
      if (line === "") return; // tolerate an empty command record.
      return write("500 5.5.2 Command unrecognized");
    };

    const handleDataLine = (wireLine) => {
      if (wireLine.length === 1 && wireLine[0] === 0x2e) return finishData();
      // RFC 5321 transparency removes the first dot from every non-terminator
      // line that begins with a dot (conforming senders will have added it).
      const line = wireLine.length > 1 && wireLine[0] === 0x2e ? wireLine.subarray(1) : wireLine;
      if (line.length + 2 > maxDataLineBytes) return closeWith("552 5.3.4 Message line too long");
      if (line.includes(0x00)) return closeWith("550 5.6.0 NUL octet not permitted with 8BITMIME");
      if (dataBytes + line.length + 2 > maxMessageBytes + 2) return closeWith("552 5.3.4 Message size exceeds fixed maximum message size");
      dataLines++;
      if (dataLines > maxDataLines) return closeWith("552 5.3.4 Message has too many lines");
      const needed = line.length + 2;
      if (dataBlockBytes + needed > dataBlock.length) {
        dataChunks.push(dataBlock.subarray(0, dataBlockBytes));
        dataBlock = newDataBlock(Math.min(DATA_BLOCK_BYTES, maxMessageBytes + 2 - dataBytes));
        dataBlockBytes = 0;
        if (!dataBlock) return closeWith("452 4.3.1 Insufficient system storage, try again later");
      }
      line.copy(dataBlock, dataBlockBytes);
      dataBlockBytes += line.length;
      CRLF_BYTES.copy(dataBlock, dataBlockBytes);
      dataBlockBytes += 2;
      dataBytes += line.length + 2;
    };

    const processBuffer = () => {
      while (!closed) {
        if (delivering) return;
        const status = lineStatus(buffer);
        if (status?.malformed) return closeWith("500 5.5.2 Bare CR or LF is not permitted");
        // A conforming client adds one transparency dot before a dot-leading
        // line, so the wire form may be one octet longer than the logical line.
        const maxPending = inData ? Math.max(maxDataLineBytes + 1, 1) : maxCommandLineBytes;
        if (!status) {
          if (buffer.length + 2 > maxPending) {
            return closeWith(inData ? "552 5.3.4 Message line too long" : "500 5.5.2 Command line too long");
          }
          return;
        }
        const line = buffer.subarray(0, status.end);
        buffer = buffer.subarray(status.end + 2);
        if (inData) handleDataLine(line);
        else handleCommand(line);
      }
    };

    const onData = (chunk) => {
      if (closed) return;
      buffer = buffer.length ? Buffer.concat([buffer, chunk], buffer.length + chunk.length) : chunk;
      processBuffer();
    };
    socket.on("data", onData);
    socket.on("timeout", () => closeWith("421 4.4.2 Idle timeout"));
    socket.on("error", () => {});
  });

  return {
    listen(port = 25, host = "0.0.0.0") {
      return new Promise((resolve) => server.listen(port, host, () => resolve({ port: server.address().port })));
    },
    close() {
      return new Promise((resolve) => server.close(resolve));
    },
  };
}
