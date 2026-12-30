const TOKEN = sessionStorage.getItem('bastionary_token');

async function exec(command, params = {}) {
  const r = await fetch('/api/v1/execute', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json', 'Authorization': `Bearer ${TOKEN}` },
    body: JSON.stringify({ command, params })
  });
  const body = await r.json();
  if (!body.ok) throw new Error(body.error?.message || 'Command failed');
  return body.data;
}

function relTime(ts) {
  if (!ts) return '—';
  const d = Math.floor((Date.now() - new Date(ts)) / 1000);
  if (d < 60) return `${d}s ago`;
  if (d < 3600) return `${Math.floor(d/60)}m ago`;
  if (d < 86400) return `${Math.floor(d/3600)}h ago`;
  return `${Math.floor(d/86400)}d ago`;
}

function pill(text, cls) {
  return `<span class="pill pill-${cls}">${text}</span>`;
}

if (!TOKEN) {
  document.getElementById('auth-warn').innerHTML =
    `<div class="alert alert-err mb-6">Not authenticated. <a href="/login" class="underline">Log in</a> first.</div>`;
}

// ── State ────────────────────────────────────────────────────────────────────
let consentTypes = [];
let recordingCode = '';

// ── Load consent types ───────────────────────────────────────────────────────
async function loadTypes() {
  try {
    const d = await exec('CONSENT.LIST_TYPES', {});
    consentTypes = d.consent_types || [];
    renderTypes();
    const req = consentTypes.filter(t => t.required).length;
    document.getElementById('stat-types').textContent = consentTypes.length;
    document.getElementById('stat-required').textContent = req;
    document.getElementById('stat-optional').textContent = consentTypes.length - req;
  } catch(e) {
    document.getElementById('types-wrap').innerHTML = `<div class="alert alert-err">${escH(e.message)}</div>`;
  }
}

function renderTypes() {
  const wrap = document.getElementById('types-wrap');
  if (!consentTypes.length) {
    wrap.innerHTML = `<div class="empty-state">
      <svg width="48" height="48" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5" style="margin:0 auto 12px"><path d="M9 12l2 2 4-4M7.835 4.697a3.42 3.42 0 001.946-.806 3.42 3.42 0 014.438 0 3.42 3.42 0 001.946.806 3.42 3.42 0 013.138 3.138 3.42 3.42 0 00.806 1.946 3.42 3.42 0 010 4.438 3.42 3.42 0 00-.806 1.946 3.42 3.42 0 01-3.138 3.138 3.42 3.42 0 00-1.946.806 3.42 3.42 0 01-4.438 0 3.42 3.42 0 00-1.946-.806 3.42 3.42 0 01-3.138-3.138 3.42 3.42 0 00-.806-1.946 3.42 3.42 0 010-4.438 3.42 3.42 0 00.806-1.946 3.42 3.42 0 013.138-3.138z"/></svg>
      <div>No consent types defined</div>
      <div style="font-size:12px;margin-top:4px">Create your first consent type to start tracking</div>
    </div>`;
    return;
  }
  const rows = consentTypes.map(t => `
    <tr>
      <td>
        <div class="font-semibold text-sm text-white">${escH(t.name)}</div>
        <div class="mono text-xs text-white/40 mt-0.5">${escH(t.code)}</div>
      </td>
      <td class="text-xs muted max-w-[200px]">${escH(t.description || '—')}</td>
      <td><span class="text-xs mono text-white/60">v${escH(t.version || 1)}</span></td>
      <td>${t.required ? pill('required','amber') : pill('optional','gray')}</td>
      <td>
        <button class="btn-primary btn-sm" data-click="openRecord" data-args="${escH(JSON.stringify([t.code, t.name || '']))}">
          Record
        </button>
      </td>
    </tr>
  `).join('');
  wrap.innerHTML = `<div style="overflow-x:auto">
    <table class="tbl">
      <thead><tr><th>Type</th><th>Description</th><th>Version</th><th>Required</th><th></th></tr></thead>
      <tbody>${rows}</tbody>
    </table>
  </div>`;
}

