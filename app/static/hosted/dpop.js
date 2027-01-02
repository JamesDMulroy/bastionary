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

function switchTab(name) {
  document.querySelectorAll('[id^="tab-"]').forEach(el => el.classList.add('hidden'));
  document.querySelectorAll('.tab').forEach(b => b.classList.remove('active'));
  document.getElementById('tab-' + name).classList.remove('hidden');
  const tabs = ['list','register','thumbprint','verify','revoke'];
  const btn = document.querySelectorAll('.tab')[tabs.indexOf(name)];
  if (btn) btn.classList.add('active');
}

async function loadBindings() {
  const list = document.getElementById('bindings-list');
  list.innerHTML = '<div class="text-white/60 text-sm">Loading…</div>';
  try {
    const data = await cmd('DPOP.LIST');
    const items = data.bindings || data.items || (Array.isArray(data) ? data : []);
    if (!items.length) {
      list.innerHTML = '<div class="text-white/60 text-sm">No DPoP bindings registered.</div>';
      return;
    }
    list.innerHTML = items.map(b => {
      const exp = b.expires_at ? new Date(b.expires_at) : null;
      const expired = exp && exp < new Date();
      const status = expired ? 'pill-expired' : 'pill-active';
      const statusLabel = expired ? 'Expired' : 'Active';
      return `
        <div class="glass rounded-xl p-4 flex items-center justify-between gap-4 flex-wrap">
          <div class="space-y-1">
            <div class="flex items-center gap-2">
              <span class="pill ${status}">${statusLabel}</span>
              <span class="mono text-white/70">${escH(b.binding_id || b.id || '—')}</span>
            </div>
            <div class="text-xs text-white/60">
              JKT: <span class="mono text-sky-400">${escH(b.jkt || b.thumbprint || '—')}</span>
              ${b.agent_id ? ' · Agent: ' + escH(b.agent_id) : ''}
              ${exp ? ' · Expires: ' + exp.toLocaleString() : ''}
            </div>
          </div>
          <button class="btn btn-danger text-xs py-1.5" data-click="quickRevoke" data-args="${escH(JSON.stringify([b.binding_id || b.id]))}">Revoke</button>
        </div>`;
    }).join('');
  } catch (e) {
    list.innerHTML = `<div class="text-red-300 text-sm">${escH(e.message)}</div>`;
  }
}

async function quickRevoke(id) {
  if (!confirm(`Revoke DPoP binding ${id}?`)) return;
  try {
    await cmd('DPOP.REVOKE', { binding_id: id });
    loadBindings();
  } catch (e) { alert(e.message); }
}

function generateSampleJwk() {
  // Sample P-256 public key (demo only — not a real key)
  const sample = {
    kty: "EC", crv: "P-256",
    x: "f83OJ3D2xF1Bg8vub9tLe1gHMzV76e8Tus9uPHvRVEU",
    y: "x_FEzRu9m36HLN_tue659LNpXW6pCyStikYjKIWI5a0"
  };
  document.getElementById('reg-jwk').value = JSON.stringify(sample, null, 2);
  document.getElementById('tp-jwk').value = JSON.stringify(sample, null, 2);
}

async function registerBinding() {
  const jwkStr = document.getElementById('reg-jwk').value.trim();
  const ttl = parseInt(document.getElementById('reg-ttl').value) || 24;
  const agent = document.getElementById('reg-agent').value.trim();
  const msg = document.getElementById('reg-msg');
  const out = document.getElementById('reg-out');
  if (!jwkStr) { msg.innerHTML = '<span class="text-red-300">Public JWK required</span>'; return; }
  let jwk;
  try { jwk = JSON.parse(jwkStr); } catch { msg.innerHTML = '<span class="text-red-300">Invalid JSON</span>'; return; }
  msg.innerHTML = '<span class="text-white/60">Registering…</span>';
  out.classList.add('hidden');
  try {
    const params = { public_jwk: jwk, ttl_hours: ttl };
    if (agent) params.agent_id = agent;
    const data = await cmd('DPOP.REGISTER', params);
    msg.innerHTML = '<span class="text-green-300">✓ Binding registered.</span>';
    out.textContent = JSON.stringify(data, null, 2);
    out.classList.remove('hidden');
  } catch (e) { msg.innerHTML = `<span class="text-red-300">✗ ${escH(e.message)}</span>`; }
}

