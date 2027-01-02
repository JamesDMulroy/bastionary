const TOKEN = sessionStorage.getItem('bastionary_token');

async function api(command, params = {}) {
  const r = await bxFetch('/api/v1/execute', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json', 'Authorization': `Bearer ${TOKEN}` },
    body: JSON.stringify({ command, params })
  });
  const d = await bxJson(r);
  if (!d.ok && d.error) throw new Error(d.error.message || JSON.stringify(d.error));
  return d.data ?? d;
}

function show(id, content, isErr = false) {
  const el = document.getElementById(id);
  el.style.display = 'block';
  el.className = 'result ' + (isErr ? 'err' : 'ok');
  el.textContent = typeof content === 'string' ? content : JSON.stringify(content, null, 2);
}

function switchTab(name) {
  ['hooks','secrets','templates','test'].forEach(t => {
    document.getElementById('tab-' + t).classList.remove('u-display-none');
    document.getElementById('tab-' + t).style.display = t === name ? '' : 'none';
    document.querySelectorAll('.tab').forEach((el, i) => {
      el.classList.toggle('active', el.textContent.toLowerCase() === name);
    });
  });
  if (name === 'templates') loadTemplates();
}

// ── Hooks tab ────────────────────────────────────────────────────────────────

async function loadHooks() {
  const trigger = document.getElementById('filter-trigger').value;
  const container = document.getElementById('hooks-list');
  try {
    const d = await api('HOOK.LIST', trigger ? { trigger } : {});
    const hooks = d.hooks || d || [];
    if (!hooks.length) {
      container.innerHTML = '<div class="text-white/60 text-sm text-center py-8">No hooks yet. Click "+ New Hook" to create one.</div>';
      return;
    }
    container.innerHTML = hooks.map(h => `
      <div class="card p-4 flex items-start justify-between gap-4">
        <div class="flex-1 min-w-0">
          <div class="flex items-center gap-2 mb-1">
            <span class="font-medium text-sm">${escH(h.name)}</span>
            <span class="pill ${h.trigger.startsWith('pre_') ? 'pill-pre' : 'pill-post'}">${escH(h.trigger)}</span>
            <span class="pill ${h.enabled ? 'pill-enabled' : 'pill-disabled'}">${h.enabled ? 'enabled' : 'disabled'}</span>
          </div>
          <div class="mono text-xs text-white/60 truncate">${escH(h.url)}</div>
          <div class="text-xs text-white/60 mt-1">timeout: ${escH(h.timeout_ms)}ms · order: ${escH(h.order)} · id: ${escH(h.id)}</div>
        </div>
        <div class="flex gap-2 shrink-0">
          <button class="btn-ghost text-xs" data-click="openEditModal" data-args="${escH(JSON.stringify([h]))}">Edit</button>
          <button class="btn-danger" data-click="deleteHook" data-args="${escH(JSON.stringify([h.id]))}">Delete</button>
        </div>
      </div>
    `).join('');
  } catch(e) {
    container.innerHTML = `<div class="text-red-400 text-sm">${escH(e.message)}</div>`;
  }
}

function openCreateModal() {
  document.getElementById('modal-title').textContent = 'New Hook';
  document.getElementById('modal-hook-id').value = '';
  document.getElementById('modal-name').value = '';
  document.getElementById('modal-trigger').value = 'pre_login';
  document.getElementById('modal-url').value = '';
  document.getElementById('modal-secret').value = '';
  document.getElementById('modal-timeout').value = '5000';
  document.getElementById('modal-order').value = '0';
  document.getElementById('modal-enabled').checked = true;
  document.getElementById('modal-result').style.display = 'none';
  document.getElementById('hook-modal').classList.add('open');
}

function openEditModal(h) {
  document.getElementById('modal-title').textContent = 'Edit Hook';
  document.getElementById('modal-hook-id').value = h.id;
  document.getElementById('modal-name').value = h.name;
  document.getElementById('modal-trigger').value = h.trigger;
  document.getElementById('modal-url').value = h.url;
  document.getElementById('modal-secret').value = '';
  document.getElementById('modal-timeout').value = h.timeout_ms;
  document.getElementById('modal-order').value = h.order;
  document.getElementById('modal-enabled').checked = h.enabled;
  document.getElementById('modal-result').style.display = 'none';
  document.getElementById('hook-modal').classList.add('open');
}

function closeModal() { document.getElementById('hook-modal').classList.remove('open'); }