// ── My consents ──────────────────────────────────────────────────────────────
async function loadMyConsents() {
  try {
    const d = await exec('CONSENT.GET_USER', {});
    const consents = d.consents || [];
    const granted = consents.filter(c => c.granted === true).length;
    document.getElementById('stat-granted').textContent = `${granted}/${consents.length}`;

    if (!consents.length) {
      document.getElementById('my-consents-wrap').innerHTML = `<div class="muted text-sm">No consent types available.</div>`;
      return;
    }
    document.getElementById('my-consents-wrap').innerHTML = consents.map(c => {
      const statusCls = c.granted === true ? 'consent-status-granted' : c.granted === false ? 'consent-status-denied' : 'consent-status-pending';
      const statusIcon = c.granted === true ? '✓' : c.granted === false ? '✗' : '○';
      const statusText = c.granted === true ? 'Granted' : c.granted === false ? 'Withdrawn' : 'Pending';
      const renewal = c.needs_renewal ? `<span class="pill pill-amber" style="font-size:9px">renewal needed</span>` : '';
      return `<div class="consent-card mb-2">
        <div class="flex items-start justify-between gap-2">
          <div>
            <div class="text-sm font-semibold flex items-center gap-2">
              ${escH(c.name)}
              ${c.required ? '<span class="pill pill-amber" style="font-size:9px">required</span>' : ''}
              ${renewal}
            </div>
            <div class="mono text-xs text-white/40 mt-0.5">${escH(c.consent_code)}</div>
          </div>
          <div class="text-sm font-bold ${statusCls} flex items-center gap-1 shrink-0">
            <span>${statusIcon}</span><span>${statusText}</span>
          </div>
        </div>
        ${c.last_updated ? `<div class="text-xs muted mt-1">Updated ${relTime(c.last_updated)}</div>` : ''}
      </div>`;
    }).join('');
  } catch(e) {
    document.getElementById('my-consents-wrap').innerHTML = `<div class="muted text-sm">${escH(e.message)}</div>`;
  }
}

// ── User consent lookup ────────────────────────────────────────────────────────
document.getElementById('btn-lookup').addEventListener('click', async () => {
  const uid = document.getElementById('lookup-uid').value.trim();
  if (!uid) return;
  const btn = document.getElementById('btn-lookup');
  btn.textContent = 'Looking up…'; btn.disabled = true;
  const wrap = document.getElementById('lookup-wrap');
  wrap.innerHTML = '';
  try {
    const d = await exec('CONSENT.GET_USER', { user_id: uid });
    const consents = d.consents || [];
    if (!consents.length) {
      wrap.innerHTML = `<div class="muted text-sm">No consent data for this user.</div>`;
      return;
    }
    wrap.innerHTML = consents.map(c => {
      const granted = c.granted === true;
      const denied = c.granted === false;
      const statusPill = granted ? pill('granted','green') : denied ? pill('withdrawn','red') : pill('pending','gray');
      const renewal = c.needs_renewal ? pill('renewal needed','amber') + ' ' : '';
      return `<div class="consent-card mb-2">
        <div class="flex items-center justify-between gap-2">
          <div>
            <div class="text-sm font-semibold">${escH(c.name)} <span class="mono text-xs text-white/40">v${escH(c.current_version||1)}</span></div>
            <div class="mt-1 flex items-center gap-1">${renewal}${statusPill}</div>
          </div>
          ${c.last_updated ? `<div class="text-xs muted">${relTime(c.last_updated)}</div>` : ''}
        </div>
      </div>`;
    }).join('');
  } catch(e) {
    wrap.innerHTML = `<div class="alert alert-err">${escH(e.message)}</div>`;
  } finally {
    btn.textContent = 'Look up'; btn.disabled = false;
  }
});

// ── Record consent modal ──────────────────────────────────────────────────────
function openRecord(code, name) {
  recordingCode = code;
  document.getElementById('record-type-name').textContent = name;
  document.getElementById('record-alert').innerHTML = '';
  document.getElementById('modal-record').classList.add('open');
}

async function doRecord(granted) {
  try {
    await exec('CONSENT.RECORD', { consent_code: recordingCode, granted });
    document.getElementById('record-alert').innerHTML =
      `<div class="alert alert-ok">${granted ? '✓ Consent granted.' : '✓ Consent withdrawn.'}</div>`;
    await loadMyConsents();
    setTimeout(() => document.getElementById('modal-record').classList.remove('open'), 1500);
  } catch(e) {
    document.getElementById('record-alert').innerHTML = `<div class="alert alert-err">${escH(e.message)}</div>`;
  }
}

