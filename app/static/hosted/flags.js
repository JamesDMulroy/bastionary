const API = '/api/v1/execute';
const TOKEN = sessionStorage.getItem('bastionary_token');
const KNOWN_TIERS = ['free','starter','pro','enterprise','custom'];
const STATE = { flags: [], editCode: null, tiers: new Set() };

function $(id) { return document.getElementById(id); }
function esc(s) { return String(s ?? '').replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c])); }

async function exec(command, params = {}) {
  if (!TOKEN) throw new Error('Not signed in');
  const r = await bxFetch(API, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json', 'Authorization': 'Bearer ' + TOKEN },
    body: JSON.stringify({ command, params }),
  });
  const body = await bxJson(r);
  if (!body.ok) throw new Error(body.error?.message || body.detail || 'Command failed');
  return body.data;
}

function typePill(t) {
  if (t === 'boolean') return '<span class="pill pill-blue">boolean</span>';
  if (t === 'rollout') return '<span class="pill pill-amber">rollout</span>';
  if (t === 'tier')    return '<span class="pill pill-purple">tier</span>';
  return `<span class="pill pill-gray">${esc(t)}</span>`;
}

function renderFlags() {
  const flags = STATE.flags;
  $('stat-total').textContent = flags.length;
  $('stat-on').textContent = flags.filter(f => f.enabled).length;
  $('stat-rollout').textContent = flags.filter(f => f.flag_type === 'rollout').length;
  $('stat-tier').textContent = flags.filter(f => f.flag_type === 'tier').length;

  // Populate selects
  const opts = flags.map(f => `<option value="${esc(f.code)}">${esc(f.name || f.code)}</option>`).join('');
  $('test-code').innerHTML = '<option value="">Select a flag…</option>' + opts;
  $('ov-code').innerHTML = '<option value="">Select a flag…</option>' + opts;

  if (flags.length === 0) {
    $('empty').classList.remove('hide');
    $('flags-list').innerHTML = '';
    return;
  }
  $('empty').classList.add('hide');

  $('flags-list').innerHTML = flags.map(f => {
    const tierList = (f.tiers || []).map(t => `<span class="tier-chip on u-cursor-default">${esc(t)}</span>`).join('');
    const rolloutBar = f.flag_type === 'rollout' ? `
      <div class="mt-2">
        <div class="flex justify-between text-xs muted mb-1"><span>Rollout</span><span>${esc(f.rollout_percentage ?? 0)}%</span></div>
        <div class="rollout-bar"><div class="rollout-fill" data-pct="${Number(f.rollout_percentage) || 0}"></div></div>
      </div>` : '';
    return `
      <div class="flag-row">
        <div class="flex items-start gap-3">
          <label class="toggle mt-0.5">
            <input type="checkbox" ${f.enabled ? 'checked' : ''} data-toggle="${esc(f.code)}" data-change="toggleFlag" data-with="el" />
            <div class="toggle-track"></div>
            <div class="toggle-thumb"></div>
          </label>
          <div class="flex-1 min-w-0">
            <div class="flex items-center gap-2 flex-wrap">
              <span class="font-semibold text-sm">${esc(f.name || f.code)}</span>
              ${typePill(f.flag_type)}
              ${!f.enabled ? '<span class="pill pill-gray">off</span>' : ''}
            </div>
            <div class="mono text-xs muted mt-0.5">${esc(f.code)}</div>
            ${f.description ? `<div class="text-xs muted mt-1">${esc(f.description)}</div>` : ''}
            ${tierList ? `<div class="flex flex-wrap gap-1 mt-2">${tierList}</div>` : ''}
            ${rolloutBar}
          </div>
          <div class="flex gap-2 flex-shrink-0">
            <button class="btn-ghost btn-sm" data-edit="${esc(f.code)}" data-click="editFlag" data-with="el">Edit</button>
            <button class="btn-danger" data-del="${esc(f.code)}" data-name="${esc(f.name||f.code)}" data-click="deleteFlag" data-with="el">Delete</button>
          </div>
        </div>
      </div>
    `;
  }).join('');
  // Widths are set through the CSSOM: style-src has no 'unsafe-inline'.
  $('flags-list').querySelectorAll('[data-pct]').forEach(el => { el.style.width = el.dataset.pct + '%'; });
}

async function toggleFlag(el) {
  const code = el.dataset.toggle;
  try {
    await exec('FLAGS.UPDATE', { code, enabled: el.checked });
    await loadFlags();
  } catch (e) {
    el.checked = !el.checked;
    alert('Toggle failed: ' + e.message);
  }
}

function editFlag(el) {
  const flag = STATE.flags.find(f => f.code === el.dataset.edit);
  if (!flag) return;
  openEdit(flag);
}

async function deleteFlag(el) {
  if (!confirm('Delete flag "' + el.dataset.name + '"?')) return;
  try {
    await exec('FLAGS.DELETE', { code: el.dataset.del });
    await loadFlags();
  } catch (e) { alert('Delete failed: ' + e.message); }
}

async function loadFlags() {
  try {
    const d = await exec('FLAGS.LIST', {});
    STATE.flags = d.flags || d.items || [];
    renderFlags();
  } catch (e) {
    $('auth-warn').innerHTML = `<div class="alert alert-err">${esc(e.message)}</div>`;
  }
}

function renderTierChips() {
  $('tier-chips').innerHTML = KNOWN_TIERS.map(t => {
    const on = STATE.tiers.has(t);
    return `<div class="tier-chip${on?' on':''}" data-tier="${esc(t)}" data-click="toggleTier" data-with="el">${esc(t)}</div>`;
  }).join('');
}