async function saveHook() {
  const id = document.getElementById('modal-hook-id').value;
  const params = {
    name: document.getElementById('modal-name').value,
    trigger: document.getElementById('modal-trigger').value,
    url: document.getElementById('modal-url').value,
    secret: document.getElementById('modal-secret').value || undefined,
    timeout_ms: parseInt(document.getElementById('modal-timeout').value),
    order: parseInt(document.getElementById('modal-order').value),
    enabled: document.getElementById('modal-enabled').checked,
  };
  try {
    const cmd = id ? 'HOOK.UPDATE' : 'HOOK.CREATE';
    if (id) params.hook_id = id;
    const d = await api(cmd, params);
    show('modal-result', d);
    setTimeout(() => { closeModal(); loadHooks(); }, 800);
  } catch(e) { show('modal-result', e.message, true); }
}

async function deleteHook(id) {
  if (!confirm('Delete this hook?')) return;
  try {
    await api('HOOK.DELETE', { hook_id: id });
    loadHooks();
  } catch(e) { alert(e.message); }
}

// ── Secrets tab ──────────────────────────────────────────────────────────────

async function setSecret() {
  const params = {
    hook_id: document.getElementById('secret-hook-id').value,
    key: document.getElementById('secret-key').value,
    value: document.getElementById('secret-value').value,
  };
  try {
    const d = await api('HOOK.SECRET.SET', params);
    show('secrets-result', d);
  } catch(e) { show('secrets-result', e.message, true); }
}

async function listSecrets() {
  const hook_id = document.getElementById('secret-hook-id').value;
  try {
    const d = await api('HOOK.SECRET.LIST', { hook_id });
    show('secrets-result', d);
  } catch(e) { show('secrets-result', e.message, true); }
}

async function deleteSecret() {
  if (!confirm('Delete this hook secret? Deliveries that rely on it will fail.')) return;
  const params = {
    hook_id: document.getElementById('secret-hook-id').value,
    key: document.getElementById('secret-key').value,
  };
  try {
    const d = await api('HOOK.SECRET.DELETE', params);
    show('secrets-result', d);
  } catch(e) { show('secrets-result', e.message, true); }
}

// ── Templates tab ────────────────────────────────────────────────────────────

async function loadTemplates() {
  try {
    const d = await api('HOOK.TEMPLATE.LIST');
    const templates = d.templates || [];
    document.getElementById('templates-list').innerHTML = templates.map(t => `
      <div class="card p-5">
        <div class="flex items-start justify-between gap-2 mb-2">
          <span class="font-semibold text-sm">${escH(t.name)}</span>
          <span class="pill ${t.trigger.startsWith('pre_') ? 'pill-pre' : 'pill-post'}">${escH(t.trigger)}</span>
        </div>
        <p class="text-xs text-white/50 mb-4">${escH(t.description)}</p>
        <div class="mono text-xs text-white/60 mb-3">Sample URL: ${escH(t.sample_url)}</div>
        <button class="btn-ghost text-xs" data-click="instantiateTemplate" data-args="${escH(JSON.stringify([t]))}">Instantiate</button>
      </div>
    `).join('');
  } catch(e) {
    document.getElementById('templates-list').innerHTML = `<div class="text-red-400 text-sm">${escH(e.message)}</div>`;
  }
}

function instantiateTemplate(t) {
  document.getElementById('modal-name').value = t.name;
  document.getElementById('modal-trigger').value = t.trigger;
  document.getElementById('modal-url').value = t.sample_url;
  openCreateModal();
  document.getElementById('modal-name').value = t.name;
  document.getElementById('modal-trigger').value = t.trigger;
  document.getElementById('modal-url').value = '';
}

// ── Test tab ─────────────────────────────────────────────────────────────────

async function testHook() {
  const hook_id = document.getElementById('test-hook-id').value;
  const trigger_override = document.getElementById('test-trigger').value;
  let payload;
  try {
    payload = JSON.parse(document.getElementById('test-payload').value);
  } catch(e) {
    show('test-result', 'Invalid JSON payload', true);
    return;
  }
  const params = { hook_id, payload };
  if (trigger_override) params.trigger = trigger_override;
  try {
    const d = await api('HOOK.TEST', params);
    show('test-result', d);
  } catch(e) { show('test-result', e.message, true); }
}

// ── Init ─────────────────────────────────────────────────────────────────────
Actions.register({
  switchTab, loadHooks, openCreateModal, openEditModal, closeModal, saveHook, deleteHook,
  setSecret, listSecrets, deleteSecret, loadTemplates, instantiateTemplate, testHook,
});
loadHooks();
