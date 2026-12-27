const API = window.location.origin;
function token() {
  return sessionStorage.getItem('bastionary_token');
}
async function cmd(command, params = {}) {
  const t = token();
  if (!t) throw new Error('Not signed in');
  const r = await fetch(`${API}/api/v1/execute`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json', 'Authorization': `Bearer ${t}` },
    body: JSON.stringify({ command, params }),
  });
  const d = await r.json();
  if (!r.ok || d.ok === false) throw new Error((d.error && d.error.message) || d.detail || 'API error');
  return d.data || d;
}

function fmtSize(bytes) {
  if (!bytes) return '—';
  if (bytes > 1e9) return (bytes / 1e9).toFixed(1) + ' GB';
  if (bytes > 1e6) return (bytes / 1e6).toFixed(1) + ' MB';
  return (bytes / 1e3).toFixed(0) + ' KB';
}

function platformIcon(p) {
  const icons = { windows: '🪟', macos: '🍎', linux: '🐧', android: '🤖', ios: '📱' };
  return icons[p?.toLowerCase()] || '📦';
}

async function loadDownloads() {
  const params = {};
  const app = document.getElementById('dl-app').value.trim();
  const version = document.getElementById('dl-version').value.trim();
  const platform = document.getElementById('dl-platform').value;
  if (app) params.app_slug = app;
  if (version) params.version = version;
  if (platform) params.platform = platform;

  const list = document.getElementById('dl-list');
  list.innerHTML = '<div class="text-white/40 text-sm col-span-2">Loading…</div>';
  try {
    const data = await cmd('DOWNLOAD.LIST', params);
    const items = data.downloads || data.items || (Array.isArray(data) ? data : []);
    if (!items.length) {
      list.innerHTML = '<div class="text-white/40 text-sm col-span-2">No downloads found.</div>';
      return;
    }
    list.innerHTML = items.map(d => `
      <div class="dl-card">
        <div class="flex items-start justify-between mb-2">
          <div>
            <div class="font-semibold">${platformIcon(d.platform)} ${escH(d.name || d.filename || d.id)}</div>
            <div class="text-xs text-white/50 mt-0.5">${escH(d.app_slug || '')} · v${escH(d.version || '?')}</div>
          </div>
          <div class="flex items-center gap-2">
            ${d.platform ? `<span class="pill pill-os">${escH(d.platform)}</span>` : ''}
            ${d.file_type ? `<span class="pill pill-type">${escH(d.file_type)}</span>` : ''}
          </div>
        </div>
        <div class="flex items-center justify-between mt-3">
          <span class="text-xs text-white/40 mono">${fmtSize(d.size_bytes)} · ${escH(d.downloads_count ?? 0)} downloads</span>
          <button class="btn btn-ghost text-xs py-1.5" data-click="setDownloadIdAndGet" data-args="${escH(JSON.stringify([d.id]))}">Get URL</button>
        </div>
      </div>`).join('');
  } catch (e) {
    list.innerHTML = `<div class="text-red-300 text-sm col-span-2">${escH(e.message)}</div>`;
  }
}

function setDownloadIdAndGet(id) {
  document.getElementById('get-id').value = id;
  getDownload();
}

async function getDownload() {
  const id = document.getElementById('get-id').value.trim();
  const license = document.getElementById('get-license').value.trim();
  const result = document.getElementById('get-result');
  const out = document.getElementById('get-out');
  const dlBtn = document.getElementById('dl-btn');
  if (!id) { alert('Download ID required'); return; }
  result.classList.remove('hidden');
  out.textContent = 'Getting URL…';
  dlBtn.classList.add('hidden');
  try {
    const params = { download_id: id };
    if (license) params.license_key = license;
    const data = await cmd('DOWNLOAD.GET', params);
    out.textContent = JSON.stringify(data, null, 2);
    const url = data.url || data.download_url;
    if (url) {
      dlBtn.classList.remove('hidden');
      dlBtn.dataset.downloadUrl = url;
    }
  } catch (e) { out.textContent = 'Error: ' + e.message; }
}

document.getElementById('dl-btn').addEventListener('click', function () {
  const url = this.dataset.downloadUrl;
  if (url) window.open(url, '_blank');
});

Actions.register({ loadDownloads, setDownloadIdAndGet, getDownload });

const t = token();
if (t) {
  try {
    const payload = JSON.parse(atob(t.split('.')[1]));
    const el = document.getElementById('nav-user');
    if (el) el.textContent = payload.sub || payload.email || '';
  } catch {}
}
