const API = window.location.origin;
let editingId = null;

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

function switchTab(name, btn) {
  document.querySelectorAll('[id^="tab-"]').forEach(t => t.classList.add('hidden'));
  document.querySelectorAll('.tab-btn').forEach(b => b.classList.remove('active'));
  document.getElementById('tab-' + name).classList.remove('hidden');
  btn.classList.add('active');
  if (name === 'namespaces') loadNamespaces();
}

function closeModal(id) {
  document.getElementById(id).classList.remove('open');
}

function effectBadge(effect) {
  const cls = effect === 'deny' ? 'pill-deny' : 'pill-allow';
  return `<span class="pill ${cls}">${escH(effect || 'allow')}</span>`;
}

async function loadPolicies() {
  const ns = document.getElementById('ns-filter').value.trim() || undefined;
  const list = document.getElementById('policy-list');
  list.innerHTML = '<div class="text-white/40 text-sm">Loading…</div>';
  try {
    const data = await cmd('POLICY.LIST', ns ? { namespace: ns } : {});
    const items = data.policies || data.items || (Array.isArray(data) ? data : []);
    if (!items.length) {
      list.innerHTML = '<div class="text-white/40 text-sm">No policies found. Create one to get started.</div>';
      return;
    }
    list.innerHTML = items.map(p => `
      <div class="glass rounded-xl p-5 flex items-center justify-between gap-4">
        <div class="flex items-center gap-3 min-w-0">
          <div class="priority-badge">${escH(p.priority ?? 0)}</div>
          <div class="min-w-0">
            <div class="font-semibold truncate">${escH(p.name)}</div>
            <div class="text-xs text-white/50 mt-0.5">${escH(p.description || '—')}</div>
          </div>
        </div>
        <div class="flex items-center gap-2 shrink-0">
          <span class="pill pill-ns">${escH(p.namespace || 'default')}</span>
          ${effectBadge(p.effect || p.default_effect)}
          <span class="text-xs text-white/40">${(p.rules || []).length} rule${(p.rules || []).length === 1 ? '' : 's'}</span>
          <button class="btn btn-ghost text-xs py-1.5" data-click="viewPolicy" data-args="${escH(JSON.stringify([p]))}">View</button>
          <button class="btn btn-ghost text-xs py-1.5" data-click="editPolicy" data-args="${escH(JSON.stringify([p]))}">Edit</button>
        </div>
      </div>`).join('');
  } catch (e) {
    list.innerHTML = `<div class="text-red-300 text-sm">${escH(e.message)}</div>`;
  }
}

async function loadNamespaces() {
  const el = document.getElementById('ns-list');
  el.innerHTML = '<div class="text-white/40 text-sm">Loading…</div>';
  try {
    const data = await cmd('POLICY.LIST', {});
    const items = data.policies || data.items || (Array.isArray(data) ? data : []);
    const nsMap = {};
    items.forEach(p => {
      const ns = p.namespace || 'default';
      nsMap[ns] = (nsMap[ns] || 0) + 1;
    });
    const namespaces = Object.entries(nsMap);
    if (!namespaces.length) {
      el.innerHTML = '<div class="text-white/40 text-sm">No namespaces found.</div>';
      return;
    }
    el.innerHTML = namespaces.map(([ns, count]) => `
      <div class="glass rounded-xl p-4 flex items-center justify-between">
        <div class="flex items-center gap-3">
          <span class="pill pill-ns">${escH(ns)}</span>
          <span class="text-sm text-white/60">${escH(count)} polic${count === 1 ? 'y' : 'ies'}</span>
        </div>
        <button class="btn btn-ghost text-xs py-1.5" data-click="filterNs" data-args="${escH(JSON.stringify([ns]))}">View policies</button>
      </div>`).join('');
  } catch (e) {
    el.innerHTML = `<div class="text-red-300 text-sm">${escH(e.message)}</div>`;
  }
}

function filterNs(ns) {
  document.getElementById('ns-filter').value = ns;
  switchTab('policies', document.querySelector('.tab-btn'));
  loadPolicies();
}

