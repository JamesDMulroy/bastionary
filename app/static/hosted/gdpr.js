const API = '/api/v1/execute';
let token = sessionStorage.getItem('bastionary_token');

async function cmd(command, params = {}) {
  const r = await fetch(API, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json', 'Authorization': `Bearer ${token}` },
    body: JSON.stringify({ command, params })
  });
  return r.json();
}

function getUid(required = true) {
  const uid = document.getElementById('gdpr-uid').value.trim();
  if (required && !uid) { alert('Enter a User ID first.'); return null; }
  return uid;
}

async function exportData() {
  const user_id = getUid();
  if (!user_id) return;
  const btn = document.getElementById('export-btn');
  btn.disabled = true; btn.textContent = 'Exporting…';
  const r = await cmd('GDPR.EXPORT', { user_id });
  btn.disabled = false; btn.textContent = 'Export User Data';
  const el = document.getElementById('export-result');
  if (r.ok) {
    const blob = new Blob([JSON.stringify(r.data, null, 2)], { type: 'application/json' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url; a.download = `gdpr-export-${user_id}.json`; a.click();
    el.innerHTML = '<div class="notice notice-green">Data exported and downloaded.</div>';
  } else {
    el.innerHTML = `<div class="notice notice-red">${escH(r.error || 'Export failed')}</div>`;
  }
}

async function anonymizeUser() {
  const user_id = getUid();
  if (!user_id) return;
  if (!document.getElementById('anon-confirm').checked) {
    alert('Please check the confirmation checkbox.'); return;
  }
  const r = await cmd('GDPR.ANONYMIZE', { user_id });
  const el = document.getElementById('anon-result');
  el.innerHTML = r.ok
    ? `<div class="notice notice-green">User ${escH(user_id)} anonymized. PII has been pseudonymized.</div>`
    : `<div class="notice notice-red">${escH(r.error || 'Anonymization failed')}</div>`;
  if (r.ok) document.getElementById('anon-confirm').checked = false;
}

async function purgeData() {
  if (!document.getElementById('purge-confirm').checked) {
    alert('Please check the confirmation checkbox.'); return;
  }
  const r = await cmd('GDPR.PURGE');
  const el = document.getElementById('purge-result');
  el.innerHTML = r.ok
    ? `<div class="notice notice-green">Purge complete. ${escH(r.data?.deleted_count ?? '')} records removed.</div>`
    : `<div class="notice notice-red">${escH(r.error || 'Purge failed')}</div>`;
  if (r.ok) document.getElementById('purge-confirm').checked = false;
}

Actions.register({ exportData, anonymizeUser, purgeData });
