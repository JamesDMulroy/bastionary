const API = '/api/v1/execute';
const TOKEN = sessionStorage.getItem('bastionary_token');
const STATE = { users: [], total: 0, page: 1, perPage: 50, query: '', selected: null, roles: [] };
let searchTimeout = null;

function $(id) { return document.getElementById(id); }
function esc(s) { return String(s ?? '').replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c])); }
function fmtDate(s) {
  if (!s) return '—';
  const d = new Date(s);
  return d.toLocaleDateString(undefined, {month:'short', day:'numeric', year:'numeric'});
}
function initials(name) {
  const parts = String(name || '?').trim().split(/\s+/).filter(Boolean);
  if (parts.length >= 2) return (parts[0][0] + parts[1][0]).toUpperCase();
  return (parts[0] || '?').slice(0, 2).toUpperCase();
}
function avatarIndex(id) {
  return (id || '').charCodeAt(0) % 5 || 0;
}
function avatarColor(id) {
  const colors = ['#e8702a,#f4a56a','#ec4899,#e8702a','#f4a56a,#22c55e','#f59e0b,#ef4444','#e8702a,#ec4899'];
  const i = (id || '').charCodeAt(0) % colors.length;
  return colors[i];
}

async function exec(command, params = {}) {
  if (!TOKEN) throw new Error('Not signed in');
  const r = await bxFetch(API, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json', 'Authorization': 'Bearer ' + TOKEN },
    body: JSON.stringify({ command, params }),
  });
  const body = await bxJson(r);
  if (!body.ok) throw new Error(body.error?.message || body.detail || 'Command failed');
  return body.data;
}

function showAlert(id, kind, msg) {
  const el = $(id);
  el.innerHTML = `<div class="alert alert-${kind}">${esc(msg)}</div>`;
  if (kind === 'ok') setTimeout(() => { el.innerHTML = ''; }, 3000);
}

function renderUsers() {
  const users = STATE.users;
  if (users.length === 0) {
    $('table-empty').classList.remove('hide');
    $('table-wrap').classList.add('hide');
    return;
  }
  $('table-empty').classList.add('hide');
  $('table-wrap').classList.remove('hide');

  $('users-body').innerHTML = users.map(u => {
    const name = u.display_name || u.username || u.email || '?';
    const statusPill = u.is_active
      ? '<span class="pill pill-green">active</span>'
      : '<span class="pill pill-red">inactive</span>';
    const superPill = u.is_superadmin ? '<span class="pill pill-red ml-1">superadmin</span>' : '';
    const selected = STATE.selected?.id === u.id;
    return `
      <tr data-uid="${esc(u.id)}" class="${selected ? 'selected' : ''}">
        <td>
          <div class="flex items-center gap-2">
            <div class="avatar u-avatar-sm u-user-avatar-${avatarIndex(u.id)}">${esc(initials(name))}</div>
            <div class="font-semibold text-sm">${esc(name)}</div>
          </div>
        </td>
        <td class="mono text-xs u-color-rgba-255-255-255-0-75">${esc(u.email || '—')}</td>
        <td>${statusPill}${superPill}</td>
        <td>${u.mfa_enabled ? '<span class="pill pill-purple">on</span>' : '<span class="pill pill-gray">off</span>'}</td>
        <td class="muted text-xs">${fmtDate(u.created_at)}</td>
        <td>
          <button class="btn-ghost btn-sm" data-view="${esc(u.id)}">Details</button>
        </td>
      </tr>
    `;
  }).join('');

  document.querySelectorAll('[data-uid]').forEach(row => {
    row.onclick = (e) => {
      if (!e.target.dataset.view) return;
      const u = STATE.users.find(x => x.id === e.target.dataset.view);
      if (u) openDetail(u);
    };
  });
  document.querySelectorAll('[data-view]').forEach(btn => {
    btn.onclick = (e) => {
      e.stopPropagation();
      const u = STATE.users.find(x => x.id === btn.dataset.view);
      if (u) openDetail(u);
    };
  });
}

