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

function fmtDate(d) {
  if (!d) return 'Never';
  return new Date(d).toLocaleString('en-US', { month: 'short', day: 'numeric', year: 'numeric', hour: '2-digit', minute: '2-digit' });
}

// --- Passkeys ---
async function loadPasskeys() {
  const uid = document.getElementById('passkey-uid').value.trim();
  const list = document.getElementById('passkey-list');
  if (!uid) { list.innerHTML = '<div class="text-red-300 text-sm">Enter a user ID</div>'; return; }
  list.innerHTML = '<div class="text-white/60 text-sm">Loading…</div>';
  try {
    const data = await cmd('WEBAUTHN.LIST_CREDENTIALS', { user_id: uid });
    const creds = data.credentials || data.items || (Array.isArray(data) ? data : []);
    if (!creds.length) { list.innerHTML = '<div class="text-white/60 text-sm">No passkeys registered.</div>'; return; }
    list.innerHTML = creds.map(c => `
      <div class="cred-card flex items-center justify-between">
        <div>
          <div class="flex items-center gap-2 mb-1">
            <span class="font-medium text-sm">${escH(c.name || c.aaguid || 'Unnamed credential')}</span>
            <span class="pill pill-passkey">WebAuthn</span>
          </div>
          <div class="text-xs text-white/50 mono">${escH(c.credential_id || c.id || '—')}</div>
          <div class="text-xs text-white/60 mt-0.5">Created: ${fmtDate(c.created_at)} · Last used: ${fmtDate(c.last_used_at)}</div>
        </div>
        <button class="btn btn-danger text-xs py-1.5" data-click="revokePasskey" data-args="${escH(JSON.stringify([c.credential_id || c.id, uid]))}">Revoke</button>
      </div>`).join('');
  } catch (e) { list.innerHTML = `<div class="text-red-300 text-sm">${escH(e.message)}</div>`; }
}

async function revokePasskey(credId, uid) {
  if (!confirm('Revoke this passkey?')) return;
  try {
    await cmd('WEBAUTHN.REVOKE', { credential_id: credId, user_id: uid });
    loadPasskeys();
  } catch (e) { alert(e.message); }
}

async function getRegOptions() {
  const uid = document.getElementById('reg-uid').value.trim();
  const out = document.getElementById('reg-options-out');
  if (!uid) { alert('User ID required'); return; }
  out.classList.remove('hidden');
  out.textContent = 'Loading…';
  try {
    const data = await cmd('WEBAUTHN.REGISTER_OPTIONS', { user_id: uid });
    out.textContent = JSON.stringify(data, null, 2);
  } catch (e) { out.textContent = 'Error: ' + e.message; }
}

// --- MFA ---
async function mfaSetup() {
  const uid = document.getElementById('mfa-uid').value.trim();
  const msg = document.getElementById('mfa-msg');
  const out = document.getElementById('mfa-setup-out');
  if (!uid) { msg.innerHTML = '<span class="text-red-300">User ID required</span>'; return; }
  msg.innerHTML = '<span class="text-white/60">Setting up…</span>';
  try {
    const data = await cmd('MFA.SETUP', { user_id: uid });
    msg.innerHTML = '<span class="text-green-300">✓ MFA setup initiated. Share the QR / secret with the user.</span>';
    out.classList.remove('hidden');
    out.textContent = JSON.stringify(data, null, 2);
  } catch (e) { msg.innerHTML = `<span class="text-red-300">✗ ${escH(e.message)}</span>`; out.classList.add('hidden'); }
}

async function mfaDisable() {
  const uid = document.getElementById('mfa-uid').value.trim();
  const msg = document.getElementById('mfa-msg');
  if (!uid) { msg.innerHTML = '<span class="text-red-300">User ID required</span>'; return; }
  if (!confirm(`Disable MFA for user ${uid}?`)) return;
  msg.innerHTML = '<span class="text-white/60">Disabling…</span>';
  try {
    await cmd('MFA.DISABLE', { user_id: uid });
    msg.innerHTML = '<span class="text-green-300">✓ MFA disabled.</span>';
  } catch (e) { msg.innerHTML = `<span class="text-red-300">✗ ${escH(e.message)}</span>`; }
}

async function mfaVerify() {
  const uid = document.getElementById('verify-uid').value.trim();
  const code = document.getElementById('verify-code').value.trim();
  const msg = document.getElementById('verify-msg');
  if (!uid || !code) { msg.innerHTML = '<span class="text-red-300">User ID and code required</span>'; return; }
  msg.innerHTML = '<span class="text-white/60">Verifying…</span>';
  try {
    const data = await cmd('MFA.VERIFY', { user_id: uid, code });
    msg.innerHTML = data.valid === false
      ? '<span class="text-red-300">✗ Invalid code.</span>'
      : '<span class="text-green-300">✓ Code valid.</span>';
  } catch (e) { msg.innerHTML = `<span class="text-red-300">✗ ${escH(e.message)}</span>`; }
}

// --- Secrets ---
async function secretLease() {
  const name = document.getElementById('lease-name').value.trim();
  const ttl = parseInt(document.getElementById('lease-ttl').value) || 3600;
  const out = document.getElementById('lease-out');
  if (!name) { alert('Secret name required'); return; }
  out.classList.remove('hidden');
  out.textContent = 'Leasing…';
  try {
    const data = await cmd('SECRET.LEASE', { name, ttl_seconds: ttl });
    out.textContent = JSON.stringify(data, null, 2);
  } catch (e) { out.textContent = 'Error: ' + e.message; }
}

async function secretRotate() {
  const name = document.getElementById('rotate-name').value.trim();
  const val = document.getElementById('rotate-val').value.trim();
  const msg = document.getElementById('rotate-msg');
  if (!name) { msg.innerHTML = '<span class="text-red-300">Secret name required</span>'; return; }
  if (!confirm(`Rotate secret "${name}"?`)) return;
  msg.innerHTML = '<span class="text-white/60">Rotating…</span>';
  try {
    const params = { name };
    if (val) params.new_value = val;
    await cmd('SECRET.ROTATE', params);
    msg.innerHTML = '<span class="text-green-300">✓ Rotated.</span>';
  } catch (e) { msg.innerHTML = `<span class="text-red-300">✗ ${escH(e.message)}</span>`; }
}

async function secretAudit() {
  const panel = document.getElementById('audit-panel');
  const out = document.getElementById('audit-out');
  panel.classList.remove('hidden');
  out.textContent = 'Loading…';
  try {
    const data = await cmd('SECRET.AUDIT', {});
    out.textContent = JSON.stringify(data, null, 2);
  } catch (e) { out.textContent = 'Error: ' + e.message; }
}

function closeAudit() {
  document.getElementById('audit-panel').classList.add('hidden');
}

// Init
const t = token();
if (t) {
  try {
    const payload = JSON.parse(atob(t.split('.')[1]));
    const el = document.getElementById('nav-user');
    if (el) el.textContent = payload.sub || payload.email || '';
  } catch {}
}

Actions.register({ switchTab, loadPasskeys, getRegOptions, mfaSetup, mfaDisable, mfaVerify,
  secretAudit, secretLease, secretRotate, closeAudit, revokePasskey });
