const API = '/api/v1/execute';
let token = sessionStorage.getItem('bastionary_token');
let currentEnforced = false;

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

function getOrgId() {
  const id = document.getElementById('org-id').value.trim();
  if (!id) { alert('Enter an Organization ID.'); return null; }
  return id;
}

async function loadOrgStatus() {
  const org_id = getOrgId();
  if (!org_id) return;
  const r = await cmd('SSO.ORG_STATUS', { org_id });
  const d = r.data || {};
  document.getElementById('status-section').classList.remove('u-display-none');
  document.getElementById('status-section').style.display = '';

  currentEnforced = d.require_sso || d.sso_required || false;
  updateToggleUI(currentEnforced);

  document.getElementById('st-required').textContent = currentEnforced ? 'Yes' : 'No';
  document.getElementById('st-provider').textContent = d.provider || d.connection_type || '—';
  document.getElementById('st-bypasses').textContent = d.bypass_count ?? d.bypasses?.length ?? '—';
}

function updateToggleUI(on) {
  const toggle = document.getElementById('enforce-toggle');
  const badge = document.getElementById('enforce-badge');
  toggle.innerHTML = '<div class="knob"></div>';
  toggle.className = 'big-toggle ' + (on ? 'on' : 'off');
  badge.textContent = on ? 'Enforced' : 'Disabled';
  badge.className = 'pill ' + (on ? 'pill-green' : 'pill-red');
}

async function toggleEnforcement() {
  const org_id = getOrgId();
  if (!org_id) return;
  const newVal = !currentEnforced;
  const r = await cmd('SSO.ENFORCE_ORG', { org_id, require_sso: newVal });
  const el = document.getElementById('enforce-result');
  if (r.ok) {
    currentEnforced = newVal;
    updateToggleUI(newVal);
    el.innerHTML = `<div class="notice ${newVal ? 'notice-green' : 'notice-amber'}">SSO enforcement ${newVal ? 'enabled' : 'disabled'} for this organization.</div>`;
  } else {
    el.innerHTML = `<div class="notice notice-red">${escH(r.error || 'Failed')}</div>`;
  }
}

async function toggleBypass(grant) {
  const mainOrg = getOrgId();
  const targetOrg = document.getElementById('bypass-org').value.trim() || mainOrg;
  if (!targetOrg) return;
  const r = await cmd('SSO.BYPASS_ORG', { org_id: targetOrg });
  document.getElementById('bypass-result').innerHTML = r.ok
    ? `<div class="notice notice-amber">${grant ? 'Bypass granted' : 'Bypass removed'} for org ${escH(targetOrg)}.</div>`
    : `<div class="notice notice-red">${escH(r.error || 'Failed')}</div>`;
}

async function loadGlobalStatus() {
  const org_id = getOrgId();
  if (!org_id) return;
  const r = await cmd('SSO.STATUS', { org_id });
  const el = document.getElementById('global-status');
  const d = r.data || {};
  el.innerHTML = `
    <div class="grid md:grid-cols-2 gap-4 mt-2">
      ${Object.entries(d).map(([k, v]) => `
        <div class="u-padding-0ebbfe">
          <div class="muted u-font-size-311a60">${escH(k)}</div>
          <div class="u-font-size-13px">${typeof v === 'boolean' ? (v ? '<span class="pill pill-green">Yes</span>' : '<span class="pill pill-red">No</span>') : escH(String(v))}</div>
        </div>`).join('')}
    </div>`;
}

Actions.register({ loadOrgStatus, toggleEnforcement, toggleBypass, loadGlobalStatus });
