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

function fmtDate(d) {
  if (!d) return '—';
  return new Date(d).toLocaleDateString('en-US', { month: 'short', day: 'numeric', year: 'numeric' });
}

async function loadKeys() {
  const list = document.getElementById('key-list');
  list.innerHTML = '<div class="text-white/60 text-sm">Loading…</div>';
  try {
    // Signing keys are the public keys published in the JWKS (KEY.JWKS) — NOT API keys
    // (KEY.LIST is the API-key list; this is the Signing Keys page). NXT-43(b).
    const data = await cmd('KEY.JWKS', {});
    const keys = data.keys || data.items || (Array.isArray(data) ? data : []);
    if (!keys.length) { list.innerHTML = '<div class="text-white/60 text-sm">No signing keys yet. Use “Ensure All Keys” below to generate them.</div>'; return; }
    list.innerHTML = keys.map(k => `
      <div class="key-card flex items-center justify-between gap-4">
        <div class="min-w-0 flex-1">
          <div class="flex items-center gap-2 flex-wrap mb-1">
            <span class="pill pill-active">${escH(k.kty || '?')}</span>
            <span class="pill pill-algo">${escH(k.alg || '?')}</span>
            ${k.use ? `<span class="pill pill-use">${escH(k.use)}</span>` : ''}
            ${k.crv ? `<span class="pill pill-use">${escH(k.crv)}</span>` : ''}
          </div>
          <div class="kid">kid: ${escH(k.kid || '—')}</div>
        </div>
      </div>`).join('');
  } catch (e) { list.innerHTML = `<div class="text-red-300 text-sm">${escH(e.message)}</div>`; }
}

async function rotateKey() {
  // KEY.ROTATE rotates the active signing key for the configured algorithm; it takes an
  // optional reason (not a kid — signing keys aren't rotated individually). NXT-43(b).
  const reason = document.getElementById('rotate-reason').value.trim();
  const msg = document.getElementById('rotate-msg');
  if (!confirm('Rotate the active signing key? The old key stays in the JWKS for verification during transition.')) return;
  msg.innerHTML = '<span class="text-white/60">Rotating…</span>';
  try {
    await cmd('KEY.ROTATE', reason ? { reason } : {});
    msg.innerHTML = '<span class="text-green-300">✓ Rotated.</span>';
    loadKeys();
  } catch (e) { msg.innerHTML = `<span class="text-red-300">✗ ${escH(e.message)}</span>`; }
}

async function ensureAll() {
  const msg = document.getElementById('ensure-msg');
  msg.innerHTML = '<span class="text-white/60">Running…</span>';
  try {
    const data = await cmd('KEY.ENSURE_ALL', {});
    msg.innerHTML = `<span class="text-green-300">✓ Done. ${escH(JSON.stringify(data))}</span>`;
    loadKeys();
  } catch (e) { msg.innerHTML = `<span class="text-red-300">✗ ${escH(e.message)}</span>`; }
}

async function showJwks(e) {
  e.preventDefault();
  const panel = document.getElementById('jwks-panel');
  const out = document.getElementById('jwks-out');
  panel.classList.remove('hidden');
  out.textContent = 'Loading…';
  try {
    const data = await cmd('KEY.JWKS', {});
    out.textContent = JSON.stringify(data, null, 2);
  } catch (e) { out.textContent = 'Error: ' + e.message; }
  panel.scrollIntoView({ behavior: 'smooth' });
}

function hideJwks() {
  document.getElementById('jwks-panel').classList.add('hidden');
}

loadKeys();

const t = token();
if (t) {
  try {
    const payload = JSON.parse(atob(t.split('.')[1]));
    const el = document.getElementById('nav-user');
    if (el) el.textContent = payload.sub || payload.email || '';
  } catch {}
}

Actions.register({ loadKeys, rotateKey, ensureAll, showJwks, hideJwks });
