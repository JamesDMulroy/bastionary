const API = '/api/v1/execute';
let token = sessionStorage.getItem('bastionary_token');
let allCommands = [];

// Never throws: returns { ok, data } or { ok: false, error: '<readable text>', code }.
async function cmd(command, params = {}) {
  let r;
  try {
    r = await fetch(API, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json', 'Authorization': `Bearer ${token}` },
      body: JSON.stringify({ command, params })
    });
  } catch {
    return { ok: false, error: 'Cannot reach the server. Check your connection and try again.', code: 'OFFLINE' };
  }
  const body = await r.json().catch(() => ({}));
  if (body.ok) return body;
  const err = body.error || {};
  const fallback = r.status === 403 ? 'You do not have permission to do this.'
    : r.status === 401 ? 'Your session has ended. Sign in again.'
    : `Request failed (status ${r.status}).`;
  return { ...body, ok: false, code: err.code || `HTTP_${r.status}`,
           error: (typeof err === 'string' ? err : err.message) || body.detail || fallback };
}

function openModal(id) { document.getElementById(id).style.display = 'flex'; }
function closeModal(id) { document.getElementById(id).style.display = 'none'; }

function switchTab(name) {
  ['overview','database','backups','security','tools'].forEach(t => {
    document.getElementById('tab-' + t).classList.remove('u-display-none');
    document.getElementById('tab-' + t).style.display = t === name ? '' : 'none';
  });
  document.querySelectorAll('.tab').forEach((b, i) => {
    const names = ['overview','database','backups','security','tools'];
    b.classList.toggle('active', names[i] === name);
  });
  if (name === 'database') loadDbStatus();
  if (name === 'backups') loadBackups();
  if (name === 'tools') loadCommands();
}

function kv(label, value, pill) {
  return `<div class="row u-border-bottom-1px-solid-rgba-255-255-2-b6a6e7">
    <span class="muted u-font-size-9db179">${escH(label)}</span>
    ${pill ? `<span class="pill pill-${pill}">${escH(value)}</span>` : `<span class="u-font-size-13px">${escH(value)}</span>`}
  </div>`;
}

async function loadHealth() {
  const dot = document.getElementById('health-dot');
  const lbl = document.getElementById('health-label');
  const r = await cmd('SYS.HEALTH');
  const ok = r.ok;
  if (!ok && !r.data) {
    dot.className = 'pulse-dot red';
    lbl.textContent = r.code === 'OFFLINE' ? 'Unreachable' : 'Unavailable';
    document.getElementById('health-body').innerHTML = `<div class="notice notice-red">${escH(r.error)}</div>`;
    return;
  }
  dot.className = 'pulse-dot' + (ok ? '' : ' red');
  lbl.textContent = ok ? 'Healthy' : 'Degraded';
  const d = r.data || {};
  document.getElementById('health-body').innerHTML =
    kv('Status', ok ? 'healthy' : 'degraded', ok ? 'green' : 'red') +
    Object.entries(d).filter(([k]) => k !== 'status').map(([k, v]) =>
      kv(k, typeof v === 'object' ? JSON.stringify(v) : String(v))
    ).join('');
}

async function loadInfo() {
  const r = await cmd('SYS.INFO');
  if (!r.ok) { document.getElementById('info-body').innerHTML = `<div class="notice notice-red">${escH(r.error)}</div>`; return; }
  const d = r.data || {};
  document.getElementById('info-body').innerHTML =
    Object.entries(d).map(([k, v]) =>
      kv(k, typeof v === 'object' ? JSON.stringify(v) : String(v))
    ).join('');
  if (d.uptime !== undefined) document.getElementById('stat-uptime').textContent = fmtUptime(d.uptime);
  if (d.version) document.getElementById('stat-requests').textContent = d.version;
}

function fmtUptime(secs) {
  if (!secs) return '—';
  const h = Math.floor(secs/3600), m = Math.floor((secs%3600)/60);
  return `${h}h ${m}m`;
}

async function loadMetrics() {
  const r = await cmd('SYS.METRICS');
  if (!r.ok) { document.getElementById('metrics-view').textContent = r.error; return; }
  const d = r.data || r;
  document.getElementById('metrics-view').textContent = JSON.stringify(d, null, 2);
  if (d.total_users !== undefined) document.getElementById('stat-users').textContent = d.total_users.toLocaleString();
  if (d.requests_per_minute !== undefined) document.getElementById('stat-requests').textContent = d.requests_per_minute;
  if (d.db_latency_ms !== undefined) document.getElementById('stat-db-ms').textContent = d.db_latency_ms + 'ms';
}

