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

function scopePills(scopes) {
  const colors = ['purple','blue','teal','amber'];
  return (scopes || []).map((s,i) => `<span class="pill pill-${colors[i%colors.length]}" style="font-size:9px">${escH(s)}</span>`).join(' ');
}

// ── Auth guard ──────────────────────────────────────────────────────────────
if (!TOKEN) {
  document.getElementById('auth-warn').innerHTML =
    `<div class="alert alert-err mb-6">Not authenticated. <a href="/login" class="underline">Log in</a> first.</div>`;
}

// ── State ───────────────────────────────────────────────────────────────────
let clients = [];
let issuingClientId = null;

// ── Load clients ────────────────────────────────────────────────────────────
async function loadClients() {
  try {
    const d = await exec('MCP.CLIENT.LIST', {});
    clients = d.clients || [];
    renderClients();
    updateStats();
  } catch(e) {
    document.getElementById('clients-wrap').innerHTML =
      `<div class="alert alert-err">${escH(e.message)}</div>`;
  }
}

function renderClients() {
  const wrap = document.getElementById('clients-wrap');
  if (!clients.length) {
    wrap.innerHTML = `<div class="empty-state">
      <svg width="48" height="48" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5"><rect x="2" y="3" width="20" height="14" rx="2"/><path d="M8 21h8M12 17v4"/></svg>
      <div>No clients registered yet</div>
      <div style="font-size:12px;margin-top:4px">Register your first MCP client to get started</div>
    </div>`;
    return;
  }
  const rows = clients.map(c => `
    <tr>
      <td>
        <div class="font-semibold text-sm text-white">${escH(c.name)}</div>
        ${c.description ? `<div class="muted text-xs mt-0.5">${escH(c.description)}</div>` : ''}
      </td>
      <td class="mono">${escH(c.client_id || '—')}</td>
      <td>${scopePills(c.allowed_scopes)}</td>
      <td>${pill(c.is_active ? 'active' : 'revoked', c.is_active ? 'green' : 'red')}</td>
      <td class="muted text-xs">${relTime(c.created_at)}</td>
      <td>
        <div class="flex gap-2 items-center">
          ${c.is_active ? `<button class="btn-ghost btn-sm" data-click="openIssue" data-args="${escH(JSON.stringify([c.id, c.client_id, c.name||'']))}">Issue Token</button>` : ''}
          ${c.is_active ? `<button class="btn-danger" data-click="revokeClient" data-args="${escH(JSON.stringify([c.client_id]))}">Revoke</button>` : ''}
        </div>
      </td>
    </tr>
  `).join('');
  wrap.innerHTML = `<div style="overflow-x:auto">
    <table class="tbl">
      <thead><tr>
        <th>Name</th><th>Client ID</th><th>Scopes</th><th>Status</th><th>Created</th><th></th>
      </tr></thead>
      <tbody>${rows}</tbody>
    </table>
  </div>`;
}

function updateStats() {
  const active = clients.filter(c => c.is_active).length;
  const scopes = new Set(clients.flatMap(c => c.allowed_scopes || [])).size;
  document.getElementById('stat-total').textContent = clients.length;
  document.getElementById('stat-active').textContent = active;
  document.getElementById('stat-scopes').textContent = scopes || '—';
}

// ── Load tokens ──────────────────────────────────────────────────────────────
async function loadTokens() {
  try {
    const d = await exec('MCP.TOKEN.LIST', {});
    const tokens = d.tokens || [];
    document.getElementById('stat-tokens').textContent = tokens.filter(t => t.is_active !== false).length;
    const wrap = document.getElementById('tokens-wrap');
    if (!tokens.length) {
      wrap.innerHTML = `<div class="muted text-sm">No active tokens</div>`;
      return;
    }
    wrap.innerHTML = tokens.slice(0,8).map(t => `
      <div class="flex items-start justify-between gap-2 py-2 border-b border-white/5 last:border-0">
        <div>
          <div class="mono text-xs text-purple-300">${escH(String(t.token || t.id || '').slice(0,20))}…</div>
          <div class="muted text-xs mt-0.5">${t.client_id ? escH(String(t.client_id).slice(0,16))+'…' : ''} · ${relTime(t.created_at)}</div>
        </div>
        ${t.id ? `<button class="btn-danger" style="padding:4px 8px;font-size:11px" data-click="revokeToken" data-args="${escH(JSON.stringify([t.id]))}">Revoke</button>` : ''}
      </div>
    `).join('') + (tokens.length > 8 ? `<div class="muted text-xs mt-2">+${tokens.length-8} more</div>` : '');
  } catch(e) {
    document.getElementById('tokens-wrap').innerHTML = `<div class="muted text-sm">${escH(e.message)}</div>`;
  }
}