async function computeThumbprint() {
  const jwkStr = document.getElementById('tp-jwk').value.trim();
  const msg = document.getElementById('tp-msg');
  const result = document.getElementById('tp-result');
  if (!jwkStr) { msg.innerHTML = '<span class="text-red-300">Public JWK required</span>'; return; }
  let jwk;
  try { jwk = JSON.parse(jwkStr); } catch { msg.innerHTML = '<span class="text-red-300">Invalid JSON</span>'; return; }
  msg.innerHTML = '<span class="text-white/60">Computing…</span>';
  result.classList.add('hidden');
  try {
    const data = await cmd('DPOP.THUMBPRINT', { public_jwk: jwk });
    const tp = data.thumbprint || data.jkt || data;
    msg.innerHTML = '';
    document.getElementById('tp-value').textContent = tp;
    result.classList.remove('hidden');
  } catch (e) { msg.innerHTML = `<span class="text-red-300">✗ ${escH(e.message)}</span>`; }
}

async function verifyProof() {
  const proof = document.getElementById('ver-proof').value.trim();
  const htm = document.getElementById('ver-htm').value;
  const htu = document.getElementById('ver-htu').value.trim();
  const accessToken = document.getElementById('ver-token').value.trim();
  const jkt = document.getElementById('ver-jkt').value.trim();
  const msg = document.getElementById('ver-msg');
  const out = document.getElementById('ver-out');
  if (!proof || !htu || !accessToken) { msg.innerHTML = '<span class="text-red-300">Proof, URI, and access token required</span>'; return; }
  msg.innerHTML = '<span class="text-white/60">Verifying…</span>';
  out.classList.add('hidden');
  try {
    const params = { dpop_proof: proof, htm, htu, access_token: accessToken };
    if (jkt) params.expected_jkt = jkt;
    const data = await cmd('DPOP.VERIFY', params);
    const valid = data.valid !== false;
    msg.innerHTML = valid
      ? '<span class="text-green-300">✓ Proof valid</span>'
      : '<span class="text-red-300">✗ Proof invalid</span>';
    out.textContent = JSON.stringify(data, null, 2);
    out.classList.remove('hidden');
  } catch (e) { msg.innerHTML = `<span class="text-red-300">✗ ${escH(e.message)}</span>`; }
}

async function revokeBinding() {
  const id = document.getElementById('rev-id').value.trim();
  const msg = document.getElementById('rev-msg');
  if (!id) { msg.innerHTML = '<span class="text-red-300">Binding ID required</span>'; return; }
  if (!confirm(`Revoke DPoP binding ${id}? Tokens bound to this key will fail.`)) return;
  msg.innerHTML = '<span class="text-white/60">Revoking…</span>';
  try {
    await cmd('DPOP.REVOKE', { binding_id: id });
    msg.innerHTML = '<span class="text-green-300">✓ Binding revoked.</span>';
    document.getElementById('rev-id').value = '';
  } catch (e) { msg.innerHTML = `<span class="text-red-300">✗ ${escH(e.message)}</span>`; }
}

// Auto-load bindings on tab switch
document.addEventListener('DOMContentLoaded', loadBindings);

const t = token();
if (t) {
  try {
    const payload = JSON.parse(atob(t.split('.')[1]));
    const el = document.getElementById('nav-user');
    if (el) el.textContent = payload.sub || payload.email || '';
  } catch {}
}

Actions.register({ switchTab, loadBindings, quickRevoke, generateSampleJwk, registerBinding, computeThumbprint, verifyProof, revokeBinding });
