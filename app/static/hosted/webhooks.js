// ────────────────────────────────────────────────────────────────────
const API = location.origin;
let TOKEN = sessionStorage.getItem('bastionary_token') || '';

const EVENT_CATALOG = [
  'user.created', 'user.updated', 'user.deleted',
  'session.created', 'session.revoked',
  'mfa.enabled', 'mfa.disabled',
  'license.issued', 'license.revoked',
  'flow.denied', 'flow.mfa_required',
];

let STATE = { endpoints: [], deliveries: [], selectedEvents: new Set() };

function $(id) { return document.getElementById(id); }
function esc(s) { return String(s == null ? '' : s).replace(/[&<>"']/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c])); }
function relTime(iso) {
  if (!iso) return '';
  const diff = (Date.now() - new Date(iso).getTime()) / 1000;
  if (diff < 60)      return Math.max(0, Math.floor(diff)) + 's ago';
  if (diff < 3600)    return Math.floor(diff / 60) + 'm ago';
  if (diff < 86400)   return Math.floor(diff / 3600) + 'h ago';
  return Math.floor(diff / 86400) + 'd ago';
}
function randomSecret() {
  const a = new Uint8Array(24);
  crypto.getRandomValues(a);
  return 'whsec_' + [...a].map(b => b.toString(16).padStart(2, '0')).join('');
}

async function exec(command, params = {}) {
  if (!TOKEN) throw new Error('Not signed in');
  const r = await fetch(`${API}/api/v1/execute`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json', Authorization: `Bearer ${TOKEN}` },
    body: JSON.stringify({ command, params }),
  });
  const body = await r.json();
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

if (!TOKEN) {
  $('auth-warn').innerHTML = `<div class="alert alert-err">You're not signed in. <a href="/login" class="underline">Sign in</a> to manage webhooks.</div>`;
}

// ────────────────────────────────────────────────────────────────────
// Endpoints
// ────────────────────────────────────────────────────────────────────
async function loadEndpoints() {
  try {
    const d = await exec('WEBHOOK.LIST', {});
    STATE.endpoints = d.endpoints || d.items || [];
    renderEndpoints();
  } catch (e) {
    $('ep-count').textContent = '—';
    showAlert('ep-alert', 'err', e.message);
  }
}

function renderEndpoints() {
  const eps = STATE.endpoints;
  $('ep-count').textContent = `${eps.length} endpoint${eps.length === 1 ? '' : 's'}`;
  const list = $('ep-list');
  if (!eps.length) {
    list.innerHTML = '<div class="muted text-sm">No endpoints yet. Click <b>Add endpoint</b> to register one.</div>';
    return;
  }
  list.innerHTML = eps.map(ep => {
    const active = ep.active !== false;
    const events = (ep.events || []).map(e => `<span class="pill pill-purple">${esc(e)}</span>`).join(' ');
    return `
      <div class="ep">
        <div class="flex items-start justify-between gap-3">
          <div class="flex-1 min-w-0">
            <div class="ep-url">${esc(ep.url || '')}</div>
            <div class="mt-2 flex flex-wrap gap-1.5">${events || '<span class="muted text-xs">no events</span>'}</div>
          </div>
          <div class="flex flex-col items-end gap-2">
            <span class="pill ${active ? 'pill-green' : 'pill-amber'}">${active ? 'active' : 'paused'}</span>
            <div class="flex gap-2">
              <button class="btn-ghost btn-sm" data-toggle="${esc(ep.id)}" data-active="${active ? '1' : '0'}">${active ? 'Pause' : 'Resume'}</button>
              <button class="btn-danger btn-sm" data-delete="${esc(ep.id)}">Delete</button>
            </div>
          </div>
        </div>
      </div>
    `;
  }).join('');

  list.querySelectorAll('[data-toggle]').forEach(btn => {
    btn.addEventListener('click', async () => {
      btn.disabled = true;
      try {
        const id = btn.dataset.toggle;
        const wasActive = btn.dataset.active === '1';
        await exec(wasActive ? 'WEBHOOK.PAUSE' : 'WEBHOOK.RESUME', { endpoint_id: id });
        await loadEndpoints();
        showAlert('ep-alert', 'ok', wasActive ? 'Endpoint paused.' : 'Endpoint resumed.');
      } catch (e) {
        showAlert('ep-alert', 'err', e.message);
      } finally { btn.disabled = false; }
    });
  });
  list.querySelectorAll('[data-delete]').forEach(btn => {
    btn.addEventListener('click', async () => {
      if (!confirm('Delete this endpoint? In-flight deliveries will stop.')) return;
      btn.disabled = true;
      try {
        await exec('WEBHOOK.DELETE', { endpoint_id: btn.dataset.delete });
        await loadEndpoints();
        await loadDeliveries();
        showAlert('ep-alert', 'ok', 'Endpoint deleted.');
      } catch (e) {
        showAlert('ep-alert', 'err', e.message);
      } finally { btn.disabled = false; }
    });
  });
}

// ────────────────────────────────────────────────────────────────────
// Deliveries
// ────────────────────────────────────────────────────────────────────
async function loadDeliveries() {
  try {
    const d = await exec('WEBHOOK.DELIVERIES', { limit: 20 });
    STATE.deliveries = d.deliveries || d.items || [];
    renderDeliveries();
  } catch (e) {
    /* ignore — endpoints may not exist */
  }
}

function renderDeliveries() {
  const dels = STATE.deliveries;
  const list = $('del-list');
  if (!dels.length) {
    list.innerHTML = '<div class="muted text-sm">No deliveries yet. Attempts will appear here once events fire.</div>';
    return;
  }
  list.innerHTML = dels.map(d => {
    const status = (d.status || d.result || '').toLowerCase();
    const ok = status === 'success' || status === 'delivered' || d.status_code === 200;
    const pend = status === 'pending' || status === 'retrying';
    const dotCls = ok ? '' : (pend ? 'pend' : 'err');
    const code = d.status_code || d.http_status || (ok ? 200 : '—');
    return `
      <div class="del-row">
        <div class="del-dot ${dotCls}"></div>
        <div class="mono text-white/85 truncate">${esc(d.event || d.event_type || 'event')}</div>
        <div class="muted mono">${esc(String(code))}</div>
        <div class="muted">${esc(relTime(d.created_at || d.attempted_at))}</div>
      </div>
    `;
  }).join('');
}

// ────────────────────────────────────────────────────────────────────
// Add-endpoint modal
// ────────────────────────────────────────────────────────────────────
function renderEventChips() {
  const box = $('evt-chips');
  box.innerHTML = EVENT_CATALOG.map(e =>
    `<span class="evt-chip ${STATE.selectedEvents.has(e) ? 'on' : ''}" data-evt="${esc(e)}">${esc(e)}</span>`
  ).join('');
  box.querySelectorAll('[data-evt]').forEach(chip => {
    chip.addEventListener('click', () => {
      const evt = chip.dataset.evt;
      if (STATE.selectedEvents.has(evt)) STATE.selectedEvents.delete(evt);
      else STATE.selectedEvents.add(evt);
      chip.classList.toggle('on');
    });
  });
}

function openModal() {
  STATE.selectedEvents = new Set();
  $('f-url').value = '';
  $('f-secret').value = randomSecret();
  $('modal-alert').innerHTML = '';
  renderEventChips();
  $('modal').classList.add('open');
  setTimeout(() => $('f-url').focus(), 50);
}
function closeModal() { $('modal').classList.remove('open'); }

$('btn-add').addEventListener('click', openModal);
$('btn-close-modal').addEventListener('click', closeModal);
$('btn-cancel-add').addEventListener('click', closeModal);
$('btn-rotate-secret').addEventListener('click', () => { $('f-secret').value = randomSecret(); });

$('btn-submit-add').addEventListener('click', async () => {
  const url = $('f-url').value.trim();
  const secret = $('f-secret').value.trim();
  const events = [...STATE.selectedEvents];
  if (!url || !/^https?:\/\//.test(url)) { showAlert('modal-alert', 'err', 'Enter a valid http(s) URL.'); return; }
  if (!events.length) { showAlert('modal-alert', 'err', 'Pick at least one event.'); return; }
  const btn = $('btn-submit-add');
  btn.disabled = true;
  try {
    await exec('WEBHOOK.REGISTER', { url, secret, events });
    showAlert('modal-alert', 'ok', 'Endpoint registered. Save your secret somewhere safe!');
    setTimeout(() => { closeModal(); loadEndpoints(); }, 800);
  } catch (e) {
    showAlert('modal-alert', 'err', e.message);
  } finally {
    btn.disabled = false;
  }
});

// ────────────────────────────────────────────────────────────────────
// Signature verifier
// ────────────────────────────────────────────────────────────────────
$('btn-verify').addEventListener('click', async () => {
  const payload = $('sv-payload').value;
  const signature = $('sv-signature').value.trim();
  const secret = $('sv-secret').value.trim();
  if (!payload || !signature || !secret) { showAlert('sv-alert', 'err', 'All three fields required.'); return; }
  try {
    const d = await exec('WEBHOOK.SIGNATURE.VERIFY', { payload, signature, secret });
    if (d.valid) showAlert('sv-alert', 'ok', 'Signature is VALID. This payload came from Bastionary.');
    else showAlert('sv-alert', 'err', 'Signature INVALID. Reject this request.');
  } catch (e) {
    showAlert('sv-alert', 'err', e.message);
  }
});

// ────────────────────────────────────────────────────────────────────
$('btn-refresh').addEventListener('click', () => { loadEndpoints(); loadDeliveries(); });
document.addEventListener('keydown', e => { if (e.key === 'Escape') closeModal(); });

if (TOKEN) {
  loadEndpoints();
  loadDeliveries();
  setInterval(loadDeliveries, 30000);
}