async function loadDbStatus() {
  const r = await cmd('SYS.DB_STATUS', { include_tables: true });
  const d = r.data || {};
  const tables = d.tables || {};
  document.getElementById('db-status-body').innerHTML =
    kv('Backend', d.backend || '—') +
    kv('Connection', d.connection_ok ? 'Connected' : 'Error', d.connection_ok ? 'green' : 'red') +
    kv('Version', d.version || '—') +
    kv('Table Count', d.table_count || Object.keys(tables).length);

  const tc = document.getElementById('table-counts');
  tc.innerHTML = Object.entries(tables).sort((a,b) => b[1]-a[1]).map(([name, count]) =>
    `<div class="stat"><div class="v u-font-size-22px">${escH(Number(count).toLocaleString())}</div><div class="l">${escH(name)}</div></div>`
  ).join('') || '<div class="muted u-font-size-13px">No table data</div>';
}

async function loadBackups() {
  const r = await cmd('SYS.LIST_BACKUPS');
  const items = (r.data?.backups || r.data || []);
  if (!items.length) {
    document.getElementById('backups-list').innerHTML = '<div class="muted u-font-size-a09fa2">No backups yet</div>';
    return;
  }
  document.getElementById('backups-list').innerHTML = items.map(b => `
    <div class="row u-border-bottom-1px-solid-rgba-255-255-2-b6a6e7">
      <div class="u-flex-1">
        <div class="mono u-font-size-eb673e">${escH(b.name)}</div>
        <div class="muted u-font-size-11px">${b.created_at ? new Date(b.created_at).toLocaleString() : ''} ${b.notes ? '· ' + escH(b.notes) : ''}</div>
      </div>
      <span class="pill pill-blue">${escH(b.backend || 'db')}</span>
      <button class="btn-blue btn-sm" data-click="restoreBackup" data-args="${escH(JSON.stringify([b.name]))}">Restore</button>
      <button class="btn-danger btn-sm" data-click="deleteBackup" data-args="${escH(JSON.stringify([b.name]))}">Delete</button>
    </div>
  `).join('');
}

async function createBackup() {
  const name = document.getElementById('bk-name').value.trim();
  const notes = document.getElementById('bk-notes').value.trim();
  const params = {};
  if (name) params.name = name;
  if (notes) params.notes = notes;
  const r = await cmd('SYS.BACKUP', params);
  const el = document.getElementById('backup-result');
  if (r.ok) {
    el.innerHTML = `<div class="notice notice-green">Backup created: ${escH(r.data?.name || 'done')}</div>`;
    loadBackups();
    setTimeout(() => closeModal('backup-modal'), 1500);
  } else {
    el.innerHTML = `<div class="notice notice-red">${escH(r.error || 'Failed')}</div>`;
  }
}

async function restoreBackup(name) {
  if (!confirm(`Restore backup "${name}"? This will overwrite the current database.`)) return;
  const r = await cmd('SYS.RESTORE', { name, confirm: true });
  alert(r.ok ? 'Restore initiated.' : (r.error || 'Failed'));
}

async function deleteBackup(name) {
  if (!confirm(`Delete backup "${name}"?`)) return;
  const r = await cmd('SYS.DELETE_BACKUP', { name, confirm: true });
  if (r.ok) loadBackups();
  else alert(r.error || 'Failed');
}

async function rotateKey() {
  if (!document.getElementById('rotate-confirm').checked) {
    alert('Please check the confirmation checkbox.');
    return;
  }
  const reason = document.getElementById('rotate-reason').value.trim();
  const r = await cmd('SYS.ROTATE_SIGNING_KEY', { confirm: true, reason: reason || undefined });
  const el = document.getElementById('rotate-result');
  el.innerHTML = r.ok
    ? `<div class="notice notice-green">Key rotated. All sessions terminated.</div>`
    : `<div class="notice notice-red">${escH(r.error || 'Failed')}</div>`;
}

async function sendTestEmail() {
  const to = document.getElementById('email-to').value.trim();
  if (!to) { alert('Enter a recipient email.'); return; }
  const r = await cmd('SYS.TEST_EMAIL', {
    to,
    subject: document.getElementById('email-subject').value,
    body: document.getElementById('email-body').value
  });
  const el = document.getElementById('email-result');
  el.innerHTML = r.ok
    ? `<div class="notice notice-green">Email sent successfully.</div>`
    : `<div class="notice notice-red">${escH(r.error || 'Failed')}</div>`;
}