document.getElementById('btn-record-grant').addEventListener('click', () => doRecord(true));
document.getElementById('btn-record-deny').addEventListener('click', () => doRecord(false));

// ── Create type modal ─────────────────────────────────────────────────────────
document.getElementById('btn-create-type').addEventListener('click', () => {
  document.getElementById('modal-type-title').textContent = 'New Consent Type';
  document.getElementById('type-code').value = '';
  document.getElementById('type-code').disabled = false;
  document.getElementById('type-name').value = '';
  document.getElementById('type-desc').value = '';
  document.getElementById('type-required').checked = false;
  document.getElementById('type-alert').innerHTML = '';
  document.getElementById('btn-do-type').textContent = 'Create Type';
  document.getElementById('modal-type').classList.add('open');
});

// Auto-slug code from name
document.getElementById('type-name').addEventListener('input', (e) => {
  if (!document.getElementById('type-code').disabled) {
    document.getElementById('type-code').value = e.target.value
      .toLowerCase().replace(/\s+/g,'_').replace(/[^a-z0-9_]/g,'');
  }
});

document.getElementById('btn-do-type').addEventListener('click', async () => {
  const code = document.getElementById('type-code').value.trim();
  const name = document.getElementById('type-name').value.trim();
  if (!code || !name) {
    document.getElementById('type-alert').innerHTML = `<div class="alert alert-err">Code and Name are required.</div>`;
    return;
  }
  const params = {
    code,
    name,
    description: document.getElementById('type-desc').value.trim(),
    required: document.getElementById('type-required').checked,
  };
  const btn = document.getElementById('btn-do-type');
  btn.disabled = true; btn.textContent = 'Creating…';
  document.getElementById('type-alert').innerHTML = '';
  try {
    await exec('CONSENT.CREATE_TYPE', params);
    document.getElementById('modal-type').classList.remove('open');
    document.getElementById('types-alert').innerHTML = `<div class="alert alert-ok">Consent type "${escH(name)}" created.</div>`;
    await loadTypes();
    await loadMyConsents();
    setTimeout(() => document.getElementById('types-alert').innerHTML = '', 4000);
  } catch(e) {
    document.getElementById('type-alert').innerHTML = `<div class="alert alert-err">${escH(e.message)}</div>`;
  } finally {
    btn.disabled = false; btn.textContent = 'Create Type';
  }
});

// ── Modal close handlers ──────────────────────────────────────────────────────
document.querySelectorAll('[data-close-modal]').forEach(btn => {
  btn.addEventListener('click', () => {
    document.getElementById(btn.dataset.closeModal)?.classList.remove('open');
  });
});
document.querySelectorAll('.modal-bg').forEach(bg => {
  bg.addEventListener('click', e => { if (e.target === bg) bg.classList.remove('open'); });
});
document.addEventListener('keydown', e => {
  if (e.key === 'Escape') document.querySelectorAll('.modal-bg.open').forEach(m => m.classList.remove('open'));
});

document.getElementById('btn-refresh-mine').addEventListener('click', loadMyConsents);