function toggleTier(el) {
  const t = el.dataset.tier;
  STATE.tiers.has(t) ? STATE.tiers.delete(t) : STATE.tiers.add(t);
  renderTierChips();
}

function syncTypeFields() {
  const t = $('f-type').value;
  $('f-rollout-wrap').classList.toggle('hide', t !== 'rollout');
  $('f-tier-wrap').classList.toggle('hide', t !== 'tier');
}

function openCreate() {
  STATE.editCode = null;
  $('m-flag-title').textContent = 'New feature flag';
  $('m-flag-sub').textContent = 'Configure how this flag gates access.';
  $('btn-save').textContent = 'Create flag';
  $('f-code').value = ''; $('f-code').disabled = false;
  $('f-name').value = ''; $('f-desc').value = '';
  $('f-type').value = 'boolean'; $('f-rollout').value = '10';
  STATE.tiers = new Set();
  syncTypeFields(); renderTierChips();
  $('flag-err').innerHTML = '';
  $('m-flag').classList.add('open');
  setTimeout(() => $('f-code').focus(), 50);
}

function openEdit(flag) {
  STATE.editCode = flag.code;
  $('m-flag-title').textContent = 'Edit flag';
  $('m-flag-sub').textContent = 'Update rollout settings. Code cannot be changed.';
  $('btn-save').textContent = 'Save changes';
  $('f-code').value = flag.code; $('f-code').disabled = true;
  $('f-name').value = flag.name || '';
  $('f-desc').value = flag.description || '';
  $('f-type').value = flag.flag_type || 'boolean';
  $('f-rollout').value = flag.rollout_percentage ?? 10;
  STATE.tiers = new Set(flag.tiers || []);
  syncTypeFields(); renderTierChips();
  $('flag-err').innerHTML = '';
  $('m-flag').classList.add('open');
}

function closeModals() { document.querySelectorAll('.modal-bg').forEach(m => m.classList.remove('open')); }

function closeModalIfSelf(event, el) {
  if (event.target === el) closeModals();
}

function wireUI() {
}

async function saveFlag() {
    const isEdit = !!STATE.editCode;
    const params = {
      code: isEdit ? STATE.editCode : $('f-code').value.trim(),
      name: $('f-name').value.trim(),
      description: $('f-desc').value.trim(),
      flag_type: $('f-type').value,
    };
    if (!params.code) { $('flag-err').innerHTML = '<div class="alert alert-err">Code is required</div>'; return; }
    if (!params.name) { $('flag-err').innerHTML = '<div class="alert alert-err">Name is required</div>'; return; }
    if (params.flag_type === 'rollout') params.rollout_percentage = parseInt($('f-rollout').value, 10) || 0;
    if (params.flag_type === 'tier') params.tiers = Array.from(STATE.tiers);

    $('btn-save').disabled = true;
    try {
      await exec(isEdit ? 'FLAGS.UPDATE' : 'FLAGS.CREATE', params);
      closeModals();
      await loadFlags();
    } catch (e) {
      $('flag-err').innerHTML = `<div class="alert alert-err">${esc(e.message)}</div>`;
    } finally {
      $('btn-save').disabled = false;
    }
}

async function testFlag() {
    const code = $('test-code').value;
    if (!code) { alert('Select a flag first'); return; }
    const params = { flag_code: code };
    const uid = $('test-uid').value.trim();
    const tier = $('test-tier').value.trim();
    if (uid) params.user_id = uid;
    if (tier) params.user_tier = tier;
    try {
      const d = await exec('FLAGS.EVALUATE', params);
      const box = $('test-result');
      box.classList.remove('hide');
      box.innerHTML = d.enabled
        ? '<div class="alert alert-ok">✓ Flag is <strong>enabled</strong> for this context</div>'
        : '<div class="alert alert-err">✗ Flag is <strong>disabled</strong> for this context</div>';
    } catch (e) {
      $('test-result').classList.remove('hide');
      $('test-result').innerHTML = `<div class="alert alert-err">${esc(e.message)}</div>`;
    }
}

async function overrideFlag() {
    const code = $('ov-code').value;
    const uid = $('ov-uid').value.trim();
    if (!code || !uid) { alert('Select a flag and enter a user ID'); return; }
    const enabled = $('ov-val').value === 'true';
    try {
      await exec('FLAGS.OVERRIDE', { flag_code: code, user_id: uid, enabled });
      $('ov-result').classList.remove('hide');
      $('ov-result').innerHTML = `<div class="alert alert-ok">Override set — user ${esc(uid.slice(0,8))}… will ${enabled ? 'see' : 'not see'} <strong>${esc(code)}</strong></div>`;
    } catch (e) {
      $('ov-result').classList.remove('hide');
      $('ov-result').innerHTML = `<div class="alert alert-err">${esc(e.message)}</div>`;
    }
}

Actions.register({ openCreate, syncTypeFields, saveFlag, testFlag, overrideFlag,
  toggleFlag, editFlag, deleteFlag, toggleTier, closeModalIfSelf });

document.querySelectorAll('[data-close-modal]').forEach(el => {
  el.setAttribute('data-click', 'closeModalIfSelf');
  el.setAttribute('data-with', 'event,el');
});

/* Keep Escape behavior independent of click dispatch. */
document.addEventListener('keydown', e => { if (e.key === 'Escape') closeModals(); });

async function main() {
  if (!TOKEN) {
    $('auth-warn').innerHTML = `<div class="alert alert-err">Not signed in. <a href="/login" class="underline">Sign in</a> to manage feature flags.</div>`;
    return;
  }
  wireUI();
  await loadFlags();
}
main();
