#!/usr/bin/env bash
set -euo pipefail
fail(){ echo "FAILED: $1"; exit 1; }
: "${JMAP_SESSION_URL:?JMAP_SESSION_URL required}"
: "${BASTIONARY_TOKEN:?BASTIONARY_TOKEN required}"
session_json=$(curl -sf -H "Authorization: Bearer ${BASTIONARY_TOKEN}" -H "Accept: application/json" "${JMAP_SESSION_URL}") || fail "Step 1 GET session"
account_id=$(printf "%s" "${session_json}" | python3 -c "import sys,json;d=json.load(sys.stdin);print(list(d['accounts'].keys())[0])") || fail "Step 1 accountId"
api_url=$(printf "%s" "${session_json}" | python3 -c "import sys,json;print(json.load(sys.stdin)['apiUrl'])") || fail "Step 1 apiUrl"
mailbox_resp=$(curl -sf -X POST "${api_url}" -H "Authorization: Bearer ${BASTIONARY_TOKEN}" -H "Content-Type: application/json" -d "{\"using\":[\"urn:ietf:params:jmap:core\",\"urn:ietf:params:jmap:mail\"],\"methodCalls\":[[\"Mailbox/get\",{\"accountId\":\"${account_id}\",\"ids\":null},\"0\"]]}") || fail "Step 2 Mailbox/get"
mbox_count=$(printf "%s" "${mailbox_resp}" | python3 -c "import sys,json;d=json.load(sys.stdin);r=[x for x in d.get('methodResponses',[]) if x[0]=='Mailbox/get'];print(len(r[0][1].get('list',[]))if r else 0)") || fail "Step 2 parse"
[ "${mbox_count}" -ge 1 ] || fail "Step 2 no mailboxes"
email_resp=$(curl -sf -X POST "${api_url}" -H "Authorization: Bearer ${BASTIONARY_TOKEN}" -H "Content-Type: application/json" -d "{\"using\":[\"urn:ietf:params:jmap:core\",\"urn:ietf:params:jmap:mail\"],\"methodCalls\":[[\"Email/query\",{\"accountId\":\"${account_id}\"},\"0\"]]}") || fail "Step 3 Email/query"
has_ids=$(printf "%s" "${email_resp}" | python3 -c "import sys,json;d=json.load(sys.stdin);r=[x for x in d.get('methodResponses',[]) if x[0]=='Email/query'];print('yes' if r and 'ids' in r[0][1] else 'no')") || fail "Step 3 parse"
[ "${has_ids}" = "yes" ] || fail "Step 3 no ids field"
echo "SMOKE TEST PASSED"
exit 0
