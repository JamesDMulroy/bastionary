#!/usr/bin/env bash
set -euo pipefail
BASE_URL="${BASTIONARY_MAIL_URL:-http://localhost:3000}"
HTTP_STATUS=$(curl -s -o /dev/null -w "%{http_code}" "$BASE_URL/api/health")
if [ "$HTTP_STATUS" != "200" ]; then
  echo "FAIL: $BASE_URL/api/health returned HTTP $HTTP_STATUS" >&2
  exit 1
fi
echo "OK: $BASE_URL/api/health returned 200"
