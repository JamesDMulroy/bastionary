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

function openCreate() {
  document.getElementById('create-form').classList.remove('hidden');
  document.getElementById('create-msg').innerHTML = '';
  document.getElementById('create-form').scrollIntoView({ behavior: 'smooth' });
}

function closeCreate() {
  document.getElementById('create-form').classList.add('hidden');
}

function typePill(t) {
  const cls = { private:'pill-private', public:'pill-public', vpc:'pill-vpc' }[t] || 'pill-private';
  return `<span class="pill ${cls}">${escH(t || 'private')}</span>`;
}

async function loadNetworks() {
  const list = document.getElementById('net-list');
  list.innerHTML = '<div class="text-white/60 text-sm">Loading…</div>';
  try {
    const data = await cmd('NETWORK.LIST', {});
    const nets = data.networks || data.items || (Array.isArray(data) ? data : []);
    if (!nets.length) { list.innerHTML = '<div class="text-white/60 text-sm">No networks. Create one to get started.</div>'; return; }
    list.innerHTML = nets.map(n => `
      <div class="glass rounded-xl p-5 flex items-center justify-between gap-4">
        <div class="min-w-0 flex-1">
          <div class="flex items-center gap-2 mb-1">
            <span class="font-semibold">${escH(n.name)}</span>
            ${typePill(n.type)}
          </div>
          <div class="text-xs text-white/50">CIDR: ${escH(n.cidr || '—')} · Region: ${escH(n.region || '—')}</div>
          ${n.org_id ? `<div class="text-xs text-white/60 mt-0.5">Org: ${escH(n.org_id)}</div>` : ''}
        </div>
        <button class="btn btn-danger text-xs py-1.5" data-click="deleteNetwork" data-args="${escH(JSON.stringify([n.name]))}">Delete</button>
      </div>`).join('');
  } catch (e) { list.innerHTML = `<div class="text-red-300 text-sm">${escH(e.message)}</div>`; }
}

async function createNetwork() {
  const msg = document.getElementById('create-msg');
  msg.innerHTML = '<span class="text-white/60">Creating…</span>';
  try {
    const params = {
      name: document.getElementById('net-name').value.trim(),
      type: document.getElementById('net-type').value,
    };
    const cidr = document.getElementById('net-cidr').value.trim();
    const region = document.getElementById('net-region').value.trim();
    const org = document.getElementById('net-org').value.trim();
    const desc = document.getElementById('net-desc').value.trim();
    if (cidr) params.cidr = cidr;
    if (region) params.region = region;
    if (org) params.org_id = org;
    if (desc) params.description = desc;
    if (!params.name) throw new Error('Network name required');
    await cmd('NETWORK.CREATE', params);
    msg.innerHTML = '<span class="text-green-300">✓ Network created.</span>';
    setTimeout(() => document.getElementById('create-form').classList.add('hidden'), 800);
    loadNetworks();
  } catch (e) { msg.innerHTML = `<span class="text-red-300">✗ ${escH(e.message)}</span>`; }
}

async function deleteNetwork(name) {
  // NETWORK.LIST returns networks keyed by `name` (no id field), and NETWORK.DELETE
  // keys on `name` — the page previously passed n.id (undefined) as network_id (NXT-43(e)).
  if (!name) { alert('Network name missing'); return; }
  if (!confirm(`Delete network "${name}"?`)) return;
  try { await cmd('NETWORK.DELETE', { name }); loadNetworks(); }
  catch (e) { alert(e.message); }
}

loadNetworks();

const t = token();
if (t) {
  try {
    const payload = JSON.parse(atob(t.split('.')[1]));
    const el = document.getElementById('nav-user');
    if (el) el.textContent = payload.sub || payload.email || '';
  } catch {}
}

Actions.register({ openCreate, closeCreate, loadNetworks, createNetwork, deleteNetwork });
