const API = '/api/v1/execute';
const TOKEN = sessionStorage.getItem('bastionary_token');
const STATE = { items: [], total: 0, page: 1, perPage: 50, filters: {} };

function $(id) { return document.getElementById(id); }
function esc(s) { return String(s ?? '').replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c])); }
function fmtTime(s) {
  if (!s) return '—';
  const d = new Date(s);
  const now = new Date();
  const sameDay = d.toDateString() === now.toDateString();
  return sameDay
    ? d.toLocaleTimeString(undefined, {hour:'2-digit', minute:'2-digit', second:'2-digit'})
    : d.toLocaleString(undefined, {month:'short', day:'numeric', hour:'2-digit', minute:'2-digit'});
}

async function exec(command, params = {}) {
  if (!TOKEN) throw new Error('Not signed in');
  const r = await fetch(API, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json', 'Authorization': 'Bearer ' + TOKEN },
    body: JSON.stringify({ command, params }),
  });
  const body = await r.json();
  if (!body.ok) throw new Error(body.error?.message || body.detail || 'Command failed');
  return body.data;
}

async function loadCommandList() {
  try {
    const r = await fetch('/api/v1/commands', { headers: TOKEN ? { 'Authorization': 'Bearer ' + TOKEN } : {} });
    const body = await r.json();
    const cmds = (body.commands || body.data || body || []).map(c =>
      typeof c === 'string' ? c : (c.code || c.name || c.command || '')
    ).filter(Boolean).sort();
    const sel = $('f-command');
    sel.innerHTML = '<option value="">All commands</option>' +
      cmds.map(c => `<option value="${esc(c)}">${esc(c)}</option>`).join('');
  } catch {}
}

function renderRows() {
  const items = STATE.items;
  const errors = items.filter(i => i.result === 'error').length;
  const successes = items.length - errors;
  $('stat-total').textContent = STATE.total.toLocaleString();
  $('stat-success').textContent = items.length ? Math.round((successes / items.length) * 100) + '%' : '—';
  $('stat-errors').textContent = errors;
  $('stat-users').textContent = new Set(items.map(i => i.user_id).filter(Boolean)).size;

  if (items.length === 0) {
    $('empty').classList.remove('hide');
    $('table-wrap').classList.add('hide');
    return;
  }
  $('empty').classList.add('hide');
  $('table-wrap').classList.remove('hide');

  $('audit-body').innerHTML = items.map(i => {
    const resultPill = i.result === 'success'
      ? '<span class="pill pill-green">ok</span>'
      : `<span class="pill pill-red">error</span>`;
    const actor = i.user_id
      ? `<span class="mono text-xs">${esc(i.user_id.slice(0,8))}…</span>`
      : '<span class="muted text-xs">anon</span>';
    return `
      <tr>
        <td class="mono text-xs" style="white-space:nowrap">${fmtTime(i.created_at)}</td>
        <td>${actor}</td>
        <td class="mono" style="color:#ddd6fe">${esc(i.command || '—')}</td>
        <td>${resultPill}</td>
        <td class="mono text-xs muted">${esc(i.ip_address || '—')}</td>
        <td class="err-cell" title="${esc(i.error_message || '')}">${esc(i.error_message || '')}</td>
      </tr>
    `;
  }).join('');
}

function renderPager() {
  const totalPages = Math.max(1, Math.ceil(STATE.total / STATE.perPage));
  const start = STATE.total === 0 ? 0 : (STATE.page - 1) * STATE.perPage + 1;
  const end = Math.min(STATE.page * STATE.perPage, STATE.total);
  $('pager-info').textContent = `${start}–${end} of ${STATE.total.toLocaleString()} events`;

  const controls = $('pager-controls');
  const btn = (label, page, disabled = false, active = false) =>
    `<button class="page-btn${active ? ' active' : ''}" data-page="${page}" ${disabled ? 'disabled' : ''}>${label}</button>`;

  let html = btn('‹ Prev', STATE.page - 1, STATE.page <= 1);
  const windowSize = 5;
  let first = Math.max(1, STATE.page - Math.floor(windowSize / 2));
  let last = Math.min(totalPages, first + windowSize - 1);
  first = Math.max(1, last - windowSize + 1);
  if (first > 1) html += btn('1', 1) + (first > 2 ? '<span class="muted px-1">…</span>' : '');
  for (let p = first; p <= last; p++) html += btn(String(p), p, false, p === STATE.page);
  if (last < totalPages) html += (last < totalPages - 1 ? '<span class="muted px-1">…</span>' : '') + btn(String(totalPages), totalPages);
  html += btn('Next ›', STATE.page + 1, STATE.page >= totalPages);
  controls.innerHTML = html;

  controls.querySelectorAll('[data-page]').forEach(el => {
    el.onclick = () => {
      const p = parseInt(el.dataset.page, 10);
      if (p >= 1 && p <= totalPages && p !== STATE.page) {
        STATE.page = p;
        load();
      }
    };
  });
}

async function load() {
  const params = { page: STATE.page, per_page: STATE.perPage, ...STATE.filters };
  try {
    const d = await exec('AUDIT.LIST', params);
    STATE.items = d.items || [];
    STATE.total = d.total || 0;
    renderRows();
    renderPager();
  } catch (e) {
    $('auth-warn').innerHTML = `<div class="alert alert-err">${esc(e.message)}</div>`;
  }
}

function readFilters() {
  const f = {};
  const cmd = $('f-command').value;
  const res = $('f-result').value;
  const usr = $('f-user').value.trim();
  if (cmd) f.command = cmd;
  if (res) f.result = res;
  if (usr) f.user_id = usr;
  STATE.filters = f;
  STATE.perPage = parseInt($('f-per').value, 10) || 50;
  STATE.page = 1;
}

function wireUI() {
  $('btn-apply').onclick = () => { readFilters(); load(); };
  $('btn-refresh').onclick = () => load();
  $('f-per').onchange = () => { readFilters(); load(); };

  $('btn-export-json').onclick = async () => {
    try {
      const d = await exec('AUDIT.EXPORT', { format: 'json' });
      const blob = new Blob([typeof d.data === 'string' ? d.data : JSON.stringify(d.data, null, 2)], { type: 'application/json' });
      const url = URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url; a.download = `bastionary-audit-${new Date().toISOString().slice(0,10)}.json`;
      a.click(); URL.revokeObjectURL(url);
    } catch (e) { alert('Export failed: ' + e.message); }
  };

  $('btn-export-csv').onclick = async () => {
    try {
      const d = await exec('AUDIT.EXPORT', { format: 'csv' });
      const blob = new Blob([typeof d.data === 'string' ? d.data : ''], { type: 'text/csv' });
      const url = URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url; a.download = `bastionary-audit-${new Date().toISOString().slice(0,10)}.csv`;
      a.click(); URL.revokeObjectURL(url);
    } catch (e) { alert('Export failed: ' + e.message); }
  };
}

async function main() {
  if (!TOKEN) {
    $('auth-warn').innerHTML = `<div class="alert alert-err">You're not signed in. <a href="/login" class="underline">Sign in</a> to view the audit log.</div>`;
    return;
  }
  wireUI();
  await loadCommandList();
  await load();
}

main();