function renderPager() {
  const totalPages = Math.max(1, Math.ceil(STATE.total / STATE.perPage));
  const start = STATE.total === 0 ? 0 : (STATE.page - 1) * STATE.perPage + 1;
  const end = Math.min(STATE.page * STATE.perPage, STATE.total);
  $('pager-info').textContent = `${start}–${end} of ${STATE.total.toLocaleString()} users`;

  const controls = $('pager-controls');
  let html = `<button class="page-btn" ${STATE.page <= 1 ? 'disabled' : ''} data-goto="${STATE.page - 1}">‹ Prev</button>`;
  const first = Math.max(1, STATE.page - 2);
  const last = Math.min(totalPages, first + 4);
  for (let p = first; p <= last; p++) {
    html += `<button class="page-btn${p === STATE.page ? ' active' : ''}" data-goto="${p}">${p}</button>`;
  }
  html += `<button class="page-btn" ${STATE.page >= totalPages ? 'disabled' : ''} data-goto="${STATE.page + 1}">Next ›</button>`;
  controls.innerHTML = html;
  controls.querySelectorAll('[data-goto]').forEach(btn => {
    btn.onclick = () => {
      const p = parseInt(btn.dataset.goto, 10);
      if (p >= 1 && p <= totalPages && p !== STATE.page) { STATE.page = p; load(); }
    };
  });
}

async function load() {
  try {
    let d;
    if (STATE.query.length > 0) {
      d = await exec('USER.SEARCH', { query: STATE.query, page: STATE.page, per_page: STATE.perPage });
    } else {
      d = await exec('USER.LIST', { page: STATE.page, per_page: STATE.perPage });
    }
    STATE.users = d.items || [];
    STATE.total = d.total || 0;

    // Update stats from first page only
    if (STATE.page === 1 && !STATE.query) {
      $('stat-total').textContent = d.total || 0;
      $('stat-verified').textContent = STATE.users.filter(u => u.email_verified).length;
      $('stat-mfa').textContent = STATE.users.filter(u => u.mfa_enabled).length;
      $('stat-admin').textContent = STATE.users.filter(u => u.is_superadmin).length;
    }

    renderUsers();
    renderPager();
  } catch (e) {
    $('auth-warn').innerHTML = `<div class="alert alert-err">${esc(e.message)}</div>`;
  }
}

async function loadRoles() {
  try {
    const d = await exec('ROLE.LIST', {});
    STATE.roles = d.items || [];
    const sel = $('dp-role-sel');
    sel.innerHTML = '<option value="">Assign role…</option>' +
      STATE.roles.map(r => `<option value="${esc(r.id)}">${esc(r.name)}</option>`).join('');
  } catch (e) {}
}

async function openDetail(user) {
  STATE.selected = user;
  renderUsers();
  const col = avatarColor(user.id);
  const name = user.display_name || user.username || user.email || '?';
  $('dp-avatar').textContent = initials(name);
  $('dp-avatar').style.background = `linear-gradient(135deg,${col})`;
  $('dp-name').textContent = name;
  $('dp-id').textContent = user.id;
  $('dp-email').textContent = user.email || '—';
  $('dp-username').textContent = user.username || '—';
  $('dp-superadmin').innerHTML = user.is_superadmin ? '<span class="pill pill-red">yes</span>' : '<span class="pill pill-gray">no</span>';
  $('dp-verified').innerHTML = user.email_verified ? '<span class="pill pill-green">yes</span>' : '<span class="pill pill-amber">no</span>';
  $('dp-mfa').innerHTML = user.mfa_enabled ? '<span class="pill pill-purple">enabled</span>' : '<span class="pill pill-gray">off</span>';
  $('dp-active').innerHTML = user.is_active ? '<span class="pill pill-green">active</span>' : '<span class="pill pill-red">inactive</span>';
  $('dp-joined').textContent = fmtDate(user.created_at);
  $('dp-set-active').textContent = user.is_active ? 'Disable account' : 'Enable account';

  // Load roles
  try {
    const pd = await exec('PERM.USER_PERMS', { user_id: user.id });
    const roles = pd.roles || [];
    $('dp-roles').innerHTML = roles.map(r => `<span class="pill pill-purple">${esc(r.name || r)}</span>`).join('');
    $('dp-roles-empty').classList.toggle('hide', roles.length > 0);
  } catch (e) { $('dp-roles-empty').textContent = 'Could not load roles.'; }

  // Load metadata
  try {
    const md = await exec('USER.GET_METADATA', { user_id: user.id });
    const meta = md.metadata || md;
    $('dp-meta').textContent = Object.keys(meta).length ? JSON.stringify(meta, null, 2) : '(no metadata)';
  } catch (e) { $('dp-meta').textContent = '—'; }

  $('dp-role-alert').innerHTML = '';
  $('dp-meta-alert').innerHTML = '';
  $('dp-action-alert').innerHTML = '';

  $('detail-panel').classList.add('open');
  $('detail-overlay').classList.add('open');
}

