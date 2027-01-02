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

const TAB_NAMES = ['emailotp','magiclink','sms','social','guest','par'];
function switchTab(name) {
  document.querySelectorAll('[id^="tab-"]').forEach(el => el.classList.add('hidden'));
  document.querySelectorAll('.tab').forEach((b, i) => b.classList.toggle('active', TAB_NAMES[i] === name));
  document.getElementById('tab-' + name).classList.remove('hidden');
}

// Email OTP
async function sendEmailOTP() {
  const email = document.getElementById('eotp-email').value.trim();
  const msg = document.getElementById('eotp-msg');
  if (!email) { msg.innerHTML = '<span class="text-red-300">Email required</span>'; return; }
  msg.innerHTML = '<span class="text-white/60">Sending…</span>';
  try {
    await cmd('EMAIL_OTP.SEND', { email });
    msg.innerHTML = '<span class="text-green-300">✓ OTP sent. Check email.</span>';
    document.getElementById('eotp-verify-email').value = email;
  } catch (e) { msg.innerHTML = `<span class="text-red-300">✗ ${escH(e.message)}</span>`; }
}

async function loginEmailOTP() {
  const email = document.getElementById('eotp-verify-email').value.trim();
  const code = document.getElementById('eotp-code').value.trim();
  const msg = document.getElementById('eotp-login-msg');
  const out = document.getElementById('eotp-out');
  if (!email || !code) { msg.innerHTML = '<span class="text-red-300">Email and code required</span>'; return; }
  msg.innerHTML = '<span class="text-white/60">Verifying…</span>';
  out.classList.add('hidden');
  try {
    const data = await cmd('EMAIL_OTP.LOGIN', { email, code });
    msg.innerHTML = '<span class="text-green-300">✓ Login successful.</span>';
    out.textContent = JSON.stringify(data, null, 2);
    out.classList.remove('hidden');
  } catch (e) { msg.innerHTML = `<span class="text-red-300">✗ ${escH(e.message)}</span>`; }
}

// Magic Link
async function sendMagicLink() {
  const email = document.getElementById('ml-email').value.trim();
  const msg = document.getElementById('ml-msg');
  if (!email) { msg.innerHTML = '<span class="text-red-300">Email required</span>'; return; }
  msg.innerHTML = '<span class="text-white/60">Sending…</span>';
  try {
    await cmd('MAGIC_LINK.SEND', { email });
    msg.innerHTML = '<span class="text-green-300">✓ Magic link sent.</span>';
  } catch (e) { msg.innerHTML = `<span class="text-red-300">✗ ${escH(e.message)}</span>`; }
}

async function verifyMagicLink() {
  const token = document.getElementById('ml-token').value.trim();
  const msg = document.getElementById('ml-verify-msg');
  const out = document.getElementById('ml-out');
  if (!token) { msg.innerHTML = '<span class="text-red-300">Token required</span>'; return; }
  msg.innerHTML = '<span class="text-white/60">Verifying…</span>';
  out.classList.add('hidden');
  try {
    const data = await cmd('MAGIC_LINK.VERIFY', { token });
    msg.innerHTML = '<span class="text-green-300">✓ Link verified.</span>';
    out.textContent = JSON.stringify(data, null, 2);
    out.classList.remove('hidden');
  } catch (e) { msg.innerHTML = `<span class="text-red-300">✗ ${escH(e.message)}</span>`; }
}

// SMS
function getPhone() { return document.getElementById('sms-phone').value.trim(); }
function getVerifyPhone() { return document.getElementById('sms-verify-phone').value.trim() || getPhone(); }

async function smsAuthSend() {
  const phone = getPhone();
  const msg = document.getElementById('sms-send-msg');
  if (!phone) { msg.innerHTML = '<span class="text-red-300">Phone required</span>'; return; }
  msg.innerHTML = '<span class="text-white/60">Sending…</span>';
  try {
    await cmd('SMS.AUTH.SEND_CODE', { phone });
    msg.innerHTML = '<span class="text-green-300">✓ Code sent (AUTH).</span>';
  } catch (e) { msg.innerHTML = `<span class="text-red-300">✗ ${escH(e.message)}</span>`; }
}

async function smsSendCode() {
  const phone = getPhone();
  const msg = document.getElementById('sms-send-msg');
  if (!phone) { msg.innerHTML = '<span class="text-red-300">Phone required</span>'; return; }
  msg.innerHTML = '<span class="text-white/60">Sending…</span>';
  try {
    await cmd('SMS.SEND_CODE', { phone_number: phone });
    msg.innerHTML = '<span class="text-green-300">✓ Code sent (general).</span>';
  } catch (e) { msg.innerHTML = `<span class="text-red-300">✗ ${escH(e.message)}</span>`; }
}

