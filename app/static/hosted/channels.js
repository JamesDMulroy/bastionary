const API = '/api/v1/execute';
let token = sessionStorage.getItem('bastionary_token');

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

function switchTab(name) {
  ['email','sms'].forEach(t => {
    document.getElementById('tab-' + t).classList.remove('u-display-none');
    document.getElementById('tab-' + t).style.display = t === name ? '' : 'none';
  });
  document.querySelectorAll('.tab').forEach((b, i) => {
    b.classList.toggle('active', ['email','sms'][i] === name);
  });
  if (name === 'email') loadEmailProviders();
  if (name === 'sms') loadSmsProviders();
}

const PROV_COLORS = {
  smtp: '#f4a56a', sendgrid: '#22c55e', ses: '#f59e0b', mailgun: '#e8702a',
  twilio: '#ef4444', vonage: '#06b6d4', aws_sns: '#f97316',
};

function provCard(p) {
  const name = p.name || p.provider || p;
  const isDefault = p.is_default || p.default;
  const prov = Object.prototype.hasOwnProperty.call(PROV_COLORS, name) ? name : 'default';
  return `
    <div class="provider-row flex items-center gap-3">
      <div class="prov-icon u-prov-${prov}">${escH(String(name).substring(0,2).toUpperCase())}</div>
      <div class="u-flex-1">
        <div class="u-font-size-eb673e">${escH(name)}</div>
        ${p.configured !== undefined ? `<div class="muted u-font-size-11px">${p.configured ? 'Configured' : 'Not configured'}</div>` : ''}
      </div>
      ${isDefault ? '<span class="pill pill-green">Default</span>' : ''}
    </div>`;
}

async function loadEmailProviders() {
  const r = await cmd('EMAIL.LIST_PROVIDERS');
  if (!r.ok) { document.getElementById('email-providers').innerHTML = `<div class="notice notice-red">${escH(r.error)}</div>`; return; }
  const items = r.data?.providers || r.data || [];
  document.getElementById('email-providers').innerHTML = items.length
    ? items.map(p => provCard(p)).join('')
    : '<div class="muted u-font-size-13px">No providers configured</div>';
}

async function setEmailDefault() {
  const provider = document.getElementById('email-default-input').value.trim();
  if (!provider) { alert('Enter a provider name.'); return; }
  const r = await cmd('EMAIL.SET_DEFAULT_PROVIDER', { provider });
  document.getElementById('email-default-result').innerHTML = r.ok
    ? '<div class="notice notice-green">Default set.</div>'
    : `<div class="notice notice-red">${escH(r.error || 'Failed')}</div>`;
  if (r.ok) loadEmailProviders();
}

async function sendEmail() {
  const to = document.getElementById('em-to').value.trim();
  const subject = document.getElementById('em-subject').value.trim();
  const html = document.getElementById('em-html').value.trim();
  if (!to || !subject || !html) { alert('To, subject, and HTML body are required.'); return; }
  const params = { to, subject, html };
  const text = document.getElementById('em-text').value.trim();
  const from_addr = document.getElementById('em-from').value.trim();
  const provider = document.getElementById('em-provider').value.trim();
  if (text) params.text = text;
  if (from_addr) params.from_addr = from_addr;
  if (provider) params.provider = provider;
  const r = await cmd('EMAIL.SEND', params);
  document.getElementById('email-send-result').innerHTML = r.ok
    ? '<div class="notice notice-green">Email sent.</div>'
    : `<div class="notice notice-red">${escH(r.error || 'Failed')}</div>`;
}

async function loadSmsProviders() {
  const r = await cmd('SMS.LIST_PROVIDERS');
  const items = r.data?.providers || r.data || [];
  document.getElementById('sms-providers').innerHTML = items.length
    ? items.map(p => provCard(p)).join('')
    : '<div class="muted u-font-size-13px">No SMS providers configured</div>';
}

async function setSmsDefault() {
  const provider = document.getElementById('sms-default-input').value.trim();
  if (!provider) { alert('Enter a provider name.'); return; }
  const r = await cmd('SMS.SET_DEFAULT_PROVIDER', { provider });
  document.getElementById('sms-default-result').innerHTML = r.ok
    ? '<div class="notice notice-green">Default set.</div>'
    : `<div class="notice notice-red">${escH(r.error || 'Failed')}</div>`;
  if (r.ok) loadSmsProviders();
}

async function sendSms() {
  const to = document.getElementById('sms-to').value.trim();
  const message = document.getElementById('sms-msg').value.trim();
  if (!to || !message) { alert('To and message are required.'); return; }
  const params = { to, message };
  const provider = document.getElementById('sms-provider').value.trim();
  if (provider) params.provider = provider;
  const r = await cmd('SMS.SEND', params);
  document.getElementById('sms-send-result').innerHTML = r.ok
    ? '<div class="notice notice-green">SMS sent.</div>'
    : `<div class="notice notice-red">${escH(r.error || 'Failed')}</div>`;
}

loadEmailProviders();

Actions.register({ switchTab, loadEmailProviders, setEmailDefault, sendEmail, loadSmsProviders, setSmsDefault, sendSms });
