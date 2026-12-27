const API = '/api/v1/execute';
let token = sessionStorage.getItem('bastionary_token');

async function cmd(command, params = {}) {
  const r = await fetch(API, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json', 'Authorization': `Bearer ${token}` },
    body: JSON.stringify({ command, params })
  });
  return r.json();
}

function openModal(id) { document.getElementById(id).style.display = 'flex'; }
function closeModal(id) { document.getElementById(id).style.display = 'none'; }



async function loadProducts() {
  const filterStatus = document.getElementById('filter-status').value;
  const params = {};
  if (filterStatus === 'active') params.is_active = true;
  if (filterStatus === 'inactive') params.is_active = false;

  const r = await cmd('PRODUCT.LIST', params);
  const items = r.data?.products || r.data || [];

  if (!items.length) {
    document.getElementById('products-grid').innerHTML = `
      <div class="glass card" style="grid-column:1/-1;text-align:center;padding:40px">
        <div class="muted mb-3" style="font-size:14px">No products yet</div>
        <button class="btn-primary" data-click="openModal" data-args="${escH(JSON.stringify(['create-modal']))}">Create Your First Product</button>
      </div>`;
    return;
  }

  document.getElementById('products-grid').innerHTML = items.map(p => {
    const id = p.product_id || p.id;
    return `
      <div class="prod-card">
        <div class="flex items-start justify-between mb-3">
          <div>
            <div style="font-size:15px;font-weight:700">${escH(p.name)}</div>
            <code style="font-size:11px;color:#e8702a">${escH(p.slug)}</code>
          </div>
          <span class="pill pill-${p.is_active !== false ? 'green' : 'red'}">${p.is_active !== false ? 'Live' : 'Draft'}</span>
        </div>
        ${p.tagline ? `<p class="muted mb-3" style="font-size:12px">${escH(p.tagline)}</p>` : ''}
        <div class="flex items-center justify-between" style="font-size:12px;color:rgba(255,255,255,0.4)">
          <span>v${escH(p.version || '1.0.0')}</span>
          <span>${escH(p.app_slug || '')}</span>
        </div>
        <div class="flex gap-2 mt-3 pt-3" style="border-top:1px solid rgba(255,255,255,0.06)">
          <button class="btn-green btn-sm" data-click="viewStats" data-args="${escH(JSON.stringify([p.slug]))}">Stats</button>
          <button class="btn-amber btn-sm" data-click="editProduct" data-args="${escH(JSON.stringify([p]))}">Edit</button>
          <button class="btn-danger btn-sm" data-click="deleteProduct" data-args="${escH(JSON.stringify([id, p.name]))}">Delete</button>
        </div>
      </div>`;
  }).join('');
}

async function createProduct() {
  const app_slug = document.getElementById('c-app').value.trim();
  const slug = document.getElementById('c-slug').value.trim();
  const name = document.getElementById('c-name').value.trim();
  
  if (!app_slug || !slug || !name ) {
    alert('App slug, product slug and name are required.'); return;
  }
  const params = {
    app_slug, slug, name,
    version: document.getElementById('c-version').value || '1.0.0',
  };
  const tagline = document.getElementById('c-tagline').value.trim();
  const desc = document.getElementById('c-desc').value.trim();
  if (tagline) params.tagline = tagline;
  if (desc) params.description = desc;

  const r = await cmd('PRODUCT.CREATE', params);
  const el = document.getElementById('create-result');
  if (r.ok) {
    el.innerHTML = '<div class="notice notice-green">Product created.</div>';
    loadProducts();
    setTimeout(() => closeModal('create-modal'), 1200);
  } else {
    el.innerHTML = `<div class="notice notice-red">${escH(r.error || 'Failed')}</div>`;
  }
}

function editProduct(p) {
  document.getElementById('edit-id').value = p.product_id || p.id || p.slug;
  document.getElementById('edit-name').value = p.name;
  document.getElementById('edit-tagline').value = p.tagline || '';
  document.getElementById('edit-version').value = p.version || '';
  document.getElementById('edit-desc').value = p.description || '';
  document.getElementById('edit-result').innerHTML = '';
  openModal('edit-modal');
}

async function saveEdit() {
  const id = document.getElementById('edit-id').value;
  const params = { product_id: id };
  const name = document.getElementById('edit-name').value.trim();
  if (name) params.name = name;
  const tagline = document.getElementById('edit-tagline').value.trim();
  const ver = document.getElementById('edit-version').value.trim();
  const desc = document.getElementById('edit-desc').value.trim();
  if (tagline) params.tagline = tagline;
  if (ver) params.version = ver;
  if (desc) params.description = desc;
  const r = await cmd('PRODUCT.UPDATE', params);
  const el = document.getElementById('edit-result');
  if (r.ok) {
    el.innerHTML = '<div class="notice notice-green">Updated.</div>';
    loadProducts(); setTimeout(() => closeModal('edit-modal'), 1200);
  } else {
    el.innerHTML = `<div class="notice notice-red">${escH(r.error || 'Failed')}</div>`;
  }
}

async function viewStats(slug) {
  const r = await cmd('PRODUCT.STATS', { product_slug: slug });
  const d = r.data || {};
  document.getElementById('stats-content').innerHTML = `
    <div class="grid grid-cols-2 gap-4 mb-4">
      ${Object.entries(d).map(([k, v]) => `
        <div class="stat"><div class="v">${typeof v === 'number' ? v.toLocaleString() : escH(v)}</div><div class="l">${escH(k.replace(/_/g,' '))}</div></div>`).join('')}
    </div>`;
  openModal('stats-modal');
}

async function deleteProduct(id, name) {
  if (!confirm(`Delete product "${name}"? This cannot be undone.`)) return;
  const r = await cmd('PRODUCT.DELETE', { product_id: id });
  if (r.ok) loadProducts();
  else alert(r.error || 'Failed');
}

loadProducts();

Actions.register({ openModal, closeModal, loadProducts, createProduct, editProduct, saveEdit, viewStats, deleteProduct });
