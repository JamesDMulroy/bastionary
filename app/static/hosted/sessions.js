const API = window.location.origin;
function token() {
  return sessionStorage.getItem('bastionary_token');
}
async function cmd(command, params = {}) {
  const t = token();
  if (!t) throw new Error('Not signed in');
  const r = await bxFetch(`${API}/api/v1/execute`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json', 'Authorization': `Bearer ${t}` },
    body: JSON.stringify({ command, params }),
  });
  const d = await bxJson(r);
  if (!r.ok || d.ok === false) throw new Error((d.error && d.error.message) || d.detail || 'API error');
  return d.data || d;
}

async function loadSessions() {
  const list = document.getElementById('session-list');
  const includeRevoked = document.getElementById('include-revoked').checked;
  list.innerHTML = '<div class="text-white/60 text-sm">Loading…</div>';
  try {
    const data = await cmd('SESSION.LIST', { include_revoked: includeRevoked });
    const sessions = data.sessions || data.items || (Array.isArray(data) ? data : []);
    if (!sessions.length) {
      list.innerHTML = '<div class="text-white/60 text-sm">No sessions found.</div>';
      return;
    }
    list.innerHTML = sessions.map(s => {
      const revoked = s.revoked || s.status === 'revoked';
      const created = s.created_at ? new Date(s.created_at).toLocaleString() : '—';
      const expires = s.expires_at ? new Date(s.expires_at).toLocaleString() : '—';
      return `
        <div class="glass rounded-xl p-4 flex items-center justify-between gap-4 flex-wrap mb-2">
          <div class="space-y-1">
            <div class="flex items-center gap-2">
              <span class="pill ${revoked ? 'pill-revoked' : 'pill-active'}">${revoked ? 'Revoked' : 'Active'}</span>
              <span class="mono text-white/70">${escH(s.session_id || s.id || '—')}</span>
            </div>
            <div class="text-xs text-white/60">
              ${s.user_id ? 'User: ' + escH(s.user_id) + ' · ' : ''}
              Created: ${created}
              ${s.ip ? ' · IP: ' + escH(s.ip) : ''}
              ${s.user_agent ? ' · UA: ' + escH(String(s.user_agent).substring(0,40)) + '…' : ''}
            </div>
          </div>
          ${!revoked ? `<button class="btn btn-danger text-xs py-1.5" data-click="quickRevoke" data-args="${escH(JSON.stringify([s.session_id || s.id]))}">Revoke</button>` : ''}
        </div>`;
    }).join('');
  } catch (e) {
    list.innerHTML = `<div class="text-red-300 text-sm">${escH(e.message)}</div>`;
  }
}

async function quickRevoke(id) {
  if (!confirm(`Revoke session ${id}?`)) return;
  try {
    await cmd('SESSION.REVOKE', { session_id: id });
    loadSessions();
  } catch (e) { alert(e.message); }
}

async function revokeSession() {
  const id = document.getElementById('revoke-id').value.trim();
  const msg = document.getElementById('revoke-msg');
  if (!id) { msg.innerHTML = '<span class="text-red-300">Session ID required</span>'; return; }
  if (!confirm('Revoke this session? It will be signed out.')) return;
  msg.innerHTML = '<span class="text-white/60">Revoking…</span>';
  try {
    await cmd('SESSION.REVOKE', { session_id: id });
    msg.innerHTML = '<span class="text-green-300">✓ Session revoked.</span>';
    document.getElementById('revoke-id').value = '';
    loadSessions();
  } catch (e) { msg.innerHTML = `<span class="text-red-300">✗ ${escH(e.message)}</span>`; }
}

async function revokeAll() {
  const exceptId = document.getElementById('except-id').value.trim();
  const msg = document.getElementById('revoke-all-msg');
  const confirmMsg = exceptId
    ? `Revoke ALL sessions except ${exceptId}?`
    : 'Revoke ALL active sessions? This will log out every user.';
  if (!confirm(confirmMsg)) return;
  msg.innerHTML = '<span class="text-white/60">Revoking all sessions…</span>';
  try {
    const params = {};
    if (exceptId) params.except_session_id = exceptId;
    await cmd('SESSION.REVOKE_ALL', params);
    msg.innerHTML = '<span class="text-green-300">✓ All sessions revoked.</span>';
    loadSessions();
  } catch (e) { msg.innerHTML = `<span class="text-red-300">✗ ${escH(e.message)}</span>`; }
}

async function getLimit() {
  const userId = document.getElementById('limit-user').value.trim();
  const result = document.getElementById('limit-result');
  if (!userId) { result.innerHTML = '<span class="text-red-300">User ID required</span>'; return; }
  result.innerHTML = '<span class="text-white/60">Loading…</span>';
  try {
    const data = await cmd('SESSION.LIMIT.GET', { user_id: userId });
    const limit = data.max_sessions ?? data.limit ?? data;
    result.innerHTML = `<span class="text-white/70">Max sessions: <strong class="text-purple-300">${escH(limit)}</strong></span>`;
  } catch (e) { result.innerHTML = `<span class="text-red-300">${escH(e.message)}</span>`; }
}

async function setLimit() {
  const plan = document.getElementById('limit-plan').value.trim();
  const max = parseInt(document.getElementById('limit-max').value);
  const msg = document.getElementById('set-limit-msg');
  if (!plan || !max) { msg.innerHTML = '<span class="text-red-300">Plan and max sessions required</span>'; return; }
  msg.innerHTML = '<span class="text-white/60">Setting…</span>';
  try {
    await cmd('SESSION.LIMIT.SET', { plan, max_sessions: max });
    msg.innerHTML = `<span class="text-green-300">✓ Session limit for "${escH(plan)}" set to ${escH(max)}.</span>`;
  } catch (e) { msg.innerHTML = `<span class="text-red-300">✗ ${escH(e.message)}</span>`; }
}

const t = token();
if (t) {
  try {
    const payload = JSON.parse(atob(t.split('.')[1]));
    const el = document.getElementById('nav-user');
    if (el) el.textContent = payload.sub || payload.email || '';
  } catch {}
  loadSessions();
}

Actions.register({ loadSessions, quickRevoke, revokeSession, revokeAll, getLimit, setLimit });
