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

let currentAppId = null;

async function loadApps() {
  const list = document.getElementById('app-list');
  list.innerHTML = '<div class="text-white/60 text-sm">Loading…</div>';
  try {
    const data = await cmd('APP.LIST');
    const apps = data.apps || data.items || (Array.isArray(data) ? data : []);
    if (!apps.length) { list.innerHTML = '<div class="text-white/60 text-sm">No apps registered.</div>'; return; }
    list.innerHTML = apps.map(a => `
      <div class="glass rounded-xl p-4 flex items-center justify-between gap-4 flex-wrap mb-2">
        <div class="space-y-1">
          <div class="font-semibold text-sm">${escH(a.name || a.slug)}</div>
          <div class="mono text-white/60">${escH(a.app_id || a.id)} ${a.slug ? '· ' + escH(a.slug) : ''}</div>
          ${(a.redirect_urls || a.redirect_uris || []).length > 0 ? `
            <div class="text-xs text-white/60">${escH((a.redirect_urls || a.redirect_uris || []).join(', '))}</div>` : ''}
        </div>
        <div class="flex gap-2">
          <button class="btn btn-ghost text-xs py-1.5" data-click="viewApp" data-args="${escH(JSON.stringify([a.app_id || a.id, a.name || '']))}">View</button>
          <button class="btn btn-ghost text-xs py-1.5" data-click="openUpdateModal" data-args="${escH(JSON.stringify([a.app_id || a.id, a.name || '', a.description || '', a.redirect_urls || a.redirect_uris || []]))}">Edit</button>
        </div>
      </div>`).join('');
  } catch (e) { list.innerHTML = `<div class="text-red-300 text-sm">${escH(e.message)}</div>`; }
}

async function viewApp(appId, name) {
  currentAppId = appId;
  const detail = document.getElementById('app-detail');
  document.getElementById('detail-name').textContent = name;
  document.getElementById('detail-id').textContent = appId;
  document.getElementById('detail-out').textContent = 'Loading…';
  document.getElementById('detail-msg').innerHTML = '';
  detail.classList.remove('hidden');
  detail.scrollIntoView({ behavior: 'smooth', block: 'start' });
  try {
    const data = await cmd('APP.GET', { app_id: appId });
    document.getElementById('detail-out').textContent = JSON.stringify(data, null, 2);
  } catch (e) { document.getElementById('detail-out').textContent = 'Error: ' + e.message; }
}

function closeDetail() {
  document.getElementById('app-detail').classList.add('hidden');
  currentAppId = null;
}

async function rotateKey() {
  if (!currentAppId) return;
  if (!confirm('Rotate the client secret for this app? Existing integrations will need to update their credentials.')) return;
  const msg = document.getElementById('detail-msg');
  msg.innerHTML = '<span class="text-white/60">Rotating…</span>';
  try {
    const data = await cmd('APP.ROTATE_KEY', { app_id: currentAppId });
    const newSecret = data.client_secret || data.secret || data.key;
    msg.innerHTML = newSecret
      ? `<span class="text-green-300">✓ New secret: <span class="mono text-sky-300">${escH(newSecret)}</span> — copy it now, it won't be shown again.</span>`
      : '<span class="text-green-300">✓ Key rotated.</span>';
  } catch (e) { msg.innerHTML = `<span class="text-red-300">✗ ${escH(e.message)}</span>`; }
}

async function deleteApp() {
  if (!currentAppId) return;
  if (!confirm(`Delete app ${currentAppId}? This cannot be undone.`)) return;
  const msg = document.getElementById('detail-msg');
  try {
    await cmd('APP.DELETE', { app_id: currentAppId });
    msg.innerHTML = '<span class="text-green-300">✓ App deleted.</span>';
    closeDetail();
    loadApps();
  } catch (e) { msg.innerHTML = `<span class="text-red-300">✗ ${escH(e.message)}</span>`; }
}

function openModal() {
  document.getElementById('register-modal').style.display = 'flex';
  document.getElementById('reg-name').value = '';
  document.getElementById('reg-slug').value = '';
  document.getElementById('reg-desc').value = '';
  document.getElementById('reg-redirects').value = '';
  document.getElementById('reg-msg').innerHTML = '';
}

function closeModal() { document.getElementById('register-modal').style.display = 'none'; }

async function registerApp() {
  const name = document.getElementById('reg-name').value.trim();
  const slug = document.getElementById('reg-slug').value.trim();
  const desc = document.getElementById('reg-desc').value.trim();
  const redirects = document.getElementById('reg-redirects').value.split('\n').map(s => s.trim()).filter(Boolean);
  const msg = document.getElementById('reg-msg');
  if (!name) { msg.innerHTML = '<span class="text-red-300">App name required</span>'; return; }
  msg.innerHTML = '<span class="text-white/60">Registering…</span>';
  try {
    const params = { name };
    if (slug) params.slug = slug;
    if (desc) params.description = desc;
    if (redirects.length) params.redirect_urls = redirects;
    const data = await cmd('APP.REGISTER', params);
    const secret = data.client_secret || data.secret;
    msg.innerHTML = secret
      ? `<span class="text-green-300">✓ Registered! Client ID: <span class="mono">${escH(data.app_id || data.id || data.client_id)}</span><br>Client Secret: <span class="mono text-sky-300">${escH(secret)}</span> — copy now.</span>`
      : '<span class="text-green-300">✓ App registered.</span>';
    loadApps();
  } catch (e) { msg.innerHTML = `<span class="text-red-300">✗ ${escH(e.message)}</span>`; }
}

function openUpdateModal(appId, name, desc, redirectUrls) {
  document.getElementById('upd-app-id').value = appId;
  document.getElementById('upd-name').value = name;
  document.getElementById('upd-desc').value = desc;
  document.getElementById('upd-redirects').value = (redirectUrls || []).join('\n');
  document.getElementById('upd-msg').innerHTML = '';
  document.getElementById('update-modal').style.display = 'flex';
}

function closeUpdateModal() { document.getElementById('update-modal').style.display = 'none'; }

async function updateApp() {
  const appId = document.getElementById('upd-app-id').value;
  const name = document.getElementById('upd-name').value.trim();
  const desc = document.getElementById('upd-desc').value.trim();
  const redirects = document.getElementById('upd-redirects').value.split('\n').map(s => s.trim()).filter(Boolean);
  const msg = document.getElementById('upd-msg');
  msg.innerHTML = '<span class="text-white/60">Saving…</span>';
  try {
    const params = { app_id: appId };
    if (name) params.name = name;
    if (desc) params.description = desc;
    if (redirects.length) params.redirect_urls = redirects;
    await cmd('APP.UPDATE', params);
    msg.innerHTML = '<span class="text-green-300">✓ Updated.</span>';
    loadApps();
  } catch (e) { msg.innerHTML = `<span class="text-red-300">✗ ${escH(e.message)}</span>`; }
}

document.addEventListener('DOMContentLoaded', loadApps);

const t = token();
if (t) {
  try {
    const payload = JSON.parse(atob(t.split('.')[1]));
    const el = document.getElementById('nav-user');
    if (el) el.textContent = payload.sub || payload.email || '';
  } catch {}
}

Actions.register({ loadApps, viewApp, closeDetail, rotateKey, deleteApp, openModal, closeModal, registerApp, openUpdateModal, closeUpdateModal, updateApp });
