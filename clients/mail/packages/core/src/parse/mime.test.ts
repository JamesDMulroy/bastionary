import { describe, it, expect } from "vitest";
import { parseMime } from "./mime";

describe("parseMime - charset handling", () => {
  it("should parse UTF-8 encoded text correctly", async () => {
    // Standard UTF-8 email
    const raw = `From: sender@example.com\r
To: recipient@example.com\r
Subject: Test UTF-8\r
Content-Type: text/plain; charset=UTF-8\r
\r
Hello, world! 你好世界 مرحبا بالعالم`;

    const parsed = await parseMime(raw);
    expect(parsed.subject).toBe("Test UTF-8");
    expect(parsed.text).toContain("你好世界");
    expect(parsed.text).toContain("مرحبا بالعالم");
  });

  it("should parse ISO-8859-1 (Latin-1) encoded text", async () => {
    // ISO-8859-1 encoded email with special characters
    // Must be encoded as Buffer with 'latin1' encoding so mailparser receives actual bytes
    const rawString = `From: sender@example.com\r
To: recipient@example.com\r
Subject: Test ISO-8859-1\r
Content-Type: text/plain; charset=ISO-8859-1\r
Content-Transfer-Encoding: 8bit\r
\r
Café résumé naïve`;

    const raw = Buffer.from(rawString, "latin1");

    const parsed = await parseMime(raw);
    expect(parsed.text).toContain("Café");
  });

  it("should default to UTF-8 when charset is missing", async () => {
    const raw = `From: sender@example.com\r
To: recipient@example.com\r
Subject: No charset declared\r
Content-Type: text/plain\r
\r
Default UTF-8 text`;

    const parsed = await parseMime(raw);
    expect(parsed.text).toContain("Default UTF-8 text");
  });

  it("should sanitize HTML content during parsing", async () => {
    const raw = `From: sender@example.com\r
To: recipient@example.com\r
Subject: HTML with script\r
Content-Type: text/html; charset=UTF-8\r
\r
<p>Hello</p><script>alert('xss')</script><p>World</p>`;

    const parsed = await parseMime(raw);
    expect(parsed.html).toContain("Hello");
    expect(parsed.html).not.toContain("script");
    expect(parsed.html).not.toContain("alert");
  });
});