// ── OIDC Authorization Consent Flow ──────────────────────────────────────────
(function () {
  const QP = new URLSearchParams(window.location.search);
  if (QP.get('prompt') !== 'oidc') return;

  // Hide the admin management UI, show the OIDC overlay
  document.querySelector('.relative.z-10.max-w-\\[1280px\\]')?.classList.add('hide');
  const overlay = document.getElementById('oidc-overlay');
  overlay.classList.add('active');

  const clientId = QP.get('client_id') || '';
  const scope = QP.get('scope') || 'openid';
  const redirectUri = QP.get('redirect_uri') || '';
  const state = QP.get('state') || '';
  const nonce = QP.get('nonce') || '';
  const codeChallenge = QP.get('code_challenge') || '';
  const codeChallengeMethod = QP.get('code_challenge_method') || '';
  const responseType = QP.get('response_type') || 'code';

  // A browser arriving from another app is not signed in to this tab yet:
  // sign in first, then come straight back here.
  if (!TOKEN) {
    location.replace('/login?next=' + encodeURIComponent(location.pathname + location.search));
    return;
  }

  // Finish the authorization request with the tab's token. The server answers
  // with the app's redirect (code issued) or says consent is still needed.
  async function continueAuthorize() {
    const r = await fetch('/api/oidc/authorize', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json', 'Authorization': `Bearer ${TOKEN}` },
      body: JSON.stringify({ client_id: clientId, redirect_uri: redirectUri, scope,
        response_type: responseType, state: state || null, nonce: nonce || null,
        code_challenge: codeChallenge || null, code_challenge_method: codeChallengeMethod || null })
    });
    if (r.status === 401) {  // tab token expired: sign in again, then return here
      sessionStorage.removeItem('bastionary_token');
      location.replace('/login?next=' + encodeURIComponent(location.pathname + location.search));
      return new Promise(() => {});
    }
    const body = await r.json().catch(() => ({}));
    if (!body.ok) throw new Error(body.error?.message || 'Authorization failed');
    return body.data;
  }

  if (clientId && redirectUri) {
    continueAuthorize().then(d => {
      if (!d.consent_required) location.assign(d.redirect_to);
      else showApp(d.client_name);
    }).catch(e => {
      document.getElementById('oidc-alert').innerHTML =
        `<div class="alert alert-err">${escH(e.message)}</div>`;
    });
  }

  const SCOPE_DESCRIPTIONS = {
    openid:         { label: 'Verify your identity', icon: '🪪' },
    profile:        { label: 'Read your name and public profile info', icon: '👤' },
    email:          { label: 'Access your email address', icon: '✉️' },
    phone:          { label: 'Access your phone number', icon: '📱' },
    address:        { label: 'Access your address', icon: '📍' },
    offline_access: { label: 'Stay signed in (refresh tokens)', icon: '🔁' },
    'admin:read':   { label: 'Read admin data', icon: '🔐' },
    'admin:write':  { label: 'Write admin data', icon: '✏️' },
  };

  // Render scopes
  const scopesEl = document.getElementById('oidc-scopes');
  const scopeList = scope.split(' ').filter(Boolean);
  scopesEl.innerHTML = scopeList.map(s => {
    const info = SCOPE_DESCRIPTIONS[s] || { label: s, icon: '🔑' };
    return `<div class="scope-row">
      <span class="scope-icon" style="font-size:16px">${escH(info.icon)}</span>
      <span class="text-sm text-white/80">${escH(info.label)}</span>
    </div>`;
  }).join('');

  // The app's name arrives with the authorization answer below; until then
  // show its client id. No client_id means this is not a real request.
  function showApp(name) {
    document.getElementById('oidc-app-name').textContent = name || clientId || 'Unknown application';
    document.getElementById('oidc-app-icon').textContent = ((name || clientId || '?')[0] || '?').toUpperCase();
  }
  showApp(null);

  document.getElementById('oidc-requesting-as').textContent =
    TOKEN ? 'Your Bastionary account' : 'You are not signed in — please log in first.';

  // Approve
  document.getElementById('btn-oidc-approve').addEventListener('click', async () => {
    const btn = document.getElementById('btn-oidc-approve');
    btn.disabled = true; btn.textContent = 'Authorizing…';
    document.getElementById('oidc-alert').innerHTML = '';
    try {
      const r = await fetch('/api/oidc/consent', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json', 'Authorization': `Bearer ${TOKEN}` },
        body: JSON.stringify({ client_id: clientId, scope })
      });
      const body = await r.json();
      if (!body.ok && !r.ok) throw new Error(body.error?.message || 'Failed to grant consent');

      // The grant is stored: finish the authorization request.
      const d = await continueAuthorize();
      if (d.consent_required) throw new Error('Consent was not recorded; please try again');
      location.assign(d.redirect_to);
    } catch(e) {
      document.getElementById('oidc-alert').innerHTML =
        `<div class="alert alert-err">${escH(e.message)}</div>`;
      btn.disabled = false; btn.textContent = 'Allow Access';
    }
  });

  // Deny
  document.getElementById('btn-oidc-deny').addEventListener('click', () => {
    if (!clientId || !redirectUri) { history.back(); return; }
    const denyParams = new URLSearchParams({ client_id: clientId, redirect_uri: redirectUri });
    if (state) denyParams.set('state', state);
    window.location.href = `/api/oidc/consent/deny?${denyParams.toString()}`;
  });
})();

// ── Boot ──────────────────────────────────────────────────────────────────────
Actions.register({ openRecord });
loadTypes();
loadMyConsents();