// Rule builder
let ruleCount = 0;
function addRule(rule = null) {
  ruleCount++;
  const id = `rule-${ruleCount}`;
  const effect = rule?.effect || 'allow';
  const field = rule?.field || '';
  const op = rule?.op || '$eq';
  const val = rule?.value !== undefined ? rule.value : '';
  const div = document.createElement('div');
  div.className = 'rule-chip';
  div.id = id;
  div.innerHTML = `
    <select style="background:rgba(255,255,255,0.06);border:1px solid rgba(255,255,255,0.1);border-radius:6px;color:#fafafa;padding:4px 8px;font-size:12px">
      <option value="allow" ${effect === 'allow' ? 'selected' : ''}>allow</option>
      <option value="deny" ${effect === 'deny' ? 'selected' : ''}>deny</option>
    </select>
    <span class="text-white/40 text-xs">if</span>
    <input placeholder="user.roles" value="${escH(field)}" style="background:rgba(255,255,255,0.06);border:1px solid rgba(255,255,255,0.1);border-radius:6px;color:#fafafa;padding:4px 8px;font-size:12px;width:130px" />
    <select style="background:rgba(255,255,255,0.06);border:1px solid rgba(255,255,255,0.1);border-radius:6px;color:#fafafa;padding:4px 8px;font-size:12px">
      <option value="$eq" ${op === '$eq' ? 'selected' : ''}>=</option>
      <option value="$neq" ${op === '$neq' ? 'selected' : ''}>≠</option>
      <option value="$contains" ${op === '$contains' ? 'selected' : ''}>contains</option>
      <option value="$in" ${op === '$in' ? 'selected' : ''}>in</option>
      <option value="$exists" ${op === '$exists' ? 'selected' : ''}>exists</option>
    </select>
    <input placeholder="admin" value="${escH(val)}" style="background:rgba(255,255,255,0.06);border:1px solid rgba(255,255,255,0.1);border-radius:6px;color:#fafafa;padding:4px 8px;font-size:12px;width:120px" />
    <button data-click="removeRule" data-args="${escH(JSON.stringify([id]))}" style="background:none;border:none;color:rgba(239,68,68,0.7);cursor:pointer;font-size:16px;line-height:1;padding:0 4px;">&times;</button>
  `;
  document.getElementById('rules-container').appendChild(div);
}

function removeRule(id) {
  document.getElementById(id).remove();
}

function collectRules() {
  const rawVal = document.getElementById('p-rules-raw').value.trim();
  if (rawVal) {
    try { return JSON.parse(rawVal); } catch { throw new Error('Invalid rules JSON'); }
  }
  const chips = document.getElementById('rules-container').querySelectorAll('.rule-chip');
  const rules = [];
  chips.forEach(chip => {
    const [effectSel, fieldIn, opSel, valIn] = chip.querySelectorAll('select, input');
    if (!fieldIn.value.trim()) return;
    rules.push({
      effect: effectSel.value,
      conditions: { [fieldIn.value.trim()]: { [opSel.value]: valIn.value || true } },
    });
  });
  return rules;
}

function openCreate() {
  editingId = null;
  document.getElementById('modal-title').textContent = 'New Policy';
  document.getElementById('modal-save-btn').textContent = 'Create Policy';
  document.getElementById('edit-id').value = '';
  document.getElementById('p-name').value = '';
  document.getElementById('p-ns').value = 'default';
  document.getElementById('p-desc').value = '';
  document.getElementById('p-priority').value = '0';
  document.getElementById('p-effect').value = 'allow';
  document.getElementById('p-rules-raw').value = '';
  document.getElementById('rules-container').innerHTML = '';
  document.getElementById('modal-msg').innerHTML = '';
  document.getElementById('modal-create').classList.add('open');
}

