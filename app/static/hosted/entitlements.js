const API = '/api/v1/execute';
const TOKEN = sessionStorage.getItem('bastionary_token');
const TIERS = ['free','starter','pro','enterprise'];
const STATE = { products: [], entitlements: [], selectedProduct: null, tierFilter: '' };

function $(id) { return document.getElementById(id); }
function esc(s) { return String(s ?? '').replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c])); }

async function exec(command, params = {}) {
  if (!TOKEN) throw new Error('Not signed in');
  const r = await fetch(API, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json', 'Authorization': 'Bearer ' + TOKEN },
    body: JSON.stringify({ command, params }),
  });
  const body = await r.json();
  if (!body.ok) throw new Error(body.error?.message || body.detail || 'Command failed');
  return body.data;
}

function showAlert(id, kind, msg) {
  const el = $(id);
  el.innerHTML = `<div class="alert alert-${kind}">${esc(msg)}</div>`;
  if (kind === 'ok') setTimeout(() => { el.innerHTML = ''; }, 3000);
}

async function loadProducts() {
  try {
    const d = await exec('PRODUCT.LIST', {});
    STATE.products = d.items || [];
    const sel = $('product-select');
    if (STATE.products.length === 0) {
      sel.innerHTML = '<option value="">No products found</option>';
      $('no-product').classList.remove('hide');
    } else {
      $('no-product').classList.add('hide');
      sel.innerHTML = '<option value="">Select a product…</option>' +
        STATE.products.map(p => `<option value="${esc(p.id)}">${esc(p.name || p.slug)}</option>`).join('');
    }
  } catch (e) {
    $('auth-warn').innerHTML = `<div class="alert alert-err">${esc(e.message)}</div>`;
  }
}

async function loadEntitlements() {
  if (!STATE.selectedProduct) {
    $('matrix-empty').classList.remove('hide');
    $('matrix-wrap').classList.add('hide');
    return;
  }
  const params = { product_id: STATE.selectedProduct };
  if (STATE.tierFilter) params.tier = STATE.tierFilter;
  try {
    const d = await exec('ENTITLEMENT.LIST', params);
    STATE.entitlements = d.entitlements || d.items || [];
    renderMatrix();
  } catch (e) {
    STATE.entitlements = [];
    renderMatrix();
  }
}

function renderMatrix() {
  const items = STATE.entitlements;
  // Group by feature_key
  const byKey = {};
  items.forEach(e => {
    if (!byKey[e.feature_key]) byKey[e.feature_key] = {};
    byKey[e.feature_key][e.tier] = e;
  });
  const keys = Object.keys(byKey);
  const tiers = STATE.tierFilter ? [STATE.tierFilter] : TIERS;

  if (keys.length === 0) {
    $('matrix-empty').classList.remove('hide');
    $('matrix-wrap').classList.add('hide');
    return;
  }
  $('matrix-empty').classList.add('hide');
  $('matrix-wrap').classList.remove('hide');

  // Header
  $('matrix-header').innerHTML = '<th>Feature</th>' + tiers.map(t => `<th class="tier">${esc(t)}</th>`).join('');

  // Rows
  $('matrix-body').innerHTML = keys.map(key => {
    const cells = tiers.map(tier => {
      const e = byKey[key][tier];
      if (!e) {
        return `<td class="tier-cell">
          <div class="entitlement-cell">
            <span class="cross">—</span>
            <span class="cell-edit" data-click="openSetModal" data-args="${esc(JSON.stringify([key, tier]))}">Set</span>
          </div>
        </td>`;
      }
      const val = e.limit_value ? `<span class="cell-val">${esc(e.limit_value)}</span>` : '';
      return `<td class="tier-cell">
        <div class="entitlement-cell">
          ${e.enabled ? '<span class="check">✓</span>' : '<span class="cross">✗</span>'}
          ${val}
          <span class="cell-edit" data-click="openSetModal" data-args="${esc(JSON.stringify([key, tier, String(e.enabled), e.limit_value || '', e.description || '']))}">Edit</span>
        </div>
      </td>`;
    }).join('');
    return `<tr><td class="mono text-xs font-semibold" style="color:#ddd6fe">${esc(key)}<div class="muted text-xs font-normal">${esc(byKey[key][Object.keys(byKey[key])[0]]?.description || '')}</div></td>${cells}</tr>`;
  }).join('');

}

function openSetModal(key, tier, enabled, limit, desc) {
  $('f-fkey').value = key || '';
  $('f-fdesc').value = desc || '';
  $('f-ftier').value = tier || 'pro';
  $('f-fenabled').value = enabled === 'false' ? 'false' : 'true';
  $('f-flimit').value = limit || '';
  $('feat-err').innerHTML = '';
  $('m-feat').classList.add('open');
}

