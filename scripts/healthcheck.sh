#!/bin/sh

BASTIONARY_URL=${BASTIONARY_URL:-http://localhost:8400}
ENDPOINT=$BASTIONARY_URL/health

TMPFILE=$(mktemp "${TMPDIR:-/tmp}/bastionary-health.XXXXXXXX") || {
  echo 'FAIL: could not create a temporary health response file' >&2
  exit 1
}

trap 'rm -f -- "$TMPFILE"' EXIT

HTTP_CODE=$(curl -s --max-time 10 -o "$TMPFILE" -w '%{http_code}' "$ENDPOINT" 2>/dev/null)
CURL_RC=$?

if [ $CURL_RC -ne 0 ]; then
  echo 'FAIL: /health unreachable (curl exit: $CURL_RC)'
  exit 1
fi

if [ $HTTP_CODE != 200 ]; then
  echo "FAIL: /health returned HTTP $HTTP_CODE"
  exit 1
fi

UPTIME=$(grep -o 'uptime_seconds[^,}]*' "$TMPFILE" | cut -d: -f2 | tr -d ' ')
if [ -n "$UPTIME" ]; then
  echo "OK: /health returned 200 (uptime: $UPTIME)"
else
  echo 'OK: /health returned 200'
fi

exit 0
