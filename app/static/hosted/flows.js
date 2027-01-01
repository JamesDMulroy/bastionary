const API = '/api/v1/execute';
let token = sessionStorage.getItem('bastionary_token');
let flowSteps = [];
let flowsById = {};  // id -> flow (so the Test modal can send the flow's definition)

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

function addStep(step) { flowSteps.push(step); renderSteps(); }

function removeStep(i) { flowSteps.splice(i, 1); renderSteps(); }

function renderSteps() {
  document.getElementById('steps-list').innerHTML = flowSteps.map((s, i) => `
    <span class="step-chip">
      <span class="step-number">${i+1}</span>${escH(s)}
      <button class="u-background-6db61e" data-click="removeStep" data-args="${escH(JSON.stringify([i]))}">✕</button>
    </span>`).join('');
}

async function loadFlows() {
  const r = await cmd('FLOW.LIST');
  if (!r.ok) { document.getElementById('flows-list').innerHTML = `<div class="notice notice-red">${escH(r.error)}</div>`; return; }
  const items = r.data?.flows || r.data || [];
  flowsById = {};
  items.forEach(f => { flowsById[f.flow_id || f.id] = f; });
  if (!items.length) {
    document.getElementById('flows-list').innerHTML = `
      <div class="u-padding-c08317">
        <div class="muted u-font-size-05b83e">No auth flows configured</div>
        <p class="muted u-font-size-0d1947">Auth flows let you define custom authentication pipelines — combine password, MFA, risk checks, and more.</p>
        <button class="btn-primary" data-click="openModal" data-args='["create-modal"]'>Create Your First Flow</button>
      </div>`;
    return;
  }
  document.getElementById('flows-list').innerHTML = items.map(f => {
    const id = f.flow_id || f.id;
    // Render the gate sequence from the node DAG (excluding the structural start/allow nodes).
    const nodes = f.definition?.nodes || {};
    const steps = Object.values(nodes).map(n => n.type).filter(t => t !== 'start' && t !== 'allow');
    return `
      <div class="flow-card">
        <div class="flex items-center justify-between mb-2">
          <div class="flex items-center gap-3">
            <div class="u-width-d7731c">
              <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="#f4a56a" stroke-width="2"><circle cx="12" cy="12" r="10"/><polyline points="12 6 12 12 16 14"/></svg>
            </div>
            <div>
              <div class="u-font-size-a1b26d">${escH(f.name)}</div>
              <div class="muted mono u-font-size-11px">${escH(id)}</div>
            </div>
          </div>
          <div class="flex items-center gap-2">
            <span class="pill pill-purple">${escH(f.trigger || 'login')}</span>
            <button class="btn-green btn-sm" data-click="openTestModal" data-args="${escH(JSON.stringify([id]))}">Test</button>
            <button class="btn-amber btn-sm" data-click="editFlow" data-args="${escH(JSON.stringify([f]))}">Edit</button>
            <button class="btn-danger btn-sm" data-click="deleteFlow" data-args="${escH(JSON.stringify([id, f.name]))}">Delete</button>
          </div>
        </div>
        ${steps.length ? `<div class="u-display-b2971b">${steps.map((s,i)=>`<span class="step-chip"><span class="step-number">${i+1}</span>${escH(s)}</span>`).join('')}</div>` : ''}
      </div>`;
  }).join('');
}

// Build a flow_engine-compatible definition ({start, nodes}) from the linear gate
// list. Each gate becomes a node chained to the next via `next` (check_risk via
// default_next); the chain terminates in a single `allow` node. A `deny` gate is a
// terminal node. This matches services/flow_engine.run_flow's required schema (NXT-43(a)).
function buildDefinition() {
  const def = { start: 'n_start', nodes: {} };
  const ids = flowSteps.map((_, i) => 'n' + (i + 1));
  def.nodes['n_start'] = { type: 'start', next: ids[0] || 'n_allow' };
  flowSteps.forEach((type, i) => {
    const nextId = ids[i + 1] || 'n_allow';
    const node = { type };
    if (type === 'deny') node.reason = 'denied_by_flow';
    else if (type === 'check_risk') node.default_next = nextId;
    else node.next = nextId;
    def.nodes[ids[i]] = node;
  });
  def.nodes['n_allow'] = { type: 'allow' };
  return def;
}

async function createFlow() {
  const name = document.getElementById('c-name').value.trim();
  if (!name) { alert('Flow name is required.'); return; }
  const trigger = document.getElementById('c-trigger').value;
  const definition = buildDefinition();
  const r = await cmd('FLOW.CREATE', { name, trigger, definition });
  const el = document.getElementById('create-result');
  if (r.ok) {
    el.innerHTML = '<div class="notice notice-green">Flow created.</div>';
    flowSteps = []; renderSteps();
    loadFlows();
    setTimeout(() => closeModal('create-modal'), 1200);
  } else {
    el.innerHTML = `<div class="notice notice-red">${escH(r.error || 'Failed')}</div>`;
  }
}

function editFlow(f) {
  document.getElementById('edit-id').value = f.flow_id || f.id;
  document.getElementById('edit-name').value = f.name;
  document.getElementById('edit-config').value = JSON.stringify(f.definition || {}, null, 2);
  document.getElementById('edit-result').innerHTML = '';
  openModal('edit-modal');
}

async function saveEdit() {
  const id = document.getElementById('edit-id').value;
  const name = document.getElementById('edit-name').value.trim();
  let config;
  try { config = JSON.parse(document.getElementById('edit-config').value); } catch { alert('Invalid JSON.'); return; }
  const r = await cmd('FLOW.UPDATE', { id, name, definition: config });
  const el = document.getElementById('edit-result');
  if (r.ok) {
    el.innerHTML = '<div class="notice notice-green">Updated.</div>';
    loadFlows(); setTimeout(() => closeModal('edit-modal'), 1200);
  } else {
    el.innerHTML = `<div class="notice notice-red">${escH(r.error || 'Failed')}</div>`;
  }
}

function openTestModal(id) {
  document.getElementById('test-id').value = id;
  document.getElementById('test-result').style.display = 'none';
  openModal('test-modal');
}

async function runTest() {
  const flow_id = document.getElementById('test-id').value;
  let context = {};
  const raw = document.getElementById('test-ctx').value.trim();
  if (raw) { try { context = JSON.parse(raw); } catch { alert('Invalid JSON.'); return; } }
  // FLOW.TEST evaluates a definition directly (not by id), so send the flow's definition.
  const definition = (flowsById[flow_id] || {}).definition;
  if (!definition) { alert('Flow definition unavailable — reload the list.'); return; }
  const r = await cmd('FLOW.TEST', { definition, context });
  const el = document.getElementById('test-result');
  el.style.display = 'block';
  el.textContent = JSON.stringify(r.data || r, null, 2);
}

async function deleteFlow(id, name) {
  if (!confirm(`Delete flow "${name}"?`)) return;
  const r = await cmd('FLOW.DELETE', { id });  // FLOW.DELETE keys on `id` (NXT-43(a))
  if (r.ok) loadFlows();
  else alert(r.error || 'Failed');
}

loadFlows();

Actions.register({ openModal, closeModal, addStep, removeStep, loadFlows, createFlow,
  saveEdit, openTestModal, runTest, deleteFlow, editFlow });