function closeModals() { document.querySelectorAll('.modal-bg').forEach(m => m.classList.remove('open')); }
function openNewModal() { openSetModal('', '', 'true', '', ''); }

function handleProductChange() {
  STATE.selectedProduct = $('product-select').value || null;
  loadEntitlements();
}
function handleTierChange() {
  STATE.tierFilter = $('tier-filter').value;
  loadEntitlements();
}

async function saveFeature() {
  const key = $('f-fkey').value.trim();
  const tier = $('f-ftier').value;
  if (!STATE.selectedProduct) { $('feat-err').innerHTML = '<div class="alert alert-err">Select a product first</div>'; return; }
  if (!key) { $('feat-err').innerHTML = '<div class="alert alert-err">Feature key required</div>'; return; }
  const params = {
    product_id: STATE.selectedProduct,
    feature_key: key,
    tier,
    enabled: $('f-fenabled').value === 'true',
    description: $('f-fdesc').value.trim(),
  };
  const lim = $('f-flimit').value.trim();
  if (lim) params.limit_value = parseInt(lim, 10);
  $('btn-save-feat').disabled = true;
  try {
    await exec('ENTITLEMENT.SET', params);
    closeModals();
    await loadEntitlements();
  } catch (e) {
    $('feat-err').innerHTML = `<div class="alert alert-err">${esc(e.message)}</div>`;
  } finally { $('btn-save-feat').disabled = false; }
}

async function setOverride() {
  const uid = $('ov-uid').value.trim();
  const feat = $('ov-feat').value.trim();
  if (!uid || !feat) { showAlert('ov-alert','err','User ID and feature key required'); return; }
  const params = { user_id: uid, feature_key: feat, enabled: $('ov-enabled').value === 'true' };
  const lim = $('ov-limit').value.trim();
  if (lim) params.limit_value = parseInt(lim, 10);
  try {
    await exec('ENTITLEMENT.OVERRIDE', params);
    showAlert('ov-alert','ok','Override saved.');
  } catch (e) { showAlert('ov-alert','err',e.message); }
}

async function checkEntitlement() {
  const feat = $('chk-feat').value.trim();
  if (!STATE.selectedProduct || !feat) { alert('Select a product and enter a feature key'); return; }
  const params = { product_id: STATE.selectedProduct, feature_key: feat };
  const uid = $('chk-uid').value.trim();
  if (uid) params.user_id = uid;
  try {
    const d = await exec('ENTITLEMENT.CHECK', params);
    const box = $('chk-result');
    box.classList.remove('hide');
    const lim = d.limit_value ? ` (limit: ${d.limit_value})` : '';
    box.innerHTML = d.enabled
      ? `<div class="alert alert-ok">✓ Entitled to <strong>${esc(feat)}</strong>${esc(lim)}</div>`
      : `<div class="alert alert-err">✗ Not entitled to <strong>${esc(feat)}</strong></div>`;
  } catch (e) {
    $('chk-result').classList.remove('hide');
    $('chk-result').innerHTML = `<div class="alert alert-err">${esc(e.message)}</div>`;
  }
}

document.addEventListener('keydown', e => { if (e.key === 'Escape') closeModals(); });

async function main() {
  if (!TOKEN) {
    $('auth-warn').innerHTML = `<div class="alert alert-err">Not signed in. <a href="/login" class="underline">Sign in</a> to manage entitlements.</div>`;
    return;
  }
  await loadProducts();
}
async function explainEntitlement() {
  const feat = $("chk-feat").value.trim();
  if (!STATE.selectedProduct || !feat) { alert("Select a product and enter a feature key"); return; }
  const params = { product_id: STATE.selectedProduct, feature_key: feat };
  const uid = $("chk-uid").value.trim();
  if (uid) params.user_id = uid;
  try {
    const d = await exec("ENTITLEMENT.EXPLAIN", params);
    $("expl-result").classList.remove("hide");
    const head = `<div class="alert ${d.entitled ? "alert-ok" : "alert-err"}">${esc(d.reason)} - source: ${esc(d.source)}, tier: ${esc(d.tier || "-")}</div>`;
    const steps = (d.steps || []).map(s => `<div class="text-xs muted">${esc(s.step)} -&gt; ${esc(s.result)}</div>`).join("");
    $("expl-result").innerHTML = head + steps;
  } catch (e) {
    $("expl-result").classList.remove("hide");
    $("expl-result").innerHTML = `<div class="alert alert-err">${esc(e.message)}</div>`;
  }
}

$('btn-override').setAttribute('data-click', 'setOverride');
$('btn-check').setAttribute('data-click', 'checkEntitlement');
$('btn-explain').setAttribute('data-click', 'explainEntitlement');

Actions.register({
  closeModals,
  openNewModal,
  openSetModal,
  saveFeature,
  setOverride,
  checkEntitlement,
  explainEntitlement,
  handleProductChange,
  handleTierChange,
});

main();
