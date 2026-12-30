import { describe, expect, it } from "vitest";
import { resolveHtml } from "../src/lib/mail/body";

const part = (partId: string) => ({ partId }) as never;

describe("resolveHtml", () => {
  it("prefers the HTML part", () => {
    const email = {
      htmlBody: [part("2")],
      textBody: [part("1")],
      bodyValues: { "1": { value: "plain" }, "2": { value: "<b>rich</b>" } },
    } as never;
    expect(resolveHtml(email)).toBe("<b>rich</b>");
  });

  it("turns text into escaped paragraphs", () => {
    const email = { htmlBody: [], textBody: [part("1")], bodyValues: { "1": { value: "a<b\nc&d" } } } as never;
    expect(resolveHtml(email)).toBe("<p>a&lt;b</p><p>c&amp;d</p>");
  });

  it("returns empty for no message or no body", () => {
    expect(resolveHtml(null)).toBe("");
    expect(resolveHtml({ htmlBody: [], textBody: [], bodyValues: {} } as never)).toBe("");
  });
});
