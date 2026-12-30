import { describe, expect, it } from "vitest";
import { parseMime } from "../src/parse/mime.js";

describe("parseMime", () => {
  const RAW = "From: Alice Example <alice@example.com>\r\nTo: Bob <bob@example.com>\r\nSubject: Hello MIME\r\nMessage-ID: <msg-1@example.com>\r\nDate: Tue, 12 May 2026 10:00:00 +0000\r\n\r\nThis is the body text.";

  it("parses headers and body", async () => {
    const result = await parseMime(RAW);
    expect(result.subject).toBe("Hello MIME");
    expect(result.from[0]?.address).toBe("alice@example.com");
    expect(result.to[0]?.address).toBe("bob@example.com");
    expect(result.messageId).toContain("msg-1@example.com");
    expect(result.text).toContain("This is the body text.");
  });

  it("returns empty arrays and nulls for a minimal message", async () => {
    const minimal = "Subject: Bare\r\n\r\nNo body";
    const result = await parseMime(minimal);
    expect(result.from).toEqual([]);
    expect(result.attachments).toEqual([]);
    expect(result.html).toBeNull();
    expect(result.references).toEqual([]);
  });

  it("sanitizes the html body and strips script tags", async () => {
    const HTML_RAW =
      "From: a@example.com\r\nTo: b@example.com\r\nSubject: HTML\r\nContent-Type: text/html; charset=utf-8\r\n\r\n<html>\r\n<body>\r\n<p>Safe</p>\r\n<script>alert(1)</script>\r\n</body>\r\n</html>";
    const result = await parseMime(HTML_RAW);
    expect(result.html).not.toBeNull();
    expect(result.html).toContain("Safe");
    expect(result.html).not.toContain("<script>");
    expect(result.html).not.toContain("alert(1)");
  });
});
