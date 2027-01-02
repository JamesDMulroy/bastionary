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

async function createMapping() {
  const org = document.getElementById('map-org').value.trim();
  const group = document.getElementById('map-group').value.trim();
  const role = document.getElementById('map-role').value.trim();
  const msg = document.getElementById('map-msg');
  if (!org || !group || !role) { msg.innerHTML = '<span class="text-red-300">All fields required</span>'; return; }
  msg.innerHTML = '<span class="text-white/60">Creating…</span>';
  try {
    await cmd('JIT.GROUP_ROLE.MAP', { org_id: org, idp_group: group, role });
    msg.innerHTML = '<span class="text-green-300">✓ Mapping created.</span>';
    // Auto-load for the same org
    document.getElementById('list-org').value = org;
    loadMappings();
  } catch (e) { msg.innerHTML = `<span class="text-red-300">✗ ${escH(e.message)}</span>`; }
}

async function loadMappings() {
  const org = document.getElementById('list-org').value.trim();
  const list = document.getElementById('mapping-list');
  if (!org) { list.innerHTML = '<div class="text-red-300 text-sm">Org ID required</div>'; return; }
  list.innerHTML = '<div class="text-white/60 text-sm">Loading…</div>';
  try {
    const data = await cmd('JIT.GROUP_ROLE.LIST', { org_id: org });
    const mappings = data.mappings || data.items || (Array.isArray(data) ? data : []);
    if (!mappings.length) { list.innerHTML = '<div class="text-white/60 text-sm">No mappings for this org. Create one above.</div>'; return; }
    list.innerHTML = mappings.map(m => `
      <div class="glass rounded-xl p-4 flex items-center justify-between gap-4">
        <div class="flex items-center gap-3">
          <span class="pill pill-group mono">${escH(m.idp_group)}</span>
          <span class="arrow">→</span>
          <span class="pill pill-role">${escH(m.role)}</span>
        </div>
        <button class="btn btn-danger text-xs py-1.5" data-click="deleteMapping" data-args="${escH(JSON.stringify([org, m.idp_group]))}">Remove</button>
      </div>`).join('');
  } catch (e) { list.innerHTML = `<div class="text-red-300 text-sm">${escH(e.message)}</div>`; }
}

async function deleteMapping(org, group) {
  if (!confirm(`Remove mapping for group "${group}"?`)) return;
  try {
    await cmd('JIT.GROUP_ROLE.DELETE', { org_id: org, idp_group: group });
    loadMappings();
  } catch (e) { alert(e.message); }
}

const t = token();
if (t) {
  try {
    const payload = JSON.parse(atob(t.split('.')[1]));
    const el = document.getElementById('nav-user');
    if (el) el.textContent = payload.sub || payload.email || '';
} catch {}
}

Actions.register({ createMapping, loadMappings, deleteMapping });
