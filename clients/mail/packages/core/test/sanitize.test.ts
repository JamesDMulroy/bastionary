import { describe, expect, it } from "vitest";
import { sanitizeHtml } from "../src/parse/sanitize.js";

describe("sanitizeHtml", () => {
  it("drops id and class so mail cannot clobber globals or reuse app classes", () => {
    const out = sanitizeHtml('<div id="session" class="fixed inset-0">hi</div>');
    expect(out).not.toContain("id=");
    expect(out).not.toContain("class=");
    expect(out).toContain("hi");
  });

  it("drops script, event handlers and javascript: links", () => {
    const out = sanitizeHtml(
      '<a href="javascript:alert(1)" onclick="x()">a</a><img src=x onerror="y()"><script>z()</script>',
    );
    expect(out).not.toMatch(/javascript:|onclick|onerror|<script/i);
  });
});
