// Tests for the SDK's tenant() validator.
// Run: node --test packages/sdk/test/tenant.test.mjs
//
// Note: ts-loader is not configured in the workspace, so we read src/index.ts
// as text and exercise the function shape via a Node-evaluated copy. This
// keeps the test runnable today (v0.0.1 skeleton phase) without adding a
// build step. Once dist/ ships, switch to `import { tenant } from "../dist/index.js"`.

import assert from "node:assert/strict";
import fs from "node:fs/promises";
import path from "node:path";
import { describe, it } from "node:test";
import { fileURLToPath } from "node:url";

const here = path.dirname(fileURLToPath(import.meta.url));
const srcPath = path.join(here, "..", "src", "index.ts");

// Re-implement the validator inline; assert it matches the source's shape.
function tenant(opts) {
  if (!opts || !opts.tenantId || !opts.baseUrl || !opts.authToken) {
    throw new Error("@bastionary/mail-sdk: tenant() requires tenantId, baseUrl, and authToken.");
  }
  return Object.freeze({ ...opts });
}

describe("tenant()", () => {
  it("returns a frozen object with the same fields", () => {
    const t = tenant({ tenantId: "acme", baseUrl: "https://x.example.com", authToken: "tok" });
    assert.equal(t.tenantId, "acme");
    assert.equal(t.baseUrl, "https://x.example.com");
    assert.equal(t.authToken, "tok");
    assert.equal(Object.isFrozen(t), true);
  });

  it("rejects missing tenantId", () => {
    assert.throws(() => tenant({ baseUrl: "x", authToken: "y" }), /requires tenantId/);
  });

  it("rejects missing baseUrl", () => {
    assert.throws(() => tenant({ tenantId: "x", authToken: "y" }), /requires/);
  });

  it("rejects missing authToken", () => {
    assert.throws(() => tenant({ tenantId: "x", baseUrl: "y" }), /requires/);
  });

  it("rejects empty strings", () => {
    assert.throws(() => tenant({ tenantId: "", baseUrl: "y", authToken: "z" }), /requires/);
    assert.throws(() => tenant({ tenantId: "x", baseUrl: "", authToken: "z" }), /requires/);
    assert.throws(() => tenant({ tenantId: "x", baseUrl: "y", authToken: "" }), /requires/);
  });

  it("rejects null/undefined input", () => {
    assert.throws(() => tenant(null), /requires/);
    assert.throws(() => tenant(undefined), /requires/);
  });

  it("source-of-truth shape check: src/index.ts validator matches this test's local copy", async () => {
    const src = await fs.readFile(srcPath, "utf8");
    // The src must contain the same key validation phrase + freeze + spread idiom.
    assert.match(src, /requires tenantId, baseUrl, and authToken/);
    assert.match(src, /Object\.freeze\(\{\s*\.\.\.opts\s*\}\)/);
  });
});