function editPolicy(p) {
  editingId = p.id;
  document.getElementById('modal-title').textContent = 'Edit Policy';
  document.getElementById('modal-save-btn').textContent = 'Update Policy';
  document.getElementById('edit-id').value = p.id;
  document.getElementById('p-name').value = p.name || '';
  document.getElementById('p-ns').value = p.namespace || 'default';
  document.getElementById('p-desc').value = p.description || '';
  document.getElementById('p-priority').value = p.priority ?? 0;
  document.getElementById('p-effect').value = p.effect || p.default_effect || 'allow';
  document.getElementById('p-rules-raw').value = JSON.stringify(p.rules || [], null, 2);
  document.getElementById('rules-container').innerHTML = '';
  document.getElementById('modal-msg').innerHTML = '';
  document.getElementById('modal-create').classList.add('open');
}

function viewPolicy(p) {
  document.getElementById('detail-title').textContent = p.name;
  document.getElementById('detail-json').textContent = JSON.stringify(p, null, 2);
  document.getElementById('detail-delete-btn').dataset.policyId = p.id;
  document.getElementById('modal-detail').classList.add('open');
}

function deleteDetailPolicy(el) {
  deletePolicy(el.dataset.policyId);
}

async function savePolicy() {
  const msg = document.getElementById('modal-msg');
  msg.innerHTML = '<span class="text-white/40">Saving…</span>';
  try {
    const rules = collectRules();
    const params = {
      name: document.getElementById('p-name').value.trim(),
      namespace: document.getElementById('p-ns').value.trim() || 'default',
      description: document.getElementById('p-desc').value.trim(),
      priority: parseInt(document.getElementById('p-priority').value) || 0,
      effect: document.getElementById('p-effect').value,
      rules,
    };
    if (!params.name) throw new Error('Policy name is required');
    if (editingId) {
      await cmd('POLICY.UPDATE', { policy_id: editingId, ...params });
    } else {
      await cmd('POLICY.CREATE', params);
    }
    msg.innerHTML = '<span class="text-green-300">✓ Saved.</span>';
    setTimeout(() => closeModal('modal-create'), 800);
    loadPolicies();
  } catch (e) {
    msg.innerHTML = `<span class="text-red-300">✗ ${escH(e.message)}</span>`;
  }
}

async function deletePolicy(id) {
  if (!confirm('Delete this policy? This cannot be undone.')) return;
  try {
    await cmd('POLICY.DELETE', { policy_id: id });
    closeModal('modal-detail');
    loadPolicies();
  } catch (e) {
    alert(e.message);
  }
}

async function evalPolicies() {
  const el = document.getElementById('eval-result');
  const out = document.getElementById('eval-output');
  const badge = document.getElementById('eval-decision-badge');
  el.classList.remove('hidden');
  out.textContent = 'Evaluating…';
  badge.textContent = '';
  badge.className = 'pill';
  try {
    const ctxRaw = document.getElementById('eval-ctx').value.trim();
    const ctx = ctxRaw ? JSON.parse(ctxRaw) : {};
    const ns = document.getElementById('eval-ns').value.trim() || 'default';
    const namesRaw = document.getElementById('eval-names').value.trim();
    const params = { context: ctx, namespace: ns };
    if (namesRaw) params.policy_names = namesRaw.split(',').map(s => s.trim()).filter(Boolean);
    const result = await cmd('POLICY.EVAL', params);
    out.textContent = JSON.stringify(result, null, 2);
    const decision = result.decision || result.effect || result.result;
    if (decision === 'allow') {
      badge.textContent = 'ALLOW';
      badge.classList.add('pill-allow');
    } else if (decision === 'deny') {
      badge.textContent = 'DENY';
      badge.classList.add('pill-deny');
    } else {
      badge.textContent = String(decision || 'evaluated').toUpperCase();
      badge.classList.add('pill-ns');
    }
  } catch (e) {
    out.textContent = 'Error: ' + e.message;
  }
}

// Init
loadPolicies();

Actions.register({
  switchTab, closeModal, openCreate, loadPolicies, evalPolicies, loadNamespaces,
  addRule, savePolicy, viewPolicy, editPolicy, filterNs, removeRule, deleteDetailPolicy,
});

// Show user
const t = token();
if (t) {
  try {
    const payload = JSON.parse(atob(t.split('.')[1]));
    const el = document.getElementById('nav-user');
    if (el) el.textContent = payload.sub || payload.email || '';
  } catch {}
}
