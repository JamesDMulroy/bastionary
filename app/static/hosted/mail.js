const API = window.location.origin;
const MOBILE_REDIRECT = 'bastionary-mail://auth';
// offline_access lets the clients refresh their session instead of signing in again every hour.
const MAIL_SCOPES = 'openid email profile offline_access';

function token() {
  return sessionStorage.getItem('bastionary_token');
}

function show(text) {
  document.getElementById('mail-result').classList.remove('hidden');
  document.getElementById('mail-out').textContent = text;
}

function fillSettings() {
  document.getElementById('mail-issuer').textContent = API;
  document.getElementById('mail-discovery').textContent = `${API}/.well-known/openid-configuration`;
  document.getElementById('mail-authorize').textContent = `${API}/api/oidc/authorize`;
  document.getElementById('mail-token').textContent = `${API}/api/oidc/token`;
}

function mailOrigin(raw) {
  const url = new URL(raw.trim());
  const loopback = ['localhost', '127.0.0.1', '[::1]'].includes(url.hostname);
  if (url.protocol !== 'https:' && !loopback) {
    throw new Error('Use an https:// address (http only for localhost).');
  }
  return url.origin;
}

async function register(body) {
  const t = token();
  if (!t) throw new Error('Sign in as a superadmin first.');
  const r = await bxFetch(`${API}/api/oidc/register`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json', 'Authorization': `Bearer ${t}` },
    body: JSON.stringify(body),
  });
  const d = await bxJson(r).catch(() => ({}));
  if (!r.ok || d.ok === false) throw new Error((d.error && d.error.message) || d.detail || `HTTP ${r.status}`);
  return d.data || d;
}

async function registerMailClients(event) {
  if (event) event.preventDefault();
  try {
    const origin = mailOrigin(document.getElementById('mail-host').value);
    const web = await register({
      client_name: 'Bastionary Mail (web)',
      redirect_uris: [`${origin}/api/auth/callback`],
      scopes: MAIL_SCOPES,
    });
    const mobile = await register({
      client_name: 'Bastionary Mail (mobile)',
      redirect_uris: [MOBILE_REDIRECT],
      scopes: MAIL_SCOPES,
      token_endpoint_auth_method: 'none',
    });
    show([
      '# mail server (/etc/bastionary-mail.env)',
      `MAILSERVER_OIDC_ISSUER=${API}`,
      `MAILSERVER_OIDC_AUDIENCE=${web.client_id},${mobile.client_id}`,
      '',
      '# web client (apps/web/.env.local)',
      `BASTIONARY_OIDC_ISSUER=${API}`,
      `BASTIONARY_OIDC_CLIENT_ID=${web.client_id}`,
      `BASTIONARY_OIDC_CLIENT_SECRET=${web.client_secret || ''}`,
      `NEXT_PUBLIC_BASTIONARY_OIDC_ISSUER=${API}`,
      `NEXT_PUBLIC_BASTIONARY_OIDC_CLIENT_ID=${web.client_id}`,
      '',
      '# phone app (apps/mobile/.env)',
      `EXPO_PUBLIC_BASTIONARY_OIDC_CLIENT_ID=${mobile.client_id}`,
      `EXPO_PUBLIC_BASTIONARY_OIDC_AUTHORIZE_ENDPOINT=${API}/api/oidc/authorize`,
      `EXPO_PUBLIC_BASTIONARY_OIDC_TOKEN_ENDPOINT=${API}/api/oidc/token`,
      '',
      'Copy the secret now: it is not shown again.',
    ].join('\n'));
  } catch (e) {
    show(`Error: ${e.message}`);
  }
}

fillSettings();
Actions.register({ registerMailClients });
