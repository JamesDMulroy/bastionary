const API = window.location.origin;
// Where to go after sign-in: a same-origin path from ?next=, else /account.
function nextPath() {
  const n = new URLSearchParams(window.location.search).get('next') || '';
  return /^\/(?![\/\\])[^\x00-\x1f]*$/.test(n) ? n : '/account';
}

// Already signed in in this tab and sent here to continue a sign-in request
// for another app (e.g. /consent?prompt=oidc...): go straight on.
if (sessionStorage.getItem('bastionary_token') && nextPath().startsWith('/consent?')) {
  window.location.replace(nextPath());
}

// Accessible ARIA tablist: roving tabindex + arrow/Home/End keys (WAI-ARIA Tabs pattern)
const tabs = Array.from(document.querySelectorAll('.tab'));

function activateTab(tab, setFocus) {
  tabs.forEach(function(t) {
    t.classList.remove('active');
    t.setAttribute('aria-selected', 'false');
    t.setAttribute('tabindex', '-1');
  });
  tab.classList.add('active');
  tab.setAttribute('aria-selected', 'true');
  tab.setAttribute('tabindex', '0');
  var pane = tab.dataset.pane;
  document.getElementById('login-pane').classList.toggle('hidden', pane !== 'login');
  document.getElementById('register-pane').classList.toggle('hidden', pane !== 'register');
  if (setFocus) { tab.focus(); }
}

tabs.forEach(function(tab, i) {
  tab.setAttribute('tabindex', i === 0 ? '0' : '-1');
  tab.addEventListener('click', function() { activateTab(tab, false); });
  tab.addEventListener('keydown', function(event) {
    var last = tabs.length - 1;
    if (event.key === 'ArrowRight' || event.key === 'ArrowDown') {
      event.preventDefault();
      activateTab(tabs[(i + 1) % tabs.length], true);
    } else if (event.key === 'ArrowLeft' || event.key === 'ArrowUp') {
      event.preventDefault();
      activateTab(tabs[(i - 1 + tabs.length) % tabs.length], true);
    } else if (event.key === 'Home') {
      event.preventDefault();
      activateTab(tabs[0], true);
    } else if (event.key === 'End') {
      event.preventDefault();
      activateTab(tabs[last], true);
    }
  });
});

let mfaToken = null;
function showMfaStep(token) {
  mfaToken = token;
  document.getElementById('login-pane').classList.add('hidden');
  document.getElementById('mfa-pane').classList.remove('hidden');
  document.getElementById('mfa-msg').innerHTML = alertHTML('info', 'Enter the code from your authenticator app.');
  document.getElementById('li-mfa-code').focus();
}

async function handleMfa(e) {
  e.preventDefault();
  const code = document.getElementById('li-mfa-code').value.trim();
  setBusy('mfa-submit', 'mfa-text', true);
  try {
    const r = await bxFetch(`${API}/api/auth/mfa/validate`, {
      method: 'POST', headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ mfa_token: mfaToken, code: code }),
    });
    const data = await bxJson(r);
    const d = data.data || data;
    if (!r.ok || data.ok === false || !d.access_token) {
      const err = (data.error && data.error.message) || 'That code did not work. Try again.';
      document.getElementById('mfa-msg').innerHTML = alertHTML('error', escT(err));
      return;
    }
    sessionStorage.setItem('bastionary_token', d.access_token);
    document.getElementById('mfa-msg').innerHTML = alertHTML('success', 'Welcome back. Redirecting...');
    setTimeout(function() { window.location.href = nextPath(); }, 800);
  } catch (err) {
    document.getElementById('mfa-msg').innerHTML = alertHTML('error', 'Network error: ' + escT(err.message));
  } finally {
    setBusy('mfa-submit', 'mfa-text', false, 'Verify');
  }
}

function setBusy(btnId, textId, busy, label) {
  const btn = document.getElementById(btnId);
  const txt = document.getElementById(textId);
  btn.disabled = busy;
  txt.innerHTML = busy ? '<span class="spinner"></span>' : label;
}

