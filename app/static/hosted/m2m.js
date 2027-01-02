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

function switchTab(name, btn) {
  document.querySelectorAll('[id^="tab-"]').forEach(t => t.classList.add('hidden'));
  document.querySelectorAll('.tab-btn').forEach(b => b.classList.remove('active'));
  document.getElementById('tab-' + name).classList.remove('hidden');
  btn.classList.add('active');
}

let lastToken = '';

async function issueToken() {
  const msg = document.getElementById('iss-msg');
  const result = document.getElementById('iss-result');
  const out = document.getElementById('iss-out');
  msg.innerHTML = '<span class="text-white/60">Issuing…</span>';
  result.classList.add('hidden');
  try {
    const claimsRaw = document.getElementById('iss-claims').value.trim();
    const scopes = document.getElementById('iss-scopes').value.trim();
    const params = {
      client_id: document.getElementById('iss-client').value.trim(),
      client_secret: document.getElementById('iss-secret').value.trim(),
      ttl_seconds: parseInt(document.getElementById('iss-ttl').value) || 3600,
    };
    if (scopes) params.scopes = scopes.split(/\s+/);
    const aud = document.getElementById('iss-aud').value.trim();
    if (aud) params.audience = aud;
    if (claimsRaw) params.extra_claims = JSON.parse(claimsRaw);
    const data = await cmd('M2M.TOKEN', params);
    const tok = data.access_token || data.token;
    lastToken = tok || JSON.stringify(data);
    msg.innerHTML = '<span class="text-green-300">✓ Token issued.</span>';
    result.classList.remove('hidden');
    out.textContent = JSON.stringify(data, null, 2);
  } catch (e) { msg.innerHTML = `<span class="text-red-300">✗ ${escH(e.message)}</span>`; }
}

function copyToken() {
  if (!lastToken) return;
  navigator.clipboard.writeText(lastToken).then(() => alert('Token copied to clipboard'));
}

async function introspectToken() {
  const tok = document.getElementById('insp-token').value.trim();
  const out = document.getElementById('insp-out');
  if (!tok) { alert('Token required'); return; }
  out.classList.remove('hidden');
  out.textContent = 'Introspecting…';
  try {
    const data = await cmd('M2M.INTROSPECT', { token: tok });
    out.textContent = JSON.stringify(data, null, 2);
  } catch (e) { out.textContent = 'Error: ' + e.message; }
}

async function revokeToken() {
  const tok = document.getElementById('rev-token').value.trim();
  const msg = document.getElementById('rev-msg');
  if (!tok) { msg.innerHTML = '<span class="text-red-300">Token required</span>'; return; }
  if (!confirm('Revoke this token?')) return;
  msg.innerHTML = '<span class="text-white/60">Revoking…</span>';
  try {
    await cmd('M2M.REVOKE', { token: tok });
    msg.innerHTML = '<span class="text-green-300">✓ Token revoked.</span>';
  } catch (e) { msg.innerHTML = `<span class="text-red-300">✗ ${escH(e.message)}</span>`; }
}

const t = token();
if (t) {
  try {
    const payload = JSON.parse(atob(t.split('.')[1]));
    const el = document.getElementById('nav-user');
    if (el) el.textContent = payload.sub || payload.email || '';
  } catch {}
}

Actions.register({ switchTab, issueToken, copyToken, introspectToken, revokeToken });