async function exportConfig() {
  const r = await cmd('SYS.EXPORT_CONFIG');
  const el = document.getElementById('export-result');
  if (r.ok) {
    const blob = new Blob([JSON.stringify(r.data, null, 2)], { type: 'application/json' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a'); a.href = url; a.download = 'bastionary-config.json'; a.click();
    el.innerHTML = '<div class="notice notice-green">Config downloaded.</div>';
  } else {
    el.innerHTML = `<div class="notice notice-red">${escH(r.error || 'Failed')}</div>`;
  }
}

async function seedDefaults() {
  const r = await cmd('SYS.SEED');
  const el = document.getElementById('seed-result');
  el.innerHTML = r.ok
    ? `<div class="notice notice-green">Seed complete.</div>`
    : `<div class="notice notice-red">${escH(r.error || 'Failed')}</div>`;
}

async function runMigration() {
  const target = document.getElementById('mig-target').value.trim() || 'head';
  const dry_run = document.getElementById('mig-dry').checked;
  const r = await cmd('SYS.DB_MIGRATE', { target, dry_run });
  const el = document.getElementById('migrate-result');
  el.style.display = 'block';
  el.textContent = JSON.stringify(r.data || r, null, 2);
}

async function loadCommands() {
  if (allCommands.length) { filterCommands(); return; }
  const r = await cmd('SYS.COMMANDS');
  allCommands = r.data?.commands || r.data || [];
  document.getElementById('cmd-count').textContent = allCommands.length + ' commands';
  filterCommands();
}

function filterCommands() {
  const q = document.getElementById('cmd-search').value.toLowerCase();
  const filtered = allCommands.filter(c =>
    (c.command || c.name || '').toLowerCase().includes(q) ||
    (c.description || '').toLowerCase().includes(q) ||
    (c.category || '').toLowerCase().includes(q)
  );
  const cats = {};
  filtered.forEach(c => {
    const cat = c.category || 'Other';
    if (!cats[cat]) cats[cat] = [];
    cats[cat].push(c);
  });
  document.getElementById('cmd-list').innerHTML = Object.entries(cats).sort().map(([cat, cmds]) => `
    <div class="u-margin-bottom-16px">
      <div class="u-font-size-fcfd14">${escH(cat)}</div>
      ${cmds.map(c => `
        <div class="row u-padding-8px-10px">
          <span class="mono u-font-size-7be361">${escH(c.command || c.name)}</span>
          <span class="muted u-font-size-12px">${escH(c.description || '')}</span>
        </div>
      `).join('')}
    </div>
  `).join('');
}

async function aggregateLogs() {
  const names = document.getElementById('log-names').value.trim();
  const lines = parseInt(document.getElementById('log-lines').value) || 100;
  const res = document.getElementById('log-result');
  const out = document.getElementById('log-out');
  if (!names) { res.innerHTML = '<span class="u-color-fca5a5">Service names required</span>'; return; }
  res.innerHTML = '<span class="u-color-rgba-255-255-255-0-4">Fetching logs…</span>';
  out.style.display = 'none';
  try {
    const nameList = names.split(',').map(s => s.trim()).filter(Boolean);
    const data = await cmd('LOG.AGGREGATE', { names: nameList, lines });
    const text = data.logs || data.output || JSON.stringify(data, null, 2);
    out.textContent = typeof text === 'string' ? text : JSON.stringify(text, null, 2);
    out.style.display = 'block';
    res.innerHTML = `<span class="u-color-86efac">✓ Fetched logs for ${escH(nameList.join(', '))}</span>`;
  } catch (e) { res.innerHTML = `<span class="u-color-fca5a5">${escH(e.message)}</span>`; }
}

async function applyTemplate() {
  const service = document.getElementById('tpl-service').value.trim();
  const template = document.getElementById('tpl-body').value.trim();
  const res = document.getElementById('tpl-result');
  if (!service || !template) { res.innerHTML = '<span class="u-color-fca5a5">Service name and template required</span>'; return; }
  res.innerHTML = '<span class="u-color-rgba-255-255-255-0-4">Applying…</span>';
  try {
    const data = await cmd('CONFIG.TEMPLATE', { service_name: service, template });
    res.innerHTML = '<span class="u-color-86efac">✓ Template applied.</span>';
  } catch (e) { res.innerHTML = `<span class="u-color-fca5a5">${escH(e.message)}</span>`; }
}

async function refreshAll() {
  loadHealth(); loadInfo(); loadMetrics();
}

refreshAll();

Actions.register({
  refreshAll, openModal, switchTab, loadInfo, loadHealth, loadMetrics, loadDbStatus,
  rotateKey, sendTestEmail, exportConfig, seedDefaults, aggregateLogs, applyTemplate,
  filterCommands, closeModal, createBackup, runMigration, restoreBackup, deleteBackup
});
