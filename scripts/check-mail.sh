#!/usr/bin/env bash
# Install, lint, test and build the Bastionary Mail clients (clients/mail).
set -euo pipefail
cd "$(dirname "$0")/../clients/mail"
pnpm install --frozen-lockfile
pnpm audit
pnpm exec turbo run lint test --continue
pnpm --filter web build
pnpm --filter web exec tsc --noEmit
pnpm --filter @bastionary-mail/mobile exec tsc --noEmit
node --test apps/web/tests/*.test.mjs
(cd ../../servers/mail && node --test $(find src -name '*.test.mjs'))
echo "mail: ok"
