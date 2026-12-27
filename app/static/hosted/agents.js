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

const AVATAR_COLORS = [
  ['#e8702a','#6d28d9'],['#f4a56a','#0284c7'],['#10b981','#047857'],
  ['#f59e0b','#b45309'],['#ec4899','#be185d'],['#e8702a','#4338ca'],
];

function agentAvatar(name, id) {
  const idx = id ? id.charCodeAt(0) % AVATAR_COLORS.length : 0;
  const [c1,c2] = AVATAR_COLORS[idx];
  const initials = (name||'?').slice(0,2).toUpperCase();
  return `<div class="agent-avatar" style="background:linear-gradient(135deg,${c1},${c2})">${escH(initials)}</div>`;
}

function scopePills(scopes) {
  const colors = ['purple','blue','amber','teal'];
  return (scopes||[]).map((s,i)=>`<span class="pill pill-${colors[i%4]}" style="font-size:9px">${escH(s)}</span>`).join(' ');
}

if (!TOKEN) {
  document.getElementById('auth-warn').innerHTML =
    `<div class="alert alert-err mb-6">Not authenticated. <a href="/login" class="underline">Log in</a> first.</div>`;
}

let agents = [];
let issuingAgentId = '';
let issuingAgentName = '';

// ── Load agents ──────────────────────────────────────────────────────────────
async function loadAgents() {
  const includeInactive = document.getElementById('show-inactive').checked;
  try {
    const d = await exec('AGENT.LIST', { include_inactive: includeInactive });
    agents = d.items || [];
    renderAgents();
    const active = agents.filter(a => a.is_active).length;
    const scopes = new Set(agents.flatMap(a => a.scopes || [])).size;
    document.getElementById('stat-total').textContent = d.total || agents.length;
    document.getElementById('stat-active').textContent = active;
    document.getElementById('stat-inactive').textContent = agents.length - active;
    document.getElementById('stat-scopes').textContent = scopes || '—';
  } catch(e) {
    document.getElementById('agents-wrap').innerHTML = `<div class="alert alert-err">${escH(e.message)}</div>`;
  }
}

function renderAgents() {
  const wrap = document.getElementById('agents-wrap');
  if (!agents.length) {
    wrap.innerHTML = `<div class="empty-state">
      <svg width="48" height="48" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5" style="margin:0 auto 12px"><circle cx="12" cy="8" r="4"/><path d="M12 14c-5 0-8 2.5-8 4v1h16v-1c0-1.5-3-4-8-4z"/><path d="M18 3l2 2-2 2M22 5h-4"/></svg>
      <div>No agents registered</div>
      <div style="font-size:12px;margin-top:4px">Register your first non-human identity</div>
    </div>`;
    return;
  }
  const rows = agents.map(a => `
    <tr>
      <td>
        <div class="flex items-center gap-3">
          ${agentAvatar(a.name, a.id)}
          <div>
            <div class="font-semibold text-sm text-white">${escH(a.name)}</div>
            ${a.description ? `<div class="muted text-xs mt-0.5">${escH(a.description)}</div>` : ''}
          </div>
        </div>
      </td>
      <td class="mono text-xs text-white/50">${escH(a.api_key_prefix || '—')}…</td>
      <td>${scopePills(a.scopes)}</td>
      <td><span class="pill pill-${a.is_active ? 'green' : 'red'}">${a.is_active ? 'active' : 'inactive'}</span></td>
      <td class="muted text-xs">${a.last_used_at ? relTime(a.last_used_at) : 'Never'}</td>
      <td>
        <div class="flex gap-1 items-center flex-wrap">
          ${a.is_active ? `<button class="btn-ghost btn-sm" data-click="openJWT" data-args="${escH(JSON.stringify([a.id, a.name||'']))}">JWT</button>` : ''}
          ${a.is_active ? `<button class="btn-amber" data-click="rotateKey" data-args="${escH(JSON.stringify([a.id]))}">Rotate</button>` : ''}
          ${a.is_active ? `<button class="btn-danger" data-click="deactivateAgent" data-args="${escH(JSON.stringify([a.id]))}">Deactivate</button>` : ''}
        </div>
      </td>
    </tr>
  `).join('');
  wrap.innerHTML = `<div style="overflow-x:auto">
    <table class="tbl">
      <thead><tr>
        <th>Agent</th><th>Key Prefix</th><th>Scopes</th><th>Status</th><th>Last Used</th><th></th>
      </tr></thead>
      <tbody>${rows}</tbody>
    </table>
  </div>`;
}