function escT(s) { return String(s == null ? '' : s).replace(/[&<>"']/g, c => '&#' + c.charCodeAt(0) + ';'); }
function alertHTML(kind, msg, extra) {
  return `<div class="alert alert-${kind}">${msg}${extra || ''}</div>`;
}

function riskPill(score, band) {
  if (band === undefined || band === null) return '';
  return `<span class="risk-pill risk-${String(band).replace(/[^a-z0-9_-]/gi, '')}">risk ${escT(score)} · ${escT(band)}</span>`;
}

async function handleLogin(e) {
  e.preventDefault();
  setBusy('li-submit', 'li-text', true, 'Sign in');
  const email = document.getElementById('li-email').value.trim();
  const password = document.getElementById('li-password').value;
  try {
    const r = await bxFetch(`${API}/api/auth/login`, {
      method: 'POST', headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ email, password }),
    });
    const data = await bxJson(r);
    if (!r.ok || data.ok === false) {
      const err = (data.error && data.error.message) || data.detail || 'Login failed';
      document.getElementById('li-msg').innerHTML = alertHTML('error', escT(typeof err === 'string' ? err : 'Request failed'));
      return;
    }
    const d = data.data || data;
    // step_up_reason 'high_risk' means the account has no MFA to step up to.
    if (d.adaptive_mfa_required || (d.mfa_required && d.step_up_reason === 'high_risk')) {
      document.getElementById('li-msg').innerHTML = alertHTML('info',
        escT(d.message || 'This sign-in looks unusual. Turn on two-factor sign-in, then try again.'));
      return;
    }
    if (d.mfa_required && d.mfa_token) {
      showMfaStep(d.mfa_token);
      return;
    }
    if (d.access_token) {
      sessionStorage.setItem('bastionary_token', d.access_token);
      document.getElementById('li-msg').innerHTML = alertHTML('success',
        `Welcome back. Redirecting…`, riskPill(d.risk_score, d.risk_band));
      setTimeout(() => { window.location.href = nextPath(); }, 800);
    }
  } catch (err) {
    document.getElementById('li-msg').innerHTML = alertHTML('error', `Network error: ${String(err.message).replace(/[&<>"']/g, c => '&#' + c.charCodeAt(0) + ';')}`);
  } finally {
    setBusy('li-submit', 'li-text', false, 'Sign in');
  }
}

async function handleRegister(e) {
  e.preventDefault();
  setBusy('re-submit', 're-text', true, 'Create account');
  const name = document.getElementById('re-name').value.trim();
  const email = document.getElementById('re-email').value.trim();
  const password = document.getElementById('re-password').value;
  try {
    const r = await bxFetch(`${API}/api/auth/register`, {
      method: 'POST', headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ username: name, email, password }),
    });
    const data = await bxJson(r);
    if (!r.ok || data.ok === false) {
      const err = (data.error && data.error.message) || data.detail || 'Registration failed';
      document.getElementById('re-msg').innerHTML = alertHTML('error', escT(typeof err === 'string' ? err : 'Request failed'));
      return;
    }
    document.getElementById('re-msg').innerHTML = alertHTML('success', 'Account created! Signing you in…');
    setTimeout(() => { window.location.href = '/login'; }, 1200);
  } catch (err) {
    document.getElementById('re-msg').innerHTML = alertHTML('error', `Network error: ${String(err.message).replace(/[&<>"']/g, c => '&#' + c.charCodeAt(0) + ';')}`);
  } finally {
    setBusy('re-submit', 're-text', false, 'Create account');
  }
}


async function execNoAuth(command, params) {
  const r = await bxFetch(API + '/api/v1/execute', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ command: command, params: params }) });
  const body = await bxJson(r);
  if (!r.ok || body.ok === false) throw new Error((body.error && (body.error.message || body.error)) || body.detail || 'Command failed');
  return body.data || {};
}

// WebAuthn base64url helpers (mirror of account.html). Convert ArrayBuffer to
// base64url text and back to an ArrayBuffer, matching the wire format the
// Bastionary backend expects for credential responses and challenges.
function b64url(buf) {
  // Encode an ArrayBuffer as a base64url string (no padding, URL-safe alphabet).
  return btoa(String.fromCharCode.apply(null, new Uint8Array(buf))).replace(/\+/g, '-').replace(/\//g, '_').replace(/=/g, '');
}

function fromB64url(s) {
  // Decode a base64url string back into an ArrayBuffer for navigator.credentials.
  s = s.replace(/-/g, '+').replace(/_/g, '/');
  var pad = s.length % 4 === 0 ? 0 : 4 - (s.length % 4);
  var b = atob(s + '='.repeat(pad));
  return Uint8Array.from(b, function(c) { return c.charCodeAt(0); }).buffer;
}

async function webauthnLogin() {
  if (!window.PublicKeyCredential) {
    document.getElementById('li-msg').innerHTML = alertHTML('error', 'Your browser does not support passkeys.');
    return;
  }
  const email = document.getElementById('li-email').value.trim();
  if (!email) {
    document.getElementById('li-msg').innerHTML = alertHTML('error', 'Enter your email, then choose Sign in with a passkey.');
    return;
  }
  try {
    setBusy('li-submit', 'li-text', true, 'Sign in');
    const d = await execNoAuth('WEBAUTHN.LOGIN_OPTIONS', { email: email });
    const opts = d.publicKey;
    opts.challenge = fromB64url(opts.challenge);
    if (opts.allowCredentials) opts.allowCredentials = opts.allowCredentials.map(function(c) { return Object.assign({}, c, { id: fromB64url(c.id) }); });
    const cred = await navigator.credentials.get({ publicKey: opts });
    const resp = cred.response;
    const verify = await execNoAuth('WEBAUTHN.LOGIN_VERIFY', { challenge_id: d.challenge_id, credential_id: cred.id, user_id: d.user_id, sign_in: true, response: { id: cred.id, rawId: b64url(cred.rawId), type: cred.type, response: { clientDataJSON: b64url(resp.clientDataJSON), authenticatorData: b64url(resp.authenticatorData), signature: b64url(resp.signature), userHandle: resp.userHandle ? b64url(resp.userHandle) : null } } });
    const token = verify.access_token;
    if (verify.mfa_required) {
      document.getElementById('li-msg').innerHTML = alertHTML('info', 'MFA required.');
    } else if (token) {
      sessionStorage.setItem('bastionary_token', token);
      document.getElementById('li-msg').innerHTML = alertHTML('success', 'Welcome back. Redirecting...');
      setTimeout(function() { window.location.href = nextPath(); }, 800);
    } else {
      document.getElementById('li-msg').innerHTML = alertHTML('error', 'Passkey verification did not return a session.');
    }
  } catch (e) {
    if (e.name === 'NotAllowedError') return;
    document.getElementById('li-msg').innerHTML = alertHTML('error', escT(e.message));
  } finally {
    setBusy('li-submit', 'li-text', false, 'Sign in');
  }
}

Actions.register({ handleLogin, handleMfa, handleRegister, webauthnLogin });

// Hide "Create account" when this server has public sign-up switched off.
bxFetch(`${API}/api/auth/login-options`).then(function(r) { return r.ok ? bxJson(r) : null; }).then(function(o) {
  if (o && o.registration === false) {
    var t = document.getElementById('register-tab');
    if (t) {
      t.remove();
      tabs.splice(tabs.indexOf(t), 1);
      activateTab(tabs[0], false);
    }
  }
}).catch(function() {});