async function smsAuthVerify() {
  const phone = getVerifyPhone();
  const code = document.getElementById('sms-code').value.trim();
  const msg = document.getElementById('sms-verify-msg');
  const out = document.getElementById('sms-out');
  if (!phone || !code) { msg.innerHTML = '<span class="text-red-300">Phone and code required</span>'; return; }
  msg.innerHTML = '<span class="text-white/60">Verifying…</span>';
  try {
    const data = await cmd('SMS.AUTH.VERIFY_CODE', { phone, code });
    msg.innerHTML = '<span class="text-green-300">✓ Verified (AUTH).</span>';
    out.textContent = JSON.stringify(data, null, 2);
    out.classList.remove('hidden');
  } catch (e) { msg.innerHTML = `<span class="text-red-300">✗ ${escH(e.message)}</span>`; }
}

async function smsVerifyCode() {
  const phone = getVerifyPhone();
  const code = document.getElementById('sms-code').value.trim();
  const msg = document.getElementById('sms-verify-msg');
  const out = document.getElementById('sms-out');
  if (!phone || !code) { msg.innerHTML = '<span class="text-red-300">Phone and code required</span>'; return; }
  msg.innerHTML = '<span class="text-white/60">Verifying…</span>';
  try {
    const data = await cmd('SMS.VERIFY_CODE', { phone_number: phone, code });
    msg.innerHTML = '<span class="text-green-300">✓ Verified (general).</span>';
    out.textContent = JSON.stringify(data, null, 2);
    out.classList.remove('hidden');
  } catch (e) { msg.innerHTML = `<span class="text-red-300">✗ ${escH(e.message)}</span>`; }
}

async function smsAuthLogin() {
  const phone = document.getElementById('sms-login-phone').value.trim();
  const code = document.getElementById('sms-login-code').value.trim();
  const msg = document.getElementById('sms-login-msg');
  const out = document.getElementById('sms-out');
  if (!phone || !code) { msg.innerHTML = '<span class="text-red-300">Phone and code required</span>'; return; }
  msg.innerHTML = '<span class="text-white/60">Logging in…</span>';
  try {
    const data = await cmd('SMS.AUTH.LOGIN', { phone, code });
    msg.innerHTML = '<span class="text-green-300">✓ Logged in.</span>';
    out.textContent = JSON.stringify(data, null, 2);
    out.classList.remove('hidden');
  } catch (e) { msg.innerHTML = `<span class="text-red-300">✗ ${escH(e.message)}</span>`; }
}

// Social
async function getSocialAuthURL() {
  const provider = document.getElementById('social-provider').value;
  const redirect = document.getElementById('social-redirect').value.trim();
  const msg = document.getElementById('social-msg');
  if (!redirect) { msg.innerHTML = '<span class="text-red-300">Redirect URI required</span>'; return; }
  msg.innerHTML = '<span class="text-white/60">Getting URL…</span>';
  try {
    const data = await cmd('SOCIAL.AUTH_URL', { provider, redirect_uri: redirect });
    const url = data.url || data.auth_url || data.authorization_url || data;
    msg.innerHTML = '';
    document.getElementById('social-url').textContent = typeof url === 'string' ? url : JSON.stringify(url);
    document.getElementById('social-url-box').classList.remove('hidden');
    document.getElementById('cb-provider').value = provider;
    document.getElementById('cb-redirect').value = redirect;
  } catch (e) { msg.innerHTML = `<span class="text-red-300">✗ ${escH(e.message)}</span>`; }
}

function copyUrl(event) {
  navigator.clipboard.writeText(document.getElementById('social-url').textContent);
  const b = event.target;
  b.textContent = 'Copied!';
  setTimeout(() => b.textContent = 'Copy', 1500);
}

async function handleCallback() {
  const provider = document.getElementById('cb-provider').value;
  const code = document.getElementById('cb-code').value.trim();
  const redirect = document.getElementById('cb-redirect').value.trim();
  const msg = document.getElementById('cb-msg');
  const out = document.getElementById('cb-out');
  if (!code || !redirect) { msg.innerHTML = '<span class="text-red-300">Code and redirect URI required</span>'; return; }
  msg.innerHTML = '<span class="text-white/60">Exchanging…</span>';
  out.classList.add('hidden');
  try {
    const data = await cmd('SOCIAL.CALLBACK', { provider, code, redirect_uri: redirect });
    msg.innerHTML = '<span class="text-green-300">✓ Auth complete.</span>';
    out.textContent = JSON.stringify(data, null, 2);
    out.classList.remove('hidden');
  } catch (e) { msg.innerHTML = `<span class="text-red-300">✗ ${escH(e.message)}</span>`; }
}

