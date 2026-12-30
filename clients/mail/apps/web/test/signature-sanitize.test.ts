import { describe, expect, it } from "vitest";
import { sanitizeSignatureHtml } from "../src/lib/mail/identity";

describe("sanitizeSignatureHtml", () => {
  it("keeps ordinary links and formatting", () => {
    const out = sanitizeSignatureHtml('<b>Ana</b> <a href="https://example.org/a?x=1&amp;y=2">site</a>');
    expect(out).toContain("<b>Ana</b>");
    expect(out).toContain('href="https://example.org/a?x=1&amp;y=2"');
  });

  it("keeps mailto and relative links", () => {
    expect(sanitizeSignatureHtml('<a href="mailto:a@example.org">m</a>')).toContain("href=");
    expect(sanitizeSignatureHtml('<a href="/about">r</a>')).toContain('href="/about"');
  });

  it.each([
    "<a href=javascript:alert(1)>x</a>",
    '<a href="  JavaScript:alert(1)">x</a>',
    '<a href="java&#x09;script:alert(1)">x</a>',
    '<a href="javascript&colon;alert(1)">x</a>',
    '<a href="vbscript:msgbox(1)">x</a>',
    '<img src="data:text/html;base64,PHNjcmlwdD4=">',
    '<a href="//evil.example/x">x</a>',
    '<a href="\\\\evil.example\\x">x</a>',
    '<a href="/\\evil.example">x</a>',
  ])("drops unsafe URL in %s", (html) => {
    const out = sanitizeSignatureHtml(html);
    expect(out).not.toMatch(/href=|src=/);
  });

  it("drops style and event handlers", () => {
    const out = sanitizeSignatureHtml('<span style="position:fixed" onclick="x()">s</span>');
    expect(out).toBe("<span>s</span>");
  });
});

describe("sanitizeSignatureHtml quoting", () => {
  it("does not let a quoted '>' smuggle an event handler", () => {
    const out = sanitizeSignatureHtml('<a title=">"/onmouseover=alert(1) x="">x</a>');
    expect(out).not.toMatch(/onmouseover\s*=/i);
    expect(out).not.toContain(" x=");
  });

  it("drops non-allowlisted attributes the body sanitizer would add", () => {
    const out = sanitizeSignatureHtml('<a href="https://example.org" target="_blank" rel="x">s</a>');
    expect(out).not.toContain("target=");
    expect(out).not.toContain("rel=");
  });
});
