const API = location.origin;
let TOKEN = sessionStorage.getItem('bastionary_token') || '';
let STATE = { licenses: [], apps: [], isSuperadmin: false };

function $(id) { return document.getElementById(id); }
function esc(s) { return String(s == null ? '' : s).replace(/[&<>"']/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c])); }
function relTime(iso) {
  if (!iso) return '';
  const diff = (Date.now() - new Date(iso).getTime()) / 1000;
  if (Math.abs(diff) < 60)    return 'just now';
  if (diff < 0) { // future
    const f = -diff;
    if (f < 3600)  return 'in ' + Math.floor(f / 60) + 'm';
    if (f < 86400) return 'in ' + Math.floor(f / 3600) + 'h';
    return 'in ' + Math.floor(f / 86400) + 'd';
  }
  if (diff < 3600)    return Math.floor(diff / 60) + 'm ago';
  if (diff < 86400)   return Math.floor(diff / 3600) + 'h ago';
  return Math.floor(diff / 86400) + 'd ago';
}

async function exec(command, params = {}) {
  if (!TOKEN) throw new Error('Not signed in');
  const r = await fetch(`${API}/api/v1/execute`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json', Authorization: `Bearer ${TOKEN}` },
    body: JSON.stringify({ command, params }),
  });
  const body = await r.json();
  if (!r.ok || body.ok === false) {
    const msg = (body.error && (body.error.message || body.error)) || body.detail || 'Command failed';
    throw new Error(typeof msg === 'string' ? msg : JSON.stringify(msg));
  }
  return body.data || {};
}
function showAlert(id, kind, msg) {
  const el = $(id);
  el.innerHTML = `<div class="alert alert-${kind}">${esc(msg)}</div>`;
  if (kind === 'ok') setTimeout(() => { el.innerHTML = ''; }, 3500);
}

if (!TOKEN) {
  $('auth-warn').innerHTML = `<div class="alert alert-err">You're not signed in. <a href="/login" class="underline">Sign in</a> to manage licenses.</div>`;
}

// ────────────────────────────────────────────────────────────────────
// Me (to know if superadmin → use LIST_ALL)
// ────────────────────────────────────────────────────────────────────
async function loadMe() {
  try {
    const me = await exec('USER.ME', {});
    STATE.isSuperadmin = !!me.is_superadmin;
  } catch (e) { /* ignore */ }
}

// ────────────────────────────────────────────────────────────────────
// Apps
// ────────────────────────────────────────────────────────────────────
async function loadApps() {
  try {
    const d = await exec('APP.LIST', {});
    STATE.apps = d.items || d.apps || [];
    renderApps();
  } catch (e) {
    showAlert('apps-alert', 'err', e.message);
  }
}
function renderApps() {
  const box = $('apps-list');
  if (!STATE.apps.length) {
    box.innerHTML = '<div class="muted text-sm">No apps registered. Register one to start issuing keys.</div>';
  } else {
    box.innerHTML = STATE.apps.map(a =>
      `<div class="flex items-center justify-between p-2 px-3 rounded-lg bg-white/3 border border-white/6">
         <div>
           <div class="text-sm font-semibold">${esc(a.name || a.slug)}</div>
           <div class="mono text-[11px] text-white/50">${esc(a.slug || '')}</div>
         </div>
         <span class="pill pill-blue">${esc(a.licenses_count ?? '?')} keys</span>
       </div>`
    ).join('');
  }
  // Populate issue-modal dropdown
  const sel = $('i-app');
  if (STATE.apps.length) {
    sel.innerHTML = STATE.apps.map(a => `<option value="${esc(a.slug || '')}">${esc(a.name || a.slug)}</option>`).join('');
  } else {
    sel.innerHTML = '<option value="">(register an app first)</option>';
  }
}

// ────────────────────────────────────────────────────────────────────
// Licenses
// ────────────────────────────────────────────────────────────────────
async function loadLicenses() {
  try {
    const cmd = STATE.isSuperadmin ? 'LICENSE.LIST_ALL' : 'LICENSE.LIST';
    const d = await exec(cmd, { per_page: 200 });
    STATE.licenses = d.items || d.licenses || [];
    renderStats();
    renderLicenses();
  } catch (e) {
    $('lic-body').innerHTML = `<tr><td colspan="6" class="muted">${esc(e.message)}</td></tr>`;
    $('lic-sub').textContent = '—';
  }
}
function renderStats() {
  const l = STATE.licenses;
  $('s-total').textContent = l.length;
  $('s-active').textContent = l.filter(x => (x.status || 'active') === 'active').length;
  $('s-expired').textContent = l.filter(x => x.status === 'expired').length;
  $('s-revoked').textContent = l.filter(x => x.status === 'revoked').length;
  $('lic-sub').textContent = `${l.length} key${l.length === 1 ? '' : 's'}`;
}
function appLabel(l) {
  if (l.app_slug) return l.app_slug;
  if (l.app_name) return l.app_name;
  const app = STATE.apps.find(a => a.id === l.app_id);
  return app ? (app.slug || app.name) : (l.app_id ? l.app_id.slice(0, 8) + '…' : '—');
}

function renderLicenses() {
  const filterStatus = $('filter-status').value;
  const q = $('filter-search').value.trim().toLowerCase();
  const rows = STATE.licenses.filter(l => {
    if (filterStatus && (l.status || 'active') !== filterStatus) return false;
    if (q && !(l.key || '').toLowerCase().includes(q)) return false;
    return true;
  });
  if (!rows.length) {
    $('lic-body').innerHTML = '<tr><td colspan="6" class="muted">No licenses match.</td></tr>';
    return;
  }
  $('lic-body').innerHTML = rows.map(l => {
    const status = l.status || 'active';
    const pillCls = status === 'active' ? 'pill-green' : (status === 'expired' ? 'pill-amber' : 'pill-red');
    const expires = l.expires_at ? relTime(l.expires_at) : 'never';
    const shortKey = l.key || l.masked_key || ('lic_' + (l.id || '').slice(0, 8));
    return `
      <tr>
        <td class="mono">${esc(shortKey)}</td>
        <td>${esc(appLabel(l))}</td>
        <td><span class="pill pill-purple">${esc(l.tier || '—')}</span></td>
        <td><span class="pill ${pillCls}">${esc(status)}</span></td>
        <td class="muted">${esc(expires)}</td>
        <td>${status === 'revoked' ? '' : `<button class="btn-danger" data-revoke="${esc(l.id || '')}" data-key="${esc(l.key || '')}">Revoke</button>`}</td>
      </tr>
    `;
  }).join('');

  $('lic-body').querySelectorAll('[data-revoke]').forEach(btn => {
    btn.addEventListener('click', async () => {
      if (!confirm('Revoke this license? It will stop validating immediately.')) return;
      btn.disabled = true;
      try {
        const params = {};
        if (btn.dataset.revoke) params.license_id = btn.dataset.revoke;
        if (btn.dataset.key) params.key = btn.dataset.key;
        await exec('LICENSE.REVOKE', params);
        await loadLicenses();
        showAlert('lic-alert', 'ok', 'License revoked.');
      } catch (e) {
        showAlert('lic-alert', 'err', e.message);
      } finally { btn.disabled = false; }
    });
  });
}

$('filter-status').addEventListener('change', renderLicenses);
$('filter-search').addEventListener('input', renderLicenses);

// ────────────────────────────────────────────────────────────────────
// Issue modal
// ────────────────────────────────────────────────────────────────────
function openModal(id) { $(id).classList.add('open'); }
function closeModal(id) { $(id).classList.remove('open'); }

$('btn-issue').addEventListener('click', () => {
  if (!STATE.apps.length) { showAlert('apps-alert', 'err', 'Register an app first.'); return; }
  $('issue-result').classList.add('hide');
  $('issue-alert').innerHTML = '';
  openModal('modal-issue');
});
$('btn-add-app').addEventListener('click', () => {
  $('a-name').value = $('a-slug').value = $('a-desc').value = '';
  $('app-alert').innerHTML = '';
  openModal('modal-app');
});

document.querySelectorAll('[data-close-modal]').forEach(b =>
  b.addEventListener('click', () => document.querySelectorAll('.modal-bg.open').forEach(m => m.classList.remove('open')))
);
document.addEventListener('keydown', e => { if (e.key === 'Escape') document.querySelectorAll('.modal-bg.open').forEach(m => m.classList.remove('open')); });

$('btn-submit-issue').addEventListener('click', async () => {
  const params = { app_slug: $('i-app').value };
  if (!params.app_slug) { showAlert('issue-alert', 'err', 'Pick an app.'); return; }
  const tier = $('i-tier').value; if (tier) params.tier = tier;
  const licType = $('i-license-type').value; if (licType) params.license_type = licType;
  const max = parseInt($('i-max').value, 10); if (max > 0) params.max_activations = max;
  const days = parseInt($('i-expires').value, 10);
  if (days > 0) params.expires_at = new Date(Date.now() + days * 86400000).toISOString();
  const user = $('i-user').value.trim(); if (user) params.user_id = user;

  const btn = $('btn-submit-issue'); btn.disabled = true;
  try {
    const d = await exec('LICENSE.CREATE', params);
    const key = d.key || d.license_key || d.license?.key || '';
    $('issue-key').textContent = key || JSON.stringify(d, null, 2);
    $('issue-result').classList.remove('hide');
    await loadLicenses();
  } catch (e) {
    showAlert('issue-alert', 'err', e.message);
  } finally { btn.disabled = false; }
});

$('copy-key').addEventListener('click', async () => {
  try {
    await navigator.clipboard.writeText($('issue-key').textContent);
    $('copy-key').textContent = 'Copied ✓';
    setTimeout(() => { $('copy-key').textContent = 'Copy'; }, 1600);
  } catch (e) {}
});

$('btn-submit-app').addEventListener('click', async () => {
  const name = $('a-name').value.trim();
  const slug = $('a-slug').value.trim();
  const desc = $('a-desc').value.trim();
  if (!name || !slug) { showAlert('app-alert', 'err', 'Name and slug required.'); return; }
  if (!/^[a-z0-9-]+$/.test(slug)) { showAlert('app-alert', 'err', 'Slug must be lowercase letters, digits, dashes.'); return; }
  const btn = $('btn-submit-app'); btn.disabled = true;
  try {
    const params = { name, slug };
    if (desc) params.description = desc;
    await exec('APP.REGISTER', params);
    showAlert('app-alert', 'ok', 'App registered.');
    setTimeout(() => { closeModal('modal-app'); loadApps(); }, 600);
  } catch (e) {
    showAlert('app-alert', 'err', e.message);
  } finally { btn.disabled = false; }
});

// ────────────────────────────────────────────────────────────────────
// Validate widget
// ────────────────────────────────────────────────────────────────────
$('btn-validate').addEventListener('click', async () => {
  const key = $('v-key').value.trim();
  if (!key) { showAlert('v-alert', 'err', 'Enter a license key.'); return; }
  const params = { key };
  const fp = $('v-fp').value.trim();
  if (fp) params.machine_fingerprint = fp;
  const btn = $('btn-validate'); btn.disabled = true;
  try {
    const d = await exec('LICENSE.VALIDATE', params);
    $('v-out').textContent = JSON.stringify(d, null, 2);
    $('v-out').classList.remove('hide');
    const valid = d.valid || d.status === 'active';
    showAlert('v-alert', valid ? 'ok' : 'err', valid ? 'Key is VALID.' : 'Key is NOT valid.');
  } catch (e) {
    showAlert('v-alert', 'err', e.message);
    $('v-out').classList.add('hide');
  } finally { btn.disabled = false; }
});

// ────────────────────────────────────────────────────────────────────
if (TOKEN) {
  (async () => {
    await loadMe();
    await loadApps();
    await loadLicenses();
  })();
}