// ── Revoke client ─────────────────────────────────────────────────────────────
async function revokeClient(clientId) {
  if (!confirm(`Revoke client ${clientId}? All tokens issued to this client will be invalidated.`)) return;
  try {
    await exec('MCP.CLIENT.REVOKE', { client_id: clientId });
    document.getElementById('clients-alert').innerHTML = `<div class="alert alert-ok">Client revoked.</div>`;
    await loadClients();
    setTimeout(() => document.getElementById('clients-alert').innerHTML = '', 4000);
  } catch(e) {
    document.getElementById('clients-alert').innerHTML = `<div class="alert alert-err">${escH(e.message)}</div>`;
  }
}

// ── Revoke token ──────────────────────────────────────────────────────────────
async function revokeToken(tokenId) {
  try {
    await exec('MCP.TOKEN.REVOKE', { token_id: tokenId });
    await loadTokens();
  } catch(e) {
    alert(e.message);
  }
}

// ── Issue token ───────────────────────────────────────────────────────────────
function openIssue(id, clientId, name) {
  issuingClientId = clientId;
  document.getElementById('issue-client-name').textContent = name;
  document.getElementById('issue-scopes').value = '';
  document.getElementById('issue-alert').innerHTML = '';
  document.getElementById('issued-token-wrap').classList.add('hide');
  document.getElementById('modal-issue').classList.add('open');
}

document.getElementById('btn-do-issue').addEventListener('click', async () => {
  const scopeStr = document.getElementById('issue-scopes').value.trim();
  const params = { client_id: issuingClientId };
  if (scopeStr) params.scopes = scopeStr.split(/\s+/);
  const btn = document.getElementById('btn-do-issue');
  btn.disabled = true; btn.textContent = 'Issuing…';
  document.getElementById('issue-alert').innerHTML = '';
  try {
    const d = await exec('MCP.TOKEN.ISSUE', params);
    const tok = d.token || d.access_token || JSON.stringify(d);
    document.getElementById('issued-token-val').textContent = tok;
    document.getElementById('issued-token-wrap').classList.remove('hide');
    await loadTokens();
  } catch(e) {
    document.getElementById('issue-alert').innerHTML = `<div class="alert alert-err">${escH(e.message)}</div>`;
  } finally {
    btn.disabled = false; btn.textContent = 'Issue Token';
  }
});

document.getElementById('btn-copy-issued').addEventListener('click', () => {
  const val = document.getElementById('issued-token-val').textContent;
  navigator.clipboard.writeText(val).then(() => {
    document.getElementById('btn-copy-issued').textContent = 'Copied!';
    setTimeout(() => document.getElementById('btn-copy-issued').textContent = 'Copy Token', 2000);
  });
});

// ── Verify token ──────────────────────────────────────────────────────────────
document.getElementById('btn-verify').addEventListener('click', async () => {
  const tok = document.getElementById('verify-input').value.trim();
  if (!tok) return;
  const btn = document.getElementById('btn-verify');
  btn.textContent = 'Verifying…'; btn.disabled = true;
  document.getElementById('verify-result').innerHTML = '';
  try {
    const d = await exec('MCP.TOKEN.VERIFY', { token: tok });
    const valid = d.valid !== false;
    document.getElementById('verify-result').innerHTML = valid
      ? `<div class="alert alert-ok">
          <div class="font-semibold mb-1">✓ Valid token</div>
          ${d.client_id ? `<div class="text-xs mono">${escH(d.client_id)}</div>` : ''}
          ${d.scopes ? `<div class="text-xs mt-1">${escH([].concat(d.scopes||[]).join(', '))}</div>` : ''}
          ${d.expires_at ? `<div class="text-xs mt-1 opacity-70">Expires: ${new Date(d.expires_at).toLocaleString()}</div>` : ''}
        </div>`
      : `<div class="alert alert-err">✗ Invalid or expired token</div>`;
  } catch(e) {
    document.getElementById('verify-result').innerHTML = `<div class="alert alert-err">✗ ${escH(e.message)}</div>`;
  } finally {
    btn.textContent = 'Verify'; btn.disabled = false;
  }
});

