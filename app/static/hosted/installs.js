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

function closeModal() { document.getElementById('modal-add').classList.remove('open'); }
function closeCfg() { document.getElementById('modal-cfg').classList.remove('open'); }

function fmtDate(d) {
  if (!d) return '—';
  return new Date(d).toLocaleDateString('en-US', { month: 'short', day: 'numeric', year: 'numeric' });
}

let _lastTeam = '';

async function loadInstalls() {
  const team = document.getElementById('f-team').value.trim();
  const list = document.getElementById('install-list');
  if (!team) { list.innerHTML = '<div class="text-white/60 text-sm">Enter a Team ID and click List installs.</div>'; return; }
  _lastTeam = team;
  list.innerHTML = '<div class="text-white/60 text-sm">Loading…</div>';
  try {
    // INSTALL.LIST keys on team_id and returns the team's installed apps.
    const data = await cmd('INSTALL.LIST', { team_id: team });
    const items = data.installs || data.items || (Array.isArray(data) ? data : []);
    if (!items.length) { list.innerHTML = '<div class="text-white/60 text-sm">No apps installed for this team.</div>'; return; }
    list.innerHTML = items.map(i => `
      <div class="glass rounded-xl p-5 flex items-center justify-between gap-4">
        <div class="min-w-0 flex-1">
          <div class="flex items-center gap-2 mb-1">
            <span class="text-lg">📦</span>
            <span class="font-semibold">${escH(i.app_name || i.app_id || '—')}</span>
            ${i.is_active === false ? '<span class="pill pill-failed">inactive</span>' : '<span class="pill pill-installed">active</span>'}
          </div>
          <div class="text-xs text-white/50">App: ${escH(i.app_id || '—')} · Team: ${escH(i.team_id || team)}</div>
          <div class="text-xs text-white/60 mt-0.5">Installed: ${fmtDate(i.created_at || i.installed_at)} ${i.installed_by ? '· by ' + escH(i.installed_by) : ''}</div>
        </div>
        <div class="flex gap-2 shrink-0">
          <button class="btn btn-ghost text-xs py-1.5" data-click="openCfg" data-args="${escH(JSON.stringify([i.app_id, i.team_id || team, JSON.stringify(i.config || {})]))}">Config</button>
          <button class="btn btn-danger text-xs py-1.5" data-click="removeInstall" data-args="${escH(JSON.stringify([i.app_id, i.team_id || team]))}">Remove</button>
        </div>
      </div>`).join('');
  } catch (e) { list.innerHTML = `<div class="text-red-300 text-sm">${escH(e.message)}</div>`; }
}

Actions.register({ closeModal, closeCfg, loadInstalls, openAdd, openCfg, addInstall, updateConfig, removeInstall });

function openAdd() {
  document.getElementById('add-app').value = '';
  document.getElementById('add-team').value = _lastTeam || document.getElementById('f-team').value.trim();
  document.getElementById('add-config').value = '';
  document.getElementById('add-msg').innerHTML = '';
  document.getElementById('modal-add').classList.add('open');
}

function openCfg(appId, teamId, cfgStr) {
  document.getElementById('cfg-app-id').value = appId;
  document.getElementById('cfg-team-id').value = teamId;
  document.getElementById('cfg-install-id-display').value = `${appId} @ ${teamId}`;
  try { document.getElementById('cfg-json').value = JSON.stringify(JSON.parse(cfgStr), null, 2); }
  catch { document.getElementById('cfg-json').value = cfgStr; }
  document.getElementById('cfg-msg').innerHTML = '';
  document.getElementById('modal-cfg').classList.add('open');
}

async function addInstall() {
  const msg = document.getElementById('add-msg');
  msg.innerHTML = '<span class="text-white/60">Installing…</span>';
  try {
    const cfgRaw = document.getElementById('add-config').value.trim();
    const params = {
      app_id: document.getElementById('add-app').value.trim(),
      team_id: document.getElementById('add-team').value.trim(),
    };
    if (!params.app_id || !params.team_id) throw new Error('App ID and Team ID are required');
    if (cfgRaw) params.config = JSON.parse(cfgRaw);
    await cmd('INSTALL.ADD', params);
    msg.innerHTML = '<span class="text-green-300">✓ App installed to team.</span>';
    document.getElementById('f-team').value = params.team_id;
    setTimeout(() => closeModal(), 800);
    loadInstalls();
  } catch (e) { msg.innerHTML = `<span class="text-red-300">✗ ${escH(e.message)}</span>`; }
}

async function updateConfig() {
  const appId = document.getElementById('cfg-app-id').value;
  const teamId = document.getElementById('cfg-team-id').value;
  const cfgStr = document.getElementById('cfg-json').value.trim();
  const msg = document.getElementById('cfg-msg');
  msg.innerHTML = '<span class="text-white/60">Updating…</span>';
  try {
    const config = JSON.parse(cfgStr);
    await cmd('INSTALL.UPDATE_CONFIG', { app_id: appId, team_id: teamId, config });
    msg.innerHTML = '<span class="text-green-300">✓ Updated.</span>';
    setTimeout(() => document.getElementById('modal-cfg').classList.remove('open'), 800);
    loadInstalls();
  } catch (e) { msg.innerHTML = `<span class="text-red-300">✗ ${escH(e.message)}</span>`; }
}

async function removeInstall(appId, teamId) {
  if (!confirm(`Uninstall app ${appId} from team ${teamId}?`)) return;
  try { await cmd('INSTALL.REMOVE', { app_id: appId, team_id: teamId }); loadInstalls(); }
  catch (e) { alert(e.message); }
}

const t = token();
if (t) {
  try {
    const payload = JSON.parse(atob(t.split('.')[1]));
    const el = document.getElementById('nav-user');
    if (el) el.textContent = payload.sub || payload.email || '';
  } catch {}
}
