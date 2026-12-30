#!/usr/bin/env bash
# Deploy the Bastionary Mail web client to your own host.
#
# Usage:
#   BM_DEPLOY_HOST=mail.example.com \
#   BM_DEPLOY_USER=root \
#   BM_DEPLOY_PATH=/opt/bastionary-mail \
#   BM_DEPLOY_PORT=3030 \
#     ./infra/deploy/deploy-web.sh
#
# The script builds the Next.js standalone bundle, rsyncs it to the target
# host, refreshes the systemd unit, and reloads Caddy. It expects the host to
# already have node>=20 and rsync available; the matching Caddy snippet lives
# at infra/caddy/Caddyfile.example.

set -euo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
WEB_APP_DIR="${REPO_ROOT}/apps/web"

DEPLOY_HOST="${BM_DEPLOY_HOST:?set BM_DEPLOY_HOST to your server}"
DEPLOY_USER="${BM_DEPLOY_USER:-root}"
DEPLOY_PATH="${BM_DEPLOY_PATH:-/opt/bastionary-mail}"
DEPLOY_PORT="${BM_DEPLOY_PORT:-3030}"
DEPLOY_SERVICE="${BM_DEPLOY_SERVICE:-bastionary-mail.service}"

echo "==> Bastionary Mail deploy"
echo "    host:    ${DEPLOY_USER}@${DEPLOY_HOST}"
echo "    path:    ${DEPLOY_PATH}"
echo "    port:    ${DEPLOY_PORT}"
echo "    service: ${DEPLOY_SERVICE}"

echo "==> Building monorepo (turbo build)"
cd "${REPO_ROOT}"
pnpm install --frozen-lockfile
pnpm build

STANDALONE_DIR="${WEB_APP_DIR}/.next/standalone"
STATIC_DIR="${WEB_APP_DIR}/.next/static"
PUBLIC_DIR="${WEB_APP_DIR}/public"

if [[ ! -d "${STANDALONE_DIR}" ]]; then
  echo "ERROR: ${STANDALONE_DIR} not produced — confirm next.config.ts has output: 'standalone'." >&2
  exit 1
fi

# Place static + public assets where the standalone server expects them.
mkdir -p "${STANDALONE_DIR}/apps/web/.next"
rsync -a --delete "${STATIC_DIR}/" "${STANDALONE_DIR}/apps/web/.next/static/"
if [[ -d "${PUBLIC_DIR}" ]]; then
  rsync -a --delete "${PUBLIC_DIR}/" "${STANDALONE_DIR}/apps/web/public/"
fi

echo "==> Syncing standalone bundle to ${DEPLOY_HOST}"
ssh "${DEPLOY_USER}@${DEPLOY_HOST}" "mkdir -p '${DEPLOY_PATH}/releases' '${DEPLOY_PATH}/shared'"

RELEASE_TAG="$(date +%Y%m%d-%H%M%S)"
RELEASE_PATH="${DEPLOY_PATH}/releases/${RELEASE_TAG}"

rsync -az --delete \
  --exclude="node_modules/.cache" \
  "${STANDALONE_DIR}/" "${DEPLOY_USER}@${DEPLOY_HOST}:${RELEASE_PATH}/"

echo "==> Atomically swapping ${DEPLOY_PATH}/current"
ssh "${DEPLOY_USER}@${DEPLOY_HOST}" \
  "ln -sfn '${RELEASE_PATH}' '${DEPLOY_PATH}/current'"

echo "==> Writing systemd unit (idempotent)"
SYSTEMD_UNIT="/etc/systemd/system/${DEPLOY_SERVICE}"
ssh "${DEPLOY_USER}@${DEPLOY_HOST}" "cat > '${SYSTEMD_UNIT}'" <<UNIT
[Unit]
Description=Bastionary Mail web client
Wants=network-online.target
After=network-online.target

[Service]
Environment=NODE_ENV=production
Environment=PORT=${DEPLOY_PORT}
Environment=HOSTNAME=127.0.0.1
EnvironmentFile=-${DEPLOY_PATH}/shared/env
WorkingDirectory=${DEPLOY_PATH}/current/apps/web
ExecStart=/usr/bin/env node server.js
Restart=always
RestartSec=5
User=www-data
Group=www-data

[Install]
WantedBy=multi-user.target
UNIT

echo "==> Reloading services"
ssh "${DEPLOY_USER}@${DEPLOY_HOST}" "systemctl daemon-reload && systemctl enable --now '${DEPLOY_SERVICE}' && systemctl restart '${DEPLOY_SERVICE}'"

echo "==> Reloading Caddy"
ssh "${DEPLOY_USER}@${DEPLOY_HOST}" "systemctl reload caddy || systemctl restart caddy"

echo "==> Verifying /api/health"
ssh "${DEPLOY_USER}@${DEPLOY_HOST}" \
  "curl -fsS --max-time 10 http://127.0.0.1:${DEPLOY_PORT}/api/health"

echo
echo "==> Pruning old releases (keeping last 5)"
ssh "${DEPLOY_USER}@${DEPLOY_HOST}" \
  "ls -1dt '${DEPLOY_PATH}/releases'/* 2>/dev/null | tail -n +6 | xargs -r rm -rf"

echo "==> Deploy complete: ${RELEASE_TAG}"