document.getElementById('show-inactive').addEventListener('change', loadAgents);

// ── Deactivate ────────────────────────────────────────────────────────────────
async function deactivateAgent(id) {
  const a = agents.find(x => x.id === id);
  if (!confirm(`Deactivate agent "${a?.name}"? Their API key will stop working.`)) return;
  try {
    await exec('AGENT.DEACTIVATE', { agent_id: id });
    document.getElementById('agents-alert').innerHTML = `<div class="alert alert-ok">Agent deactivated.</div>`;
    await loadAgents();
    setTimeout(() => document.getElementById('agents-alert').innerHTML = '', 3000);
  } catch(e) {
    document.getElementById('agents-alert').innerHTML = `<div class="alert alert-err">${escH(e.message)}</div>`;
  }
}

// ── Rotate key ────────────────────────────────────────────────────────────────
async function rotateKey(id) {
  const a = agents.find(x => x.id === id);
  if (!confirm(`Rotate API key for "${a?.name}"? The old key is immediately invalidated.`)) return;
  try {
    const d = await exec('AGENT.ROTATE_KEY', { agent_id: id });
    document.getElementById('rotate-key-val').textContent = d.api_key;
    document.getElementById('modal-rotate').classList.add('open');
    await loadAgents();
  } catch(e) {
    document.getElementById('agents-alert').innerHTML = `<div class="alert alert-err">${escH(e.message)}</div>`;
  }
}

document.getElementById('btn-copy-rotated').addEventListener('click', () => {
  const val = document.getElementById('rotate-key-val').textContent;
  navigator.clipboard.writeText(val).then(() => {
    document.getElementById('btn-copy-rotated').textContent = 'Copied!';
    setTimeout(() => document.getElementById('btn-copy-rotated').textContent = 'Copy Key', 2000);
  });
});

// ── Issue JWT ──────────────────────────────────────────────────────────────────
function openJWT(id, name) {
  issuingAgentId = id;
  issuingAgentName = name;
  document.getElementById('jwt-agent-name').textContent = name;
  document.getElementById('jwt-ttl').value = '60';
  document.getElementById('jwt-alert').innerHTML = '';
  document.getElementById('jwt-result').classList.add('hide');
  document.getElementById('modal-jwt').classList.add('open');
}

document.getElementById('btn-do-jwt').addEventListener('click', async () => {
  const ttl = parseInt(document.getElementById('jwt-ttl').value) || 60;
  const btn = document.getElementById('btn-do-jwt');
  btn.disabled = true; btn.textContent = 'Issuing…';
  document.getElementById('jwt-alert').innerHTML = '';
  try {
    const d = await exec('AGENT.ISSUE_TOKEN', { agent_id: issuingAgentId, ttl_minutes: ttl });
    const tok = d.token || d.access_token || JSON.stringify(d);
    document.getElementById('jwt-val').textContent = tok;
    document.getElementById('jwt-result').classList.remove('hide');
  } catch(e) {
    document.getElementById('jwt-alert').innerHTML = `<div class="alert alert-err">${escH(e.message)}</div>`;
  } finally {
    btn.disabled = false; btn.textContent = 'Issue JWT';
  }
});

document.getElementById('btn-copy-jwt').addEventListener('click', () => {
  const val = document.getElementById('jwt-val').textContent;
  navigator.clipboard.writeText(val).then(() => {
    document.getElementById('btn-copy-jwt').textContent = 'Copied!';
    setTimeout(() => document.getElementById('btn-copy-jwt').textContent = 'Copy JWT', 2000);
  });
});

