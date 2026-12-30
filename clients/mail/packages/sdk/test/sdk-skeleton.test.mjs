// Skeleton smoke for @bastionary/mail-sdk v0.0.1.
//
// Run: node --test packages/sdk/test/sdk-skeleton.test.mjs
//
// Once v0.0.2 implements mount() (per docs/sdk-design-questions.md), this
// file should grow to mount each surface against a fixture tenant and
// assert the `ready` event fires within 2s.

import assert from "node:assert/strict";
import { describe, it } from "node:test";

import fs from "node:fs/promises";
import path from "node:path";
import { fileURLToPath } from "node:url";
// Note: importing src/index.ts directly only works if a TS loader is set up.
// For this skeleton smoke we exercise the package's public surface from the
// JSON manifest + the type signature in src/index.ts; once a build emits
// dist/, switch to importing the dist artefact.
import pkg from "../package.json" with { type: "json" };

const here = path.dirname(fileURLToPath(import.meta.url));

describe("@bastionary/mail-sdk v0.0.1 skeleton", () => {
  it("declares the expected name and version", () => {
    assert.equal(pkg.name, "@bastionary/mail-sdk");
    assert.equal(pkg.version, "0.0.1");
  });

  it("declares a workspace dep on mail-core", () => {
    assert.equal(pkg.dependencies["@bastionarymail/core"], "workspace:*");
  });

  it("exposes both root and types subpath exports", () => {
    assert.deepEqual(Object.keys(pkg.exports).sort(), [".", "./types"]);
  });

  it("src/index.ts exports the documented surface (text-grep)", async () => {
    const src = await fs.readFile(path.join(here, "..", "src", "index.ts"), "utf8");
    for (const sym of ["MountTarget", "mount", "tenant", "VERSION"]) {
      assert.match(src, new RegExp("export[^\\n]+\\b" + sym + "\\b"));
    }
  });

  it("src/types.ts exports the documented type surface", async () => {
    const src = await fs.readFile(path.join(here, "..", "src", "types.ts"), "utf8");
    for (const sym of [
      "TenantContext",
      "EmbedSurface",
      "EmbedOptions",
      "FeatureToggles",
      "EmbedHandle",
      "EmbedEvents",
    ]) {
      assert.match(src, new RegExp("export[^\\n]+\\b" + sym + "\\b"));
    }
  });

  it("design questions doc exists with 10 numbered Qs", async () => {
    const doc = await fs.readFile(
      path.join(here, "..", "..", "..", "docs", "sdk-design-questions.md"),
      "utf8",
    );
    assert.match(doc, /## 1\. Embed model/);
    assert.match(doc, /## 10\. Out of scope/);
  });
});
