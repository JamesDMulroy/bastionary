const API = window.location.origin;
let TOKEN = sessionStorage.getItem('bastionary_token') || '';

async function bastionaryLogout(e) {
  if (e) e.preventDefault();
  if (TOKEN) {
    try { await fetch(`${API}/api/auth/logout`, { method: 'POST', headers: { Authorization: 'Bearer ' + TOKEN } }); } catch(err) {}
  }
  localStorage.removeItem('bastionary_token');
  sessionStorage.removeItem('bastionary_token');
  window.location.href = '/login';
}

let state = {
  users: [],
  sessions: [],
  audit: [],
  flows: [],
  stats: null,
};

async function exec(command, params = {}) {
  if (!TOKEN) throw new Error("Not signed in. Go to /login first.");
  const r = await fetch(`${API}/api/v1/execute`, {
    method: "POST",
    headers: { "Content-Type": "application/json", Authorization: `Bearer ${TOKEN}` },
    body: JSON.stringify({ command, params }),
  });
  const data = await r.json();
  if (!r.ok || data.ok === false) {
    const msg = (data.error && (data.error.message || data.error)) || data.detail || "Command failed";
    throw new Error(typeof msg === 'string' ? msg : JSON.stringify(msg));
  }
  return data.data || data;
}

function esc(s) { return String(s == null ? '' : s).replace(/[&<>"']/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c])); }

function authWarn(msg) {
  document.getElementById('auth-warn').innerHTML = `<div class="alert alert-error">${esc(msg)} — <a href="/login" style="color:#f4a56a">sign in</a></div>`;
}

function avatarClass(id) {
  if (!id) return 'rand-1';
  const n = (id.charCodeAt(0) + id.charCodeAt(id.length - 1)) % 4 + 1;
  return 'rand-' + n;
}
function initials(u) {
  const name = u.display_name || u.username || u.email || '?';
  const parts = name.trim().split(/\s+/).filter(Boolean);
  if (parts.length >= 2) return (parts[0][0] + parts[1][0]).toUpperCase();
  return (parts[0] || '?').slice(0, 2).toUpperCase();
}

function relTime(iso) {
  if (!iso) return '';
  const d = new Date(iso);
  const diff = (Date.now() - d.getTime()) / 1000;
  if (diff < 60)      return Math.max(0, Math.floor(diff)) + 's ago';
  if (diff < 3600)    return Math.floor(diff / 60) + 'm ago';
  if (diff < 86400)   return Math.floor(diff / 3600) + 'h ago';
  if (diff < 86400*7) return Math.floor(diff / 86400) + 'd ago';
  return d.toISOString().slice(0, 10);
}

// ────────────────────────────────────────────────────────────────────────
// Rendering
// ────────────────────────────────────────────────────────────────────────
function renderStats(s) {
  if (!s) return;
  document.getElementById('s-users').textContent    = s.total_users ?? '—';
  document.getElementById('s-sessions').textContent = s.active_sessions ?? '—';
  document.getElementById('s-new').textContent      = s.new_users_30d ?? '—';
  document.getElementById('s-errors').textContent   = s.error_events_30d ?? '—';
  document.getElementById('s-licenses').textContent = s.active_licenses ?? '—';
}

function renderHealthDashboard(d) {
  if (!d) return;
  const el = document.getElementById('health-panel');
  if (!el) return;
  const services = d.services || d.checks || [];
  const allOk = services.every(s => (s.status || s.health) === 'ok' || (s.status || s.health) === 'healthy');
  el.style.display = 'block';
  el.innerHTML = `
    <div style="display:flex;align-items:center;gap:10px;margin-bottom:12px">
      <span style="width:10px;height:10px;border-radius:50%;background:${allOk ? '#22c55e' : '#ef4444'};display:inline-block"></span>
      <span style="font-weight:600;font-size:13px">Health: ${allOk ? 'All Systems Go' : 'Issues Detected'}</span>
    </div>
    ${services.length ? services.map(s => `
      <div style="display:flex;justify-content:space-between;font-size:12px;padding:4px 0;border-bottom:1px solid rgba(255,255,255,0.05)">
        <span style="color:rgba(255,255,255,0.7)">${esc(s.name || s.service || '—')}</span>
        <span style="color:${(s.status||s.health) === 'ok'||(s.status||s.health) === 'healthy' ? '#86efac' : '#fca5a5'}">${esc(s.status || s.health || '—')}</span>
      </div>`).join('') : '<div style="font-size:12px;color:rgba(255,255,255,0.4)">' + esc(JSON.stringify(d).substring(0,200)) + '</div>'}
  `;
}

function renderUsers() {
  const body = document.getElementById('users-body');
  const sub = document.getElementById('users-sub');
  const q = (document.getElementById('users-search').value || '').trim().toLowerCase();
  let users = state.users;
  if (q) {
    users = users.filter(u =>
      (u.email || '').toLowerCase().includes(q) ||
      (u.username || '').toLowerCase().includes(q) ||
      (u.display_name || '').toLowerCase().includes(q)
    );
  }
  sub.textContent = `${users.length} / ${state.users.length}`;

  if (!users.length) {
    body.innerHTML = '<div class="empty">No users match</div>';
    return;
  }

  body.innerHTML = `
    <table class="tbl">
      <thead><tr>
        <th>User</th><th>Role</th><th>Status</th><th>MFA</th><th>Joined</th>
      </tr></thead>
      <tbody>
        ${users.map(u => `
          <tr>
            <td>
              <div class="user-cell">
                <div class="avatar ${avatarClass(u.id)}">${esc(initials(u))}</div>
                <div class="user-meta">
                  <div class="user-name">${esc(u.display_name || u.username || '—')}</div>
                  <div class="user-email">${esc(u.email || '')}</div>
                </div>
              </div>
            </td>
            <td>${u.is_superadmin ? '<span class="pill pill-admin">admin</span>' : '<span class="muted">user</span>'}</td>
            <td>${u.is_active ? '<span class="pill pill-active">active</span>' : '<span class="pill pill-inactive">disabled</span>'}</td>
            <td>${u.mfa_enabled ? '<span class="pill pill-mfa">on</span>' : '<span class="pill pill-nomfa">off</span>'}</td>
            <td><span class="muted">${esc(relTime(u.created_at))}</span></td>
          </tr>
        `).join('')}
      </tbody>
    </table>
  `;
}

function renderSessions() {
  const body = document.getElementById('sessions-body');
  const list = (state.sessions || []).filter(s => !s.revoked && !s.is_expired);
  if (!list.length) {
    body.innerHTML = '<div class="empty">No active sessions</div>';
    return;
  }
  body.innerHTML = `
    <table class="tbl">
      <thead><tr><th>IP</th><th>Started</th><th>Expires</th><th></th></tr></thead>
      <tbody>
        ${list.map(s => `
          <tr>
            <td><span class="muted">${esc(s.ip_address || '—')}</span></td>
            <td>${esc(relTime(s.created_at))}</td>
            <td><span class="muted">${esc(relTime(s.expires_at))}</span></td>
            <td style="text-align:right"><button class="btn-danger" data-click="revokeSession" data-args="${escH(JSON.stringify([s.id]))}">Revoke</button></td>
          </tr>
        `).join('')}
      </tbody>
    </table>
  `;
}

function renderFlows() {
  const body = document.getElementById('flows-body');
  const sub = document.getElementById('flows-sub');
  const list = state.flows || [];
  sub.textContent = `${list.length} defined`;
  if (!list.length) {
    body.innerHTML = '<div class="empty">No flows defined — <a href="/flows" style="color:#f4a56a">create one</a></div>';
    return;
  }
  body.innerHTML = list.map(f => `
    <div class="flow-card">
      <div class="flow-card-main">
        <span class="status-dot ${f.enabled ? 'status-on' : 'status-off'}"></span>
        <span class="flow-name">${esc(f.name)}</span>
        <span class="trigger-pill">${esc(f.trigger)}</span>
        <span class="muted">v${escH(f.version)}</span>
      </div>
      <button class="btn-ghost" data-click="openFlows">Edit</button>
    </div>
  `).join('');
}

function renderAudit() {
  const body = document.getElementById('audit-body');
  const sub = document.getElementById('audit-sub');
  const list = state.audit || [];
  sub.textContent = `last ${list.length}`;
  if (!list.length) {
    body.innerHTML = '<div class="empty">No audit events yet</div>';
    return;
  }
  body.innerHTML = list.slice(0, 15).map(a => `
    <div class="audit-item">
      <div class="audit-dot ${a.result === 'success' ? 'ok' : 'err'}"></div>
      <div class="audit-body">
        <span class="audit-cmd">${esc(a.command || '?')}</span>
        ${a.result !== 'success' ? `<span class="muted"> · ${esc(a.error_message || a.result || 'error')}</span>` : ''}
        <div class="audit-meta">${esc(relTime(a.created_at))} · ${esc(a.ip_address || '—')}</div>
      </div>
    </div>
  `).join('');
}

// ────────────────────────────────────────────────────────────────────────
// Data loading
// ────────────────────────────────────────────────────────────────────────
async function loadAll() {
  if (!TOKEN) { authWarn("You need to sign in first"); return; }

  // All loads run in parallel; each one updates its own panel on arrival.
  const tasks = [
    exec("ADMIN.GET_DASHBOARD_STATS").then(d => { state.stats = d; renderStats(d); }),
    exec("HEALTH.DASHBOARD").then(d => { renderHealthDashboard(d); }).catch(() => {}),
    exec("USER.LIST",    { page: 1, page_size: 50 }).then(d => { state.users    = d.items    || d.users    || []; renderUsers(); }),
    exec("SESSION.LIST", {}).then(d => { state.sessions = d.sessions || d.items || []; renderSessions(); }),
    exec("FLOW.LIST",    {}).then(d => { state.flows    = d.flows    || d.items    || []; renderFlows(); }),
    exec("AUDIT.LIST",   { page: 1, page_size: 20 }).then(d => { state.audit    = d.items    || d.logs     || []; renderAudit(); }),
  ];
  const results = await Promise.allSettled(tasks);
  const failed = results.filter(r => r.status === 'rejected');
  if (failed.length) {
    const msg = failed.map(f => f.reason && f.reason.message || 'error').join(' · ');
    document.getElementById('auth-warn').innerHTML = `<div class="alert alert-error">${esc(failed.length)} panel(s) failed: ${esc(msg)}</div>`;
  } else {
    document.getElementById('auth-warn').innerHTML = '';
  }
}

async function revokeSession(id) {
  try {
    await exec("SESSION.REVOKE", { session_id: id });
    await loadAll();
  } catch (e) {
    alert("Revoke failed: " + e.message);
  }
}

async function revokeAllSessions() {
  if (!confirm("Revoke ALL your active sessions? You will need to sign back in.")) return;
  try {
    await exec("SESSION.REVOKE_ALL", {});
    // the current session may now be invalid
    sessionStorage.removeItem('bastionary_token');
    window.location = '/login';
  } catch (e) {
    alert("Revoke failed: " + e.message);
  }
}

// ────────────────────────────────────────────────────────────────────────
function toggleAdminNav() {
  document.querySelector('nav').classList.toggle('open');
}

function openFlows() {
  window.location = '/flows';
}

Actions.register({
  bastionaryLogout,
  renderUsers,
  loadAll,
  openFlows,
  revokeSession,
  revokeAllSessions,
  toggleAdminNav,
});

// Boot
// ────────────────────────────────────────────────────────────────────────
if (!TOKEN) {
  authWarn("You need to sign in first");
} else {
  loadAll();
  // Auto-refresh stats + audit every 30s without blocking UI.
  setInterval(() => {
    exec("ADMIN.GET_DASHBOARD_STATS").then(d => { state.stats = d; renderStats(d); }).catch(() => {});
    exec("AUDIT.LIST", { page: 1, page_size: 20 }).then(d => { state.audit = d.items || []; renderAudit(); }).catch(() => {});
  }, 30000);
}
