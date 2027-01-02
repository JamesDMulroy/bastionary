const API = window.location.origin;

function token() { return sessionStorage.getItem('bastionary_token'); }

async function execute(command, params) {
  const t = token();
  if (!t) throw new Error('not signed in — go to /login');
  const r = await bxFetch(`${API}/api/v1/execute`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json', 'Authorization': `Bearer ${t}` },
    body: JSON.stringify({ command, params }),
  });
  const d = await bxJson(r);
  if (!r.ok || d.ok === false) throw new Error((d.error && d.error.message) || d.detail || 'API error');
  return d.data || d;
}

async function loadConnections() {
  const orgId = document.getElementById('c-org').value || prompt('Organization ID to list connections for:');
  if (!orgId) return;
  const list = document.getElementById('conn-list');
  list.innerHTML = '<div class="text-white/60 text-sm">Loading…</div>';
  try {
    const data = await execute('ENTERPRISE.CONNECTION.LIST', { org_id: orgId });
    const conns = data.connections || data.items || data || [];
    if (!conns.length) {
      list.innerHTML = '<div class="text-white/60 text-sm">No connections yet. Create one above.</div>';
      return;
    }
    list.innerHTML = conns.map(c => `
      <div class="glass rounded-xl p-4 flex items-center justify-between">
        <div>
          <div class="font-semibold">${escH(c.name || c.display_name || c.id)}</div>
          <div class="text-xs text-white/50 mt-1">${escH(c.domain || '')} · ${escH(c.id)}</div>
        </div>
        <div class="flex items-center gap-2">
          <span class="pill pill-${escH(String(c.type || 'saml').toLowerCase().replace(/[^a-z0-9_-]/g, ''))}">${escH(String(c.type || 'SAML').toUpperCase())}</span>
          <span class="pill pill-${c.is_active === false ? 'inactive' : 'active'}">${c.is_active === false ? 'inactive' : 'active'}</span>
          <button class="btn btn-ghost text-xs" data-click="testConn" data-args="${escH(JSON.stringify([c.id]))}">Test</button>
          <button class="btn btn-ghost text-xs" data-click="deleteConn" data-args="${escH(JSON.stringify([c.id]))}">Delete</button>
        </div>
      </div>`).join('');
  } catch (e) {
    list.innerHTML = `<div class="text-red-300 text-sm">${escH(e.message)}</div>`;
  }
}

async function createConnection(e) {
  e.preventDefault();
  const msg = document.getElementById('create-msg');
  msg.innerHTML = '<div class="text-white/60 text-sm">Creating…</div>';
  try {
    const params = {
      org_id: document.getElementById('c-org').value,
      name: document.getElementById('c-name').value,
      type: document.getElementById('c-type').value,
      domain: document.getElementById('c-domain').value,
      metadata_url: document.getElementById('c-meta').value,
    };
    await execute('ENTERPRISE.CONNECTION.CREATE', params);
    msg.innerHTML = '<div class="text-green-300 text-sm">✓ Connection created.</div>';
    loadConnections();
  } catch (err) {
    msg.innerHTML = `<div class="text-red-300 text-sm">✗ ${escH(err.message)}</div>`;
  }
}

async function testConn(id) {
  try {
    const r = await execute('ENTERPRISE.CONNECTION.TEST', { connection_id: id });
    alert('Test result: ' + JSON.stringify(r));
  } catch (e) { alert(e.message); }
}

async function deleteConn(id) {
  if (!confirm('Delete this connection?')) return;
  try {
    await execute('ENTERPRISE.CONNECTION.DELETE', { connection_id: id });
    loadConnections();
  } catch (e) { alert(e.message); }
}

Actions.register({ loadConnections, createConnection, testConn, deleteConn });
