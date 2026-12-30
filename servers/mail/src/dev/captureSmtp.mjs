// A tiny in-process SMTP sink — speaks just enough RFC 5321 to accept a message and
// capture it, for tests and local send-verification (stands in for a real relay,
// which needs owner-gated credentials). NOT a production path. Dependency-free.

import net from "node:net";

const CRLF = "\r\n";

// Undo dot-stuffing applied by the client.
const unstuff = (data) => data.replace(/(^|\r\n)\.\./g, "$1.");

export function startCaptureSmtp({ port = 0, host = "127.0.0.1" } = {}) {
  const messages = [];
  const server = net.createServer((socket) => {
    let mailFrom = null;
    const rcptTo = [];
    let inData = false;
    let dataBuf = "";
    let buffer = "";

    const write = (line) => socket.write(`${line}${CRLF}`);
    write("220 bastionary-capture ESMTP ready");

    socket.on("data", (chunk) => {
      buffer += chunk.toString("utf8");
      if (inData) {
        const endIdx = buffer.indexOf(`${CRLF}.${CRLF}`);
        if (endIdx !== -1) {
          dataBuf += buffer.slice(0, endIdx);
          buffer = buffer.slice(endIdx + `${CRLF}.${CRLF}`.length);
          inData = false;
          messages.push({ mailFrom, rcptTo: [...rcptTo], data: unstuff(dataBuf) });
          dataBuf = "";
          write("250 2.0.0 Ok: queued");
        } else {
          dataBuf += buffer;
          buffer = "";
        }
        return;
      }
      let lines = buffer.split(CRLF);
      buffer = lines.pop() ?? "";
      for (const line of lines) {
        const upper = line.toUpperCase();
        if (upper.startsWith("EHLO") || upper.startsWith("HELO")) write("250 bastionary-capture");
        else if (upper.startsWith("MAIL FROM:")) { mailFrom = line.slice(line.indexOf(":") + 1).replace(/^<|>.*$/g, "").trim(); write("250 2.1.0 Ok"); }
        else if (upper.startsWith("RCPT TO:")) { rcptTo.push(line.slice(line.indexOf(":") + 1).replace(/^<|>.*$/g, "").trim()); write("250 2.1.5 Ok"); }
        else if (upper.startsWith("DATA")) { inData = true; write("354 End data with <CR><LF>.<CR><LF>"); }
        else if (upper.startsWith("QUIT")) { write("221 2.0.0 Bye"); socket.end(); }
        else if (upper.startsWith("RSET")) { mailFrom = null; rcptTo.length = 0; write("250 2.0.0 Ok"); }
        else if (upper.startsWith("NOOP")) write("250 2.0.0 Ok");
        else write("250 2.0.0 Ok");
      }
    });
    socket.on("error", () => {});
  });

  return new Promise((resolve) => {
    server.listen(port, host, () => {
      resolve({
        host,
        port: server.address().port,
        messages,
        close: () => new Promise((r) => server.close(r)),
      });
    });
  });
}
