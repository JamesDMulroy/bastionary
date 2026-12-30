// Pre-build step: seed .next/browser/default-stylesheet.css so the webpack
// build's page-data collection can find the jsdom UA stylesheet.
// Root cause: jsdom resolves its stylesheet relative to __dirname at runtime,
// but after webpack bundles it, __dirname points to .next/server/chunks/ and
// the relative path ../../browser/default-stylesheet.css resolves to
// .next/browser/default-stylesheet.css which only Turbopack creates.
// Since cleanDistDir:false preserves this directory across builds, we seed it
// once here and it survives each webpack rebuild.
import { cpSync, mkdirSync } from "node:fs";
import { createRequire } from "node:module";
import { join } from "node:path";
import { fileURLToPath } from "node:url";

const __dirname = fileURLToPath(new URL(".", import.meta.url));
const webRoot = join(__dirname, "..");
const dest = join(webRoot, ".next", "browser", "default-stylesheet.css");
const destDir = join(webRoot, ".next", "browser");

const require = createRequire(import.meta.url);
const jsdomPkg = require.resolve("jsdom/package.json");
const jsdomRoot = join(jsdomPkg, "..");
const src = join(jsdomRoot, "lib", "jsdom", "browser", "default-stylesheet.css");

mkdirSync(destDir, { recursive: true });
cpSync(src, dest);