// ── Validate key ──────────────────────────────────────────────────────────────
document.getElementById('btn-validate').addEventListener('click', async () => {
  const key = document.getElementById('validate-key').value.trim();
  if (!key) return;
  const btn = document.getElementById('btn-validate');
  btn.disabled = true; btn.textContent = 'Validating…';
  document.getElementById('validate-result').innerHTML = '';
  try {
    const d = await exec('AGENT.VALIDATE', { api_key: key });
    document.getElementById('validate-result').innerHTML = `<div class="alert alert-ok">
      <div class="font-semibold mb-1">✓ Valid key</div>
      ${d.agent_id ? `<div class="mono text-xs">${escH(d.agent_id)}</div>` : ''}
      ${d.name ? `<div class="text-xs mt-1">${escH(d.name)}</div>` : ''}
      ${d.scopes ? `<div class="text-xs mt-1 opacity-70">${escH([].concat(d.scopes||[]).join(', '))}</div>` : ''}
    </div>`;
  } catch(e) {
    document.getElementById('validate-result').innerHTML = `<div class="alert alert-err">✗ ${escH(e.message)}</div>`;
  } finally {
    btn.disabled = false; btn.textContent = 'Validate';
  }
});

// ── Register ──────────────────────────────────────────────────────────────────
document.getElementById('btn-register').addEventListener('click', () => {
  document.getElementById('reg-name').value = '';
  document.getElementById('reg-desc').value = '';
  document.getElementById('reg-team').value = '';
  document.getElementById('reg-alert').innerHTML = '';
  document.querySelectorAll('.scope-chip').forEach(c => c.classList.remove('on'));
  document.getElementById('modal-register').classList.add('open');
});

document.querySelectorAll('.scope-chip').forEach(c => {
  c.addEventListener('click', () => c.classList.toggle('on'));
});

document.getElementById('btn-do-register').addEventListener('click', async () => {
  const name = document.getElementById('reg-name').value.trim();
  if (!name) {
    document.getElementById('reg-alert').innerHTML = `<div class="alert alert-err">Name is required.</div>`;
    return;
  }
  const scopes = [...document.querySelectorAll('.scope-chip.on')].map(c => c.dataset.scope);
  const params = { name, description: document.getElementById('reg-desc').value.trim() };
  const teamId = document.getElementById('reg-team').value.trim();
  if (teamId) params.owner_team_id = teamId;
  if (scopes.length) params.scopes = scopes;

  const btn = document.getElementById('btn-do-register');
  btn.disabled = true; btn.textContent = 'Registering…';
  document.getElementById('reg-alert').innerHTML = '';
  try {
    const d = await exec('AGENT.REGISTER', params);
    document.getElementById('modal-register').classList.remove('open');
    document.getElementById('key-agent-id').textContent = d.id;
    document.getElementById('key-val').textContent = d.api_key;
    document.getElementById('modal-key').classList.add('open');
    await loadAgents();
  } catch(e) {
    document.getElementById('reg-alert').innerHTML = `<div class="alert alert-err">${escH(e.message)}</div>`;
  } finally {
    btn.disabled = false; btn.textContent = 'Register';
  }
});

document.getElementById('btn-copy-key').addEventListener('click', () => {
  navigator.clipboard.writeText(document.getElementById('key-val').textContent).then(() => {
    document.getElementById('btn-copy-key').textContent = 'Copied!';
    setTimeout(() => document.getElementById('btn-copy-key').textContent = 'Copy Key', 2000);
  });
});

// ── Modal close ───────────────────────────────────────────────────────────────
document.querySelectorAll('[data-close-modal]').forEach(btn => {
  btn.addEventListener('click', () => document.getElementById(btn.dataset.closeModal)?.classList.remove('open'));
});
document.querySelectorAll('.modal-bg').forEach(bg => {
  bg.addEventListener('click', e => { if (e.target === bg) bg.classList.remove('open'); });
});
document.addEventListener('keydown', e => {
  if (e.key === 'Escape') document.querySelectorAll('.modal-bg.open').forEach(m => m.classList.remove('open'));
});

loadAgents();

Actions.register({ openJWT, rotateKey, deactivateAgent });
