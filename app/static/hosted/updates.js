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

function openModal(id) { document.getElementById(id).style.display = 'flex'; }
function closeModal(id) { document.getElementById(id).style.display = 'none'; }

function switchTab(name) {
  ['releases','rollout','delta'].forEach(t => {
    document.getElementById('tab-' + t).classList.remove('u-display-none');
    document.getElementById('tab-' + t).style.display = t === name ? '' : 'none';
  });
  document.querySelectorAll('.tab').forEach((b, i) => {
    b.classList.toggle('active', ['releases','rollout','delta'][i] === name);
  });
  if (name === 'releases') loadReleases();
}

async function checkUpdate() {
  const app_id = document.getElementById('check-app').value.trim();
  const current_version = document.getElementById('check-ver').value.trim();
  const platform = document.getElementById('check-plat').value;
  if (!app_id || !current_version) { alert('App ID and current version required.'); return; }
  const r = await cmd('UPDATE.CHECK', { app_id, current_version, platform });
  const el = document.getElementById('check-result');
  if (r.ok) {
    const d = r.data || {};
    if (d.update_available) {
      el.innerHTML = `
        <div class="notice notice-amber">
          <div class="u-font-weight-a84866">Update available: v${escH(d.latest_version)}</div>
          <div>${escH(d.release_notes || '')}</div>
          ${d.critical ? '<div class="u-margin-top-2c4ed7">⚠ Critical update</div>' : ''}
          ${/^https?:\/\//i.test(String(d.download_url || '')) ? `<div class="mt-2"><a class="u-color-854b99" href="${escH(d.download_url)}" target="_blank" rel="noopener noreferrer">Download</a></div>` : ''}
        </div>`;
    } else {
      el.innerHTML = '<div class="notice notice-green">Up to date. No new version available.</div>';
    }
  } else {
    el.innerHTML = `<div class="notice notice-red">${escH(r.error || 'Check failed')}</div>`;
  }
}

async function loadReleases() {
  // There's no LIST endpoint in the spec — use CHECK as a proxy or show empty state
  document.getElementById('releases-list').innerHTML = `
    <div class="u-padding-8de89a">
      <div class="muted u-font-size-8bf00c">Use "Check Update" above to query version state for a specific app+platform.</div>
      <div class="muted u-font-size-12px">Publishing new releases via the Publish Release button will appear here after a page reload once an UPDATE.LIST command is available.</div>
    </div>`;
}

async function publishRelease() {
  const app_id = document.getElementById('pub-app').value.trim();
  const version = document.getElementById('pub-ver').value.trim();
  const download_url = document.getElementById('pub-url').value.trim();
  if (!app_id || !version || !download_url) { alert('App ID, version, and URL are required.'); return; }

  const params = {
    app_id, version, download_url,
    rollout_percentage: parseInt(document.getElementById('pub-rollout').value) || 100,
    is_critical: document.getElementById('pub-critical').checked,
  };
  const plat = document.getElementById('pub-plat').value;
  if (plat) params.platform = plat;
  const sha = document.getElementById('pub-sha').value.trim();
  if (sha) params.checksum_sha256 = sha;
  const notes = document.getElementById('pub-notes').value.trim();
  if (notes) params.release_notes = notes;

  const r = await cmd('UPDATE.PUBLISH', params);
  const el = document.getElementById('publish-result');
  if (r.ok) {
    el.innerHTML = `<div class="notice notice-green">v${escH(version)} published successfully.</div>`;
    setTimeout(() => closeModal('publish-modal'), 1500);
  } else {
    el.innerHTML = `<div class="notice notice-red">${escH(r.error || 'Publish failed')}</div>`;
  }
}

async function setRollout() {
  const app_id = document.getElementById('ro-app').value.trim();
  const version = document.getElementById('ro-ver').value.trim();
  const rollout_percentage = parseInt(document.getElementById('ro-pct').value);
  if (!app_id || !version || isNaN(rollout_percentage)) { alert('All fields required.'); return; }
  const r = await cmd('UPDATE.SET_ROLLOUT', { app_id, version, rollout_percentage });
  const el = document.getElementById('rollout-result');
  el.innerHTML = r.ok
    ? `<div class="notice notice-green">Rollout set to ${rollout_percentage}%.</div>`
    : `<div class="notice notice-red">${escH(r.error || 'Failed')}</div>`;
}

async function getDelta() {
  const app_id = document.getElementById('delta-app').value.trim();
  const from_version = document.getElementById('delta-from').value.trim();
  const to_version = document.getElementById('delta-to').value.trim();
  if (!app_id || !from_version || !to_version) { alert('All fields required.'); return; }
  const r = await cmd('UPDATE.DELTA.GET', { app_id, from_version, to_version });
  const el = document.getElementById('delta-result');
  el.style.display = 'block';
  el.textContent = JSON.stringify(r.data || r, null, 2);
}

async function createDelta() {
  const app_id = document.getElementById('delta-app').value.trim();
  const from_version = document.getElementById('delta-from').value.trim();
  const to_version = document.getElementById('delta-to').value.trim();
  if (!app_id || !from_version || !to_version) { alert('All fields required.'); return; }
  const r = await cmd('UPDATE.DELTA.CREATE', { app_id, from_version, to_version });
  const el = document.getElementById('delta-result');
  el.style.display = 'block';
  el.textContent = JSON.stringify(r.data || r, null, 2);
}

Actions.register({
  openModal,
  closeModal,
  switchTab,
  checkUpdate,
  loadReleases,
  publishRelease,
  setRollout,
  getDelta,
  createDelta,
});

loadReleases();
