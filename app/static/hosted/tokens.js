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

async function rotateToken() {
  const old = document.getElementById('rot-token').value.trim();
  const msg = document.getElementById('rot-msg');
  const result = document.getElementById('rot-result');
  if (!old) { msg.innerHTML = '<span class="text-red-300">Token required</span>'; return; }
  if (!confirm('Rotate this token? The old token stops working at once.')) return;
  msg.innerHTML = '<span class="text-white/60">Rotating…</span>';
  result.classList.add('hidden');
  try {
    const data = await cmd('TOKEN.ROTATE', { old_token: old });
    if (data.rotated === false) {
      msg.innerHTML = `<span class="text-amber-300">Token not rotated: ${escH(data.reason || 'not eligible')}</span>`;
      return;
    }
    const newToken = data.token || data.refresh_token || data.access_token || JSON.stringify(data);
    msg.innerHTML = '<span class="text-green-300">✓ Token rotated. Store the new token immediately.</span>';
    document.getElementById('rot-out').textContent = newToken;
    result.classList.remove('hidden');
    document.getElementById('rot-token').value = '';
  } catch (e) { msg.innerHTML = `<span class="text-red-300">✗ ${escH(e.message)}</span>`; }
}

function copyNew(event) {
  const t = document.getElementById('rot-out').textContent;
  navigator.clipboard.writeText(t).then(() => {
    const btn = event.target;
    btn.textContent = 'Copied!';
    setTimeout(() => btn.textContent = 'Copy', 1500);
  });
}

let pendingFamilyId = null;

function requestRevoke() {
  const id = document.getElementById('fam-id').value.trim();
  if (!id) { document.getElementById('fam-msg').innerHTML = '<span class="text-red-300">Family ID required</span>'; return; }
  pendingFamilyId = id;
  document.getElementById('fam-id-display').textContent = id;
  document.getElementById('fam-confirm').classList.remove('hidden');
  document.getElementById('fam-btn-row').classList.add('hidden');
  document.getElementById('fam-msg').innerHTML = '';
}

function cancelRevoke() {
  pendingFamilyId = null;
  document.getElementById('fam-confirm').classList.add('hidden');
  document.getElementById('fam-btn-row').classList.remove('hidden');
}

async function confirmRevoke() {
  const msg = document.getElementById('fam-msg');
  msg.innerHTML = '<span class="text-white/60">Revoking family…</span>';
  document.getElementById('fam-confirm').classList.add('hidden');
  document.getElementById('fam-btn-row').classList.remove('hidden');
  try {
    await cmd('TOKEN.REVOKE_FAMILY', { family_id: pendingFamilyId });
    msg.innerHTML = `<span class="text-green-300">✓ Family ${escH(pendingFamilyId)} fully revoked. All sessions ended.</span>`;
    document.getElementById('fam-id').value = '';
    pendingFamilyId = null;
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

Actions.register({ rotateToken, copyNew, requestRevoke, cancelRevoke, confirmRevoke });