// ── Register client ───────────────────────────────────────────────────────────
document.getElementById('btn-register').addEventListener('click', () => {
  document.getElementById('reg-name').value = '';
  document.getElementById('reg-desc').value = '';
  document.getElementById('reg-alert').innerHTML = '';
  document.getElementById('cap-rows').innerHTML = '';
  document.querySelectorAll('.scope-chip').forEach(c => c.classList.remove('on'));
  // Default: tool.call selected
  document.querySelector('[data-scope="tool.call"]')?.classList.add('on');
  document.getElementById('modal-register').classList.add('open');
});

document.querySelectorAll('.scope-chip').forEach(chip => {
  chip.addEventListener('click', () => chip.classList.toggle('on'));
});

function addCapRow(key='', val='') {
  const div = document.createElement('div');
  div.className = 'cap-row';
  div.innerHTML = `
    <input type="text" placeholder="capability key (e.g. tools)" value="${escH(key)}" style="flex:1;background:rgba(0,0,0,0.35);border:1px solid rgba(255,255,255,0.1);border-radius:8px;padding:8px 12px;color:#fafafa;font-size:13px;outline:none">
    <input type="text" placeholder="values (comma-separated)" value="${escH(val)}" style="flex:2;background:rgba(0,0,0,0.35);border:1px solid rgba(255,255,255,0.1);border-radius:8px;padding:8px 12px;color:#fafafa;font-size:13px;outline:none">
    <button data-click="removeCapRow" data-with="el">Remove</button>
  `;
  document.getElementById('cap-rows').appendChild(div);
}

function removeCapRow(el) {
  el.parentElement.remove();
}

document.getElementById('btn-add-cap').addEventListener('click', () => addCapRow());

document.getElementById('btn-do-register').addEventListener('click', async () => {
  const name = document.getElementById('reg-name').value.trim();
  if (!name) {
    document.getElementById('reg-alert').innerHTML = `<div class="alert alert-err">Name is required.</div>`;
    return;
  }
  const scopes = [...document.querySelectorAll('.scope-chip.on')].map(c => c.dataset.scope);
  const caps = {};
  document.querySelectorAll('#cap-rows .cap-row').forEach(row => {
    const inputs = row.querySelectorAll('input');
    const k = inputs[0].value.trim();
    const v = inputs[1].value.trim();
    if (k) caps[k] = v ? v.split(',').map(x=>x.trim()).filter(Boolean) : [];
  });
  const params = { name, description: document.getElementById('reg-desc').value.trim() };
  if (scopes.length) params.scopes = scopes;
  if (Object.keys(caps).length) params.capabilities = caps;

  const btn = document.getElementById('btn-do-register');
  btn.disabled = true; btn.textContent = 'Registering…';
  document.getElementById('reg-alert').innerHTML = '';
  try {
    const d = await exec('MCP.CLIENT.REGISTER', params);
    document.getElementById('modal-register').classList.remove('open');
    // Show secret modal
    document.getElementById('secret-client-id').textContent = d.client_id;
    document.getElementById('secret-val').textContent = d.client_secret;
    document.getElementById('modal-secret').classList.add('open');
    await loadClients();
  } catch(e) {
    document.getElementById('reg-alert').innerHTML = `<div class="alert alert-err">${escH(e.message)}</div>`;
  } finally {
    btn.disabled = false; btn.textContent = 'Register Client';
  }
});

document.getElementById('btn-copy-secret').addEventListener('click', () => {
  const val = document.getElementById('secret-val').textContent;
  navigator.clipboard.writeText(val).then(() => {
    document.getElementById('btn-copy-secret').textContent = 'Copied!';
    setTimeout(() => document.getElementById('btn-copy-secret').textContent = 'Copy Secret', 2000);
  });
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

document.getElementById('btn-refresh-tokens').addEventListener('click', loadTokens);

// ── Boot ──────────────────────────────────────────────────────────────────────
loadClients();
loadTokens();

Actions.register({ openIssue, revokeClient, revokeToken, removeCapRow });
