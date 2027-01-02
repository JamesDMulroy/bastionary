// ────────────────────────────────────────────────────────────────────
// API helper
// ────────────────────────────────────────────────────────────────────
const API = location.origin;
let TOKEN = sessionStorage.getItem('bastionary_token') || '';
let ME = null;

function $(id) { return document.getElementById(id); }
function esc(s) { return String(s == null ? '' : s).replace(/[&<>"']/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c])); }

async function exec(command, params = {}) {
  if (!TOKEN) throw new Error('Not signed in');
  const r = await bxFetch(`${API}/api/v1/execute`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json', Authorization: `Bearer ${TOKEN}` },
    body: JSON.stringify({ command, params }),
  });
  const body = await bxJson(r);
  if (!r.ok || body.ok === false) {
    const msg = (body.error && (body.error.message || body.error)) || body.detail || 'Command failed';
    throw new Error(typeof msg === 'string' ? msg : JSON.stringify(msg));
  }
  return body.data || {};
}

function showAlert(id, kind, msg) {
  const el = $(id);
  el.innerHTML = `<div class="alert alert-${kind}">${esc(msg)}</div>`;
  if (kind === 'ok') setTimeout(() => { el.innerHTML = ''; }, 3000);
}

function initials(name) {
  const parts = String(name || '?').trim().split(/\s+/).filter(Boolean);
  if (parts.length >= 2) return (parts[0][0] + parts[1][0]).toUpperCase();
  return (parts[0] || '?').slice(0, 2).toUpperCase();
}

function relTime(iso) {
  if (!iso) return '';
  const d = new Date(iso);
  const diff = (Date.now() - d.getTime()) / 1000;
  if (diff < 60)      return Math.max(0, Math.floor(diff)) + 's ago';
  if (diff < 3600)    return Math.floor(diff / 60) + 'm ago';
  if (diff < 86400)   return Math.floor(diff / 3600) + 'h ago';
  if (diff < 86400*7) return Math.floor(diff / 86400) + 'd ago';
  return d.toISOString().slice(0, 10);
}

// ────────────────────────────────────────────────────────────────────
// Auth gate
// ────────────────────────────────────────────────────────────────────
if (!TOKEN) {
  $('auth-warn').innerHTML = `<div class="alert alert-err">You're not signed in. <a href="/login" class="underline">Sign in</a> to manage your account.</div>`;
}

// ────────────────────────────────────────────────────────────────────
// Load + render profile
// ────────────────────────────────────────────────────────────────────
async function loadMe() {
  try {
    ME = await exec('USER.ME', {});
    renderProfile();
    $('mfa-on').classList.toggle('hide', !ME.mfa_enabled);
    $('mfa-off').classList.toggle('hide', !!ME.mfa_enabled);
    $('mfa-disabled-view').classList.toggle('hide', !!ME.mfa_enabled);
    $('mfa-enabled-view').classList.toggle('hide', !ME.mfa_enabled);
  } catch (e) {
    showAlert('auth-warn', 'err', 'Failed to load profile: ' + e.message);
  }
}

function renderProfile() {
  const name = ME.display_name || ME.username || ME.email || 'User';
  $('avatar').textContent = initials(name);
  $('display-name').textContent = name;
  $('email').textContent = ME.email || '';
  $('created-at').textContent = ME.created_at ? 'Joined ' + relTime(ME.created_at) : '';
  $('p-role').textContent = ME.is_superadmin ? 'superadmin' : 'user';
  $('p-role').classList.toggle('pill-purple', !ME.is_superadmin);
  if (ME.is_superadmin) { $('p-role').style.background = 'rgba(239,68,68,0.12)'; $('p-role').style.color = '#fca5a5'; $('p-role').style.borderColor = 'rgba(239,68,68,0.3)'; }
  $('p-verified').classList.toggle('hide', !ME.email_verified);
  $('p-unverified').classList.toggle('hide', !!ME.email_verified);
  $('f-display').value  = ME.display_name || '';
  $('f-username').value = ME.username || '';
  $('f-avatar').value   = ME.avatar_url || '';
}

// ────────────────────────────────────────────────────────────────────
// Profile save
// ────────────────────────────────────────────────────────────────────
$('btn-save-profile').addEventListener('click', async () => {
  const btn = $('btn-save-profile');
  btn.disabled = true;
  try {
    const params = {};
    const d = $('f-display').value.trim();
    const u = $('f-username').value.trim();
    const a = $('f-avatar').value.trim();
    if (d !== (ME.display_name || '')) params.display_name = d;
    if (u !== (ME.username || ''))      params.username = u;
    if (a !== (ME.avatar_url || ''))    params.avatar_url = a;
    if (!Object.keys(params).length) {
      showAlert('profile-alert', 'info', 'Nothing to save.');
      return;
    }
    ME = await exec('USER.UPDATE', params);
    renderProfile();
    showAlert('profile-alert', 'ok', 'Profile updated.');
  } catch (e) {
    showAlert('profile-alert', 'err', e.message);
  } finally {
    btn.disabled = false;
  }
});
$('btn-reset-profile').addEventListener('click', () => { if (ME) renderProfile(); });

// ────────────────────────────────────────────────────────────────────
// Password change
// ────────────────────────────────────────────────────────────────────
$('btn-change-password').addEventListener('click', async () => {
  const cur = $('f-current').value;
  const n1  = $('f-new').value;
  const n2  = $('f-new2').value;
  if (!cur || !n1) { showAlert('password-alert', 'err', 'Fill all fields.'); return; }
  if (n1 !== n2) { showAlert('password-alert', 'err', 'Passwords do not match.'); return; }
  if (n1.length < 8) { showAlert('password-alert', 'err', 'Password must be at least 8 characters.'); return; }
  const btn = $('btn-change-password');
  btn.disabled = true;
  try {
    await exec('USER.CHANGE_PASSWORD', { current_password: cur, new_password: n1 });
    $('f-current').value = $('f-new').value = $('f-new2').value = '';
    showAlert('password-alert', 'ok', 'Password changed. You may want to revoke other sessions.');
  } catch (e) {
    showAlert('password-alert', 'err', e.message);
  } finally {
    btn.disabled = false;
  }
});

// ────────────────────────────────────────────────────────────────────
// MFA setup
// ────────────────────────────────────────────────────────────────────
let pendingMfaSecret = null;

$('btn-mfa-setup').addEventListener('click', async () => {
  const btn = $('btn-mfa-setup');
  btn.disabled = true;
  try {
    const d = await exec('MFA.SETUP', {});
    pendingMfaSecret = d.secret;
    $('mfa-secret').textContent = d.secret || '';
    // The QR is rendered server-side (an inline data: image from MFA.SETUP). Never build it
    // from d.otpauth_uri via an outside service: the URI carries the TOTP secret.
    const qr = d.qr_code;
    const img = $('mfa-qr');
    if (qr) {
      img.src = qr.startsWith('data:') ? qr : ('data:image/png;base64,' + qr);
      img.parentElement.classList.remove('hide');
    } else {
      img.removeAttribute('src');
      img.parentElement.classList.add('hide');
    }
    $('mfa-setup-body').classList.remove('hide');
    btn.classList.add('hide');
  } catch (e) {
    showAlert('mfa-alert', 'err', e.message);
  } finally {
    btn.disabled = false;
  }
});

$('btn-mfa-cancel').addEventListener('click', () => {
  $('mfa-setup-body').classList.add('hide');
  $('btn-mfa-setup').classList.remove('hide');
  pendingMfaSecret = null;
  $('mfa-qr').removeAttribute('src');
  $('mfa-secret').textContent = '';
  $('f-mfa-code').value = '';
});

$('btn-mfa-verify').addEventListener('click', async () => {
  const code = $('f-mfa-code').value.trim();
  if (!/^\d{6}$/.test(code)) { showAlert('mfa-alert', 'err', 'Enter the 6-digit code.'); return; }
  const btn = $('btn-mfa-verify');
  btn.disabled = true;
  try {
    await exec('MFA.VERIFY', { code });
    showAlert('mfa-alert', 'ok', 'MFA enabled. You will need a code on next login.');
    $('mfa-setup-body').classList.add('hide');
    $('btn-mfa-setup').classList.remove('hide');
    $('f-mfa-code').value = '';
    await loadMe();
  } catch (e) {
    showAlert('mfa-alert', 'err', e.message);
  } finally {
    btn.disabled = false;
  }
});

$('btn-mfa-disable').addEventListener('click', async () => {
  const code = $('f-mfa-disable-code').value.trim();
  if (!/^\d{6}$/.test(code)) { showAlert('mfa-alert', 'err', 'Enter the 6-digit code.'); return; }
  if (!confirm('Disable MFA? Your account will be less secure.')) return;
  const btn = $('btn-mfa-disable');
  btn.disabled = true;
  try {
    await exec('MFA.DISABLE', { code });
    showAlert('mfa-alert', 'ok', 'MFA disabled.');
    $('f-mfa-disable-code').value = '';
    await loadMe();
  } catch (e) {
    showAlert('mfa-alert', 'err', e.message);
  } finally {
    btn.disabled = false;
  }
});

// ────────────────────────────────────────────────────────────────────
// Sessions
// ────────────────────────────────────────────────────────────────────
async function loadSessions() {
  try {
    const d = await exec('SESSION.LIST', {});
    const sessions = d.sessions || d.items || [];
    $('session-count').textContent = `${d.active_count ?? sessions.length} active · ${d.total ?? sessions.length} total`;
    const container = $('session-list');
    if (!sessions.length) {
      container.innerHTML = '<div class="muted text-sm">No sessions.</div>';
      return;
    }
    container.innerHTML = sessions.map(s => {
      const device = s.device || s.user_agent || 'Unknown device';
      const ip = s.ip_address || s.ip || '—';
      const when = s.created_at || s.last_seen_at || s.updated_at;
      const current = s.is_current || s.current;
      const revoked = s.revoked || s.is_expired;
      return `
        <div class="row">
          <div>
            <div class="title">${esc(device)} ${current ? '<span class="pill pill-purple ml-2">this session</span>' : ''}</div>
            <div class="meta">${esc(ip)} · ${esc(relTime(when))}${revoked ? ' · revoked' : ''}</div>
          </div>
          ${!current && !revoked ? `<button class="btn-ghost btn-sm" data-revoke="${esc(s.id)}">Revoke</button>` : ''}
        </div>
      `;
    }).join('');
    container.querySelectorAll('[data-revoke]').forEach(b => {
      b.addEventListener('click', async () => {
        b.disabled = true;
        try {
          await exec('SESSION.REVOKE', { session_id: b.dataset.revoke });
          await loadSessions();
          showAlert('session-alert', 'ok', 'Session revoked.');
        } catch (e) {
          showAlert('session-alert', 'err', e.message);
        } finally { b.disabled = false; }
      });
    });
  } catch (e) {
    $('session-count').textContent = '—';
    showAlert('session-alert', 'err', e.message);
  }
}

$('btn-revoke-all').addEventListener('click', async () => {
  if (!confirm('Revoke all sessions except this one?')) return;
  try {
    await exec('SESSION.REVOKE_ALL', {});
    await loadSessions();
    showAlert('session-alert', 'ok', 'Other sessions revoked.');
  } catch (e) {
    showAlert('session-alert', 'err', e.message);
  }
});

// ────────────────────────────────────────────────────────────────────
// Delete account
// ────────────────────────────────────────────────────────────────────
$('btn-delete-account').addEventListener('click', async () => {
  const confirmText = prompt('This is permanent. Type DELETE to confirm.');
  if (confirmText !== 'DELETE') return;
  try {
    await exec('USER.DELETE', { user_id: ME.id });
    sessionStorage.removeItem('bastionary_token');
    localStorage.removeItem('bastionary_token');
    alert('Account deleted.');
    location.href = '/';
  } catch (e) {
    showAlert('delete-alert', 'err', e.message);
  }
});

// ────────────────────────────────────────────────────────────────────
// Logout
// ────────────────────────────────────────────────────────────────────
$('btn-logout').addEventListener('click', async () => {
  try { await exec('AUTH.LOGOUT', {}); } catch (e) {}
  sessionStorage.removeItem('bastionary_token');
  localStorage.removeItem('bastionary_token');
  location.href = '/login';
});

// ────────────────────────────────────────────────────────────────────
// Passkeys
// ────────────────────────────────────────────────────────────────────
function b64url(buf) {
  return btoa(String.fromCharCode(...new Uint8Array(buf)))
    .replace(/\+/g, '-').replace(/\//g, '_').replace(/=/g, '');
}
function fromB64url(s) {
  s = s.replace(/-/g, '+').replace(/_/g, '/');
  const pad = s.length % 4 === 0 ? 0 : 4 - (s.length % 4);
  const b = atob(s + '='.repeat(pad));
  return Uint8Array.from(b, c => c.charCodeAt(0)).buffer;
}

async function loadPasskeys() {
  if (!TOKEN) return;
  try {
    const d = await exec('WEBAUTHN.LIST_CREDENTIALS', {});
    const creds = d.credentials || d.items || [];
    const list = $('passkey-list');
    if (creds.length === 0) {
      list.innerHTML = '<p class="muted text-sm">No passkeys registered yet.</p>';
      return;
    }
    list.innerHTML = creds.map(c => `
      <div class="flex items-center justify-between py-2 border-b border-white/5 last:border-0">
        <div>
          <div class="text-sm font-semibold">${esc(c.device_name || c.name || 'Passkey')}</div>
          <div class="mono text-xs muted">${esc(c.credential_id ? c.credential_id.slice(0,24)+'…' : c.id || '')}</div>
          ${c.created_at ? `<div class="text-xs muted">Added ${relTime(c.created_at)}</div>` : ''}
        </div>
        <button class="btn-danger" data-passkey-revoke="${esc(c.credential_id || c.id)}">Remove</button>
      </div>
    `).join('');
    list.querySelectorAll('[data-passkey-revoke]').forEach(el => {
      el.onclick = async () => {
        if (!confirm('Remove this passkey?')) return;
        try {
          await exec('WEBAUTHN.REVOKE', { credential_id: el.dataset.passkeyRevoke });
          await loadPasskeys();
        } catch (e) { showAlert('passkey-alert', 'err', e.message); }
      };
    });
  } catch (e) { showAlert('passkey-alert', 'err', 'Failed to load passkeys: ' + e.message); }
}

$('btn-add-passkey').addEventListener('click', async () => {
  if (!window.PublicKeyCredential) {
    showAlert('passkey-alert', 'err', 'Your browser does not support passkeys.');
    return;
  }
  try {
    const d = await exec('WEBAUTHN.REGISTER_OPTIONS', { rp_id: location.hostname, rp_name: 'Bastionary' });
    const opts = d.publicKey;
    // Decode base64url fields
    opts.challenge = fromB64url(opts.challenge);
    opts.user.id = fromB64url(opts.user.id);
    if (opts.excludeCredentials) {
      opts.excludeCredentials = opts.excludeCredentials.map(c => ({ ...c, id: fromB64url(c.id) }));
    }
    const cred = await navigator.credentials.create({ publicKey: opts });
    const name = prompt('Name this passkey (e.g. "MacBook Touch ID"):') || 'My passkey';
    const resp = cred.response;
    await exec('WEBAUTHN.REGISTER_VERIFY', {
      challenge_id: d.challenge_id,
      device_name: name,
      rp_id: location.hostname,
      rp_origin: location.origin,
      response: {
        id: cred.id,
        rawId: b64url(cred.rawId),
        type: cred.type,
        response: {
          clientDataJSON: b64url(resp.clientDataJSON),
          attestationObject: b64url(resp.attestationObject),
        },
      },
    });
    showAlert('passkey-alert', 'ok', 'Passkey added successfully!');
    await loadPasskeys();
  } catch (e) {
    if (e.name === 'NotAllowedError') return; // user cancelled
    showAlert('passkey-alert', 'err', e.message);
  }
});

// ────────────────────────────────────────────────────────────────────
// Init
// ────────────────────────────────────────────────────────────────────
if (TOKEN) {
  loadMe();
  loadSessions();
  loadPasskeys();
}
