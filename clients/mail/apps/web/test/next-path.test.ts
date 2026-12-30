import { describe, expect, it } from "vitest";
import { safeNextPath } from "../src/lib/auth/next-path";

describe("safeNextPath", () => {
  it("keeps paths on this site", () => {
    expect(safeNextPath("/inbox")).toBe("/inbox");
    expect(safeNextPath("/thread/1?x=2#m")).toBe("/thread/1?x=2#m");
  });

  it("refuses anything that leaves the site", () => {
    for (const bad of [
      null,
      "",
      "inbox",
      "//evil.example",
      "/\\evil.example",
      "/\t/evil.example",
      "https://evil.example/",
      "/%0a/evil.example",
    ]) {
      const out = safeNextPath(bad);
      expect(new URL(out, "https://mail.example.com").origin).toBe("https://mail.example.com");
    }
    expect(safeNextPath("/\\evil.example")).toBe("/inbox");
  });
});