// Guest
async function createGuest() {
  const msg = document.getElementById('guest-msg');
  const out = document.getElementById('guest-out');
  msg.innerHTML = '<span class="text-white/60">Creating…</span>';
  out.classList.add('hidden');
  try {
    const data = await cmd('GUEST.CREATE');
    const guestToken = data.guest_token || data.token || data.id;
    msg.innerHTML = '<span class="text-green-300">✓ Guest session created.</span>';
    out.textContent = JSON.stringify(data, null, 2);
    out.classList.remove('hidden');
    if (guestToken) document.getElementById('guest-token').value = guestToken;
  } catch (e) { msg.innerHTML = `<span class="text-red-300">✗ ${escH(e.message)}</span>`; }
}

async function convertGuest() {
  const guestToken = document.getElementById('guest-token').value.trim();
  const email = document.getElementById('guest-email').value.trim();
  const username = document.getElementById('guest-username').value.trim();
  const password = document.getElementById('guest-password').value;
  const display = document.getElementById('guest-display').value.trim();
  const msg = document.getElementById('convert-msg');
  const out = document.getElementById('convert-out');
  if (!guestToken || !email || !username || !password) {
    msg.innerHTML = '<span class="text-red-300">Guest token, email, username, and password required</span>'; return;
  }
  msg.innerHTML = '<span class="text-white/60">Converting…</span>';
  out.classList.add('hidden');
  try {
    const params = { guest_token: guestToken, email, username, password };
    if (display) params.display_name = display;
    const data = await cmd('GUEST.CONVERT', params);
    msg.innerHTML = '<span class="text-green-300">✓ Account created.</span>';
    out.textContent = JSON.stringify(data, null, 2);
    out.classList.remove('hidden');
  } catch (e) { msg.innerHTML = `<span class="text-red-300">✗ ${escH(e.message)}</span>`; }
}

// PAR
function fillRandom() {
  const rand = () => Math.random().toString(36).slice(2, 18);
  document.getElementById('par-state').value = rand();
  document.getElementById('par-nonce').value = rand();
  document.getElementById('par-challenge').value = rand() + rand();
}

async function createPAR() {
  const clientId = document.getElementById('par-client').value.trim();
  const responseType = document.getElementById('par-response-type').value;
  const redirect = document.getElementById('par-redirect').value.trim();
  const scope = document.getElementById('par-scope').value.trim();
  const state = document.getElementById('par-state').value.trim();
  const nonce = document.getElementById('par-nonce').value.trim();
  const challenge = document.getElementById('par-challenge').value.trim();
  const audience = document.getElementById('par-audience').value.trim();
  const msg = document.getElementById('par-msg');
  const result = document.getElementById('par-result');
  if (!clientId) { msg.innerHTML = '<span class="text-red-300">Client ID required</span>'; return; }
  msg.innerHTML = '<span class="text-white/60">Creating PAR request…</span>';
  result.classList.add('hidden');
  try {
    const params = { client_id: clientId, response_type: responseType };
    if (redirect) params.redirect_uri = redirect;
    if (scope) params.scope = scope;
    if (state) params.state = state;
    if (nonce) params.nonce = nonce;
    if (challenge) { params.code_challenge = challenge; params.code_challenge_method = 'S256'; }
    if (audience) params.audience = audience;
    const data = await cmd('PAR.CREATE', params);
    const uri = data.request_uri || data.uri || data;
    msg.innerHTML = `<span class="text-green-300">✓ PAR request created. Expires in ${escH(data.expires_in || 90)}s.</span>`;
    document.getElementById('par-uri').textContent = typeof uri === 'string' ? uri : JSON.stringify(uri);
    result.classList.remove('hidden');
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

Actions.register({ switchTab, sendEmailOTP, loginEmailOTP, sendMagicLink, verifyMagicLink,
  smsAuthSend, smsSendCode, smsAuthVerify, smsVerifyCode, smsAuthLogin, getSocialAuthURL,
  copyUrl, handleCallback, createGuest, convertGuest, fillRandom, createPAR });