function closeDetail() {
  STATE.selected = null;
  $('detail-panel').classList.remove('open');
  $('detail-overlay').classList.remove('open');
  renderUsers();
}

$('dp-close').onclick = closeDetail;
$('detail-overlay').onclick = closeDetail;

$('dp-assign-btn').onclick = async () => {
  const rid = $('dp-role-sel').value;
  if (!rid || !STATE.selected) return;
  try {
    await exec('PERM.ASSIGN_ROLE', { user_id: STATE.selected.id, role_id: rid });
    showAlert('dp-role-alert', 'ok', 'Role assigned.');
    // Refresh roles
    const pd = await exec('PERM.USER_PERMS', { user_id: STATE.selected.id });
    const roles = pd.roles || [];
    $('dp-roles').innerHTML = roles.map(r => `<span class="pill pill-purple">${esc(r.name || r)}</span>`).join('');
    $('dp-roles-empty').classList.toggle('hide', roles.length > 0);
  } catch (e) { showAlert('dp-role-alert', 'err', e.message); }
};

$('dp-meta-set').onclick = async () => {
  const key = $('dp-meta-key').value.trim();
  const val = $('dp-meta-val').value.trim();
  if (!key || !STATE.selected) return;
  try {
    await exec('USER.SET_METADATA', { user_id: STATE.selected.id, key, value: val });
    showAlert('dp-meta-alert', 'ok', 'Metadata set.');
    const md = await exec('USER.GET_METADATA', { user_id: STATE.selected.id });
    const meta = md.metadata || md;
    $('dp-meta').textContent = Object.keys(meta).length ? JSON.stringify(meta, null, 2) : '(no metadata)';
    $('dp-meta-key').value = ''; $('dp-meta-val').value = '';
  } catch (e) { showAlert('dp-meta-alert', 'err', e.message); }
};

$('dp-impersonate').onclick = async () => {
  if (!STATE.selected) return;
  if (!confirm('Impersonate ' + (STATE.selected.email || STATE.selected.id) + '?')) return;
  try {
    const d = await exec('USER.IMPERSONATE', { target_user_id: STATE.selected.id });
    const tok = d.access_token || d.token;
    if (tok) {
      sessionStorage.setItem('bastionary_token', tok);
      alert('Impersonation active. Token set in session storage. Navigate to any page to act as this user. Sign out and back in to end.');
    }
  } catch (e) { showAlert('dp-action-alert', 'err', e.message); }
};

$('dp-set-active').onclick = async () => {
  if (!STATE.selected) return;
  const who = STATE.selected.email || STATE.selected.id;
  const active = !STATE.selected.is_active;
  if (!confirm((active ? 'Enable ' : 'Disable ') + who + '?' + (active ? '' : ' They are signed out everywhere and cannot sign in until enabled again.'))) return;
  try {
    const u = await exec('USER.SET_ACTIVE', { user_id: STATE.selected.id, active });
    await load();
    await openDetail(u);
  } catch (e) { showAlert('dp-action-alert', 'err', e.message); }
};

$('dp-delete').onclick = async () => {
  if (!STATE.selected) return;
  if (!confirm('Permanently delete ' + (STATE.selected.email || STATE.selected.id) + '? This cannot be undone.')) return;
  try {
    await exec('USER.DELETE', { user_id: STATE.selected.id });
    closeDetail();
    await load();
  } catch (e) { showAlert('dp-action-alert', 'err', e.message); }
};

$('search-input').addEventListener('input', () => {
  clearTimeout(searchTimeout);
  STATE.page = 1;
  searchTimeout = setTimeout(() => { STATE.query = $('search-input').value.trim(); load(); }, 300);
});
$('per-page').onchange = () => { STATE.perPage = parseInt($('per-page').value, 10); STATE.page = 1; load(); };

async function main() {
  if (!TOKEN) {
    $('auth-warn').innerHTML = `<div class="alert alert-err">Not signed in. <a href="/login" class="underline">Sign in</a> to manage users.</div>`;
    return;
  }
  await Promise.all([load(), loadRoles()]);
}
main();
