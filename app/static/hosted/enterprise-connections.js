const API = '/api/v1/execute';
let token = sessionStorage.getItem('bastionary_token');
let debTimer;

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
function debounceLoad() { clearTimeout(debTimer); debTimer = setTimeout(loadConnections, 600); }

function selectType(t) {
  document.getElementById('saml-config').classList.remove('u-display-none');
  document.getElementById('saml-config').style.display = t === 'saml' ? '' : 'none';
  document.getElementById('oidc-config').classList.remove('u-display-none');
  document.getElementById('oidc-config').style.display = t === 'oidc' ? '' : 'none';
}

function addFirstConnection() {
  document.getElementById('c-org').value = document.getElementById('org-id').value;
  openModal('create-modal');
}

async function loadConnections() {
  const org_id = document.getElementById('org-id').value.trim();
  if (!org_id) return;
  const r = await cmd('ENTERPRISE.CONNECTION.LIST', { org_id });
  const items = r.data?.connections || r.data || [];
  const cnt = document.getElementById('conn-count');
  cnt.textContent = items.length + ' connection' + (items.length !== 1 ? 's' : '');
  cnt.classList.remove('hidden');

  if (!items.length) {
    document.getElementById('conn-list').innerHTML = `
      <div class="u-padding-c08317">
        <div class="muted u-font-size-8bf00c">No connections configured for this organization</div>
        <button class="btn-primary" data-click="addFirstConnection">Add First Connection</button>
      </div>`;
    return;
  }

  document.getElementById('conn-list').innerHTML = items.map(c => `
    <div class="conn-card mb-3">
      <div class="flex items-center justify-between">
        <div class="flex items-center gap-3">
          <div class="provider-icon ${c.type === 'saml' ? 'pi-saml' : 'pi-oidc'}">${c.type === 'saml' ? 'S' : 'O'}</div>
          <div>
            <div class="u-font-size-fe496b">${escH(c.name)}</div>
            <div class="muted mono u-font-size-11px">${escH(c.connection_id || c.id)}</div>
          </div>
        </div>
        <div class="flex items-center gap-2">
          <span class="pill ${c.type === 'saml' ? 'pill-blue' : 'pill-purple'}">${escH(c.type)}</span>
          <span class="pill ${c.enabled !== false ? 'pill-green' : 'pill-red'}">${c.enabled !== false ? 'Active' : 'Disabled'}</span>
          <button class="btn-green btn-sm" data-click="testConn" data-args="${escH(JSON.stringify([c.connection_id || c.id]))}">Test</button>
          <button class="btn-amber btn-sm" data-click="editConn" data-args="${escH(JSON.stringify([c]))}">Edit</button>
          <button class="btn-danger btn-sm" data-click="deleteConn" data-args="${escH(JSON.stringify([c.connection_id || c.id, c.name]))}">Delete</button>
        </div>
      </div>
      ${c.config ? `<div class="mt-3"><pre class="json-view u-max-height-80px">${escH(JSON.stringify(c.config, null, 2))}</pre></div>` : ''}
    </div>
  `).join('');
}

async function createConnection() {
  const org_id = document.getElementById('c-org').value.trim();
  const name = document.getElementById('c-name').value.trim();
  const type = document.querySelector('input[name="ctype"]:checked').value;
  if (!org_id || !name) { alert('Org ID and name are required.'); return; }

  let config = {};
  if (type === 'saml') {
    config = {
      sso_url: document.getElementById('saml-sso').value.trim(),
      entity_id: document.getElementById('saml-entity').value.trim(),
      certificate: document.getElementById('saml-cert').value.trim(),
    };
  } else {
    config = {
      issuer: document.getElementById('oidc-issuer').value.trim(),
      client_id: document.getElementById('oidc-client-id').value.trim(),
      client_secret: document.getElementById('oidc-client-secret').value.trim(),
    };
  }

  const r = await cmd('ENTERPRISE.CONNECTION.CREATE', { org_id, name, type, config });
  const el = document.getElementById('create-result');
  if (r.ok) {
    el.innerHTML = '<div class="notice notice-green">Connection created.</div>';
    document.getElementById('org-id').value = org_id;
    loadConnections();
    setTimeout(() => closeModal('create-modal'), 1200);
  } else {
    el.innerHTML = `<div class="notice notice-red">${escH(r.error || 'Failed')}</div>`;
  }
}

function editConn(c) {
  document.getElementById('edit-id').value = c.connection_id || c.id;
  document.getElementById('edit-name').value = c.name;
  document.getElementById('edit-config').value = JSON.stringify(c.config || {}, null, 2);
  document.getElementById('edit-enabled').checked = c.enabled !== false;
  document.getElementById('edit-result').innerHTML = '';
  openModal('edit-modal');
}

async function saveEdit() {
  const id = document.getElementById('edit-id').value;
  let config;
  try { config = JSON.parse(document.getElementById('edit-config').value); } catch { alert('Invalid JSON in config.'); return; }
  const r = await cmd('ENTERPRISE.CONNECTION.UPDATE', {
    connection_id: id,
    name: document.getElementById('edit-name').value.trim(),
    config,
    enabled: document.getElementById('edit-enabled').checked
  });
  const el = document.getElementById('edit-result');
  if (r.ok) {
    el.innerHTML = '<div class="notice notice-green">Updated.</div>';
    loadConnections();
    setTimeout(() => closeModal('edit-modal'), 1200);
  } else {
    el.innerHTML = `<div class="notice notice-red">${escH(r.error || 'Failed')}</div>`;
  }
}

async function testConn(id) {
  const r = await cmd('ENTERPRISE.CONNECTION.TEST', { connection_id: id });
  document.getElementById('test-result').textContent = JSON.stringify(r.data || r, null, 2);
  openModal('test-modal');
}

async function deleteConn(id, name) {
  if (!confirm(`Delete connection "${name}"?`)) return;
  const r = await cmd('ENTERPRISE.CONNECTION.DELETE', { connection_id: id });
  if (r.ok) loadConnections();
  else alert(r.error || 'Failed');
}

Actions.register({ addFirstConnection, openModal, closeModal, debounceLoad, loadConnections, selectType, createConnection, editConn, saveEdit, testConn, deleteConn });
