const API = '/api/v1/execute';
const TOKEN = sessionStorage.getItem('bastionary_token');
const STATE = { roles: [], perms: [], selected: null, editId: null, selPerms: new Set() };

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

function showAlert(id, kind, msg) {
  const el = $(id);
  el.innerHTML = `<div class="alert alert-${kind}">${esc(msg)}</div>`;
  if (kind === 'ok') setTimeout(() => { el.innerHTML = ''; }, 3000);
}

function renderRoles() {
  const roles = STATE.roles;
  $('stat-roles').textContent = roles.length;
  $('stat-sys').textContent = roles.filter(r => r.is_system).length;
  $('stat-custom').textContent = roles.filter(r => !r.is_system).length;

  const sel = $('a-role');
  sel.innerHTML = '<option value="">Select role…</option>' +
    roles.map(r => `<option value="${esc(r.id)}">${esc(r.name)}</option>`).join('');

  if (roles.length === 0) {
    $('role-empty').classList.remove('hide');
    $('role-list').innerHTML = '';
    return;
  }
  $('role-empty').classList.add('hide');
  $('role-list').innerHTML = roles.map(r => `
    <div class="role-row${STATE.selected === r.id ? ' selected' : ''}" data-rid="${esc(r.id)}" data-click="selectRole" data-args="${esc(JSON.stringify([r.id]))}">
      <div class="flex items-center justify-between">
        <div class="font-semibold text-sm">${esc(r.name)}</div>
        ${r.is_system ? '<span class="pill pill-gray">system</span>' : '<span class="pill pill-purple">custom</span>'}
      </div>
      ${r.description ? `<div class="muted text-xs mt-0.5">${esc(r.description)}</div>` : ''}
    </div>
  `).join('');
}

function selectRole(rid) {
  STATE.selected = rid;
  const role = STATE.roles.find(r => r.id === rid);
  renderRoles();
  if (!role) return;
  $('detail-empty').classList.add('hide');
  $('detail-body').classList.remove('hide');
  $('d-name').textContent = role.name;
  $('d-desc').textContent = role.description || '';
  const pcs = role.permission_codes || [];
  $('d-perms').innerHTML = pcs.map(p => `<span class="perm-chip">${esc(p)}</span>`).join('');
  $('d-perms-empty').classList.toggle('hide', pcs.length > 0);
}

function deleteSelectedRole() {
  const role = STATE.roles.find(r => r.id === STATE.selected);
  if (role) deleteRole(role.id, role.name);
}

function editSelectedRole() {
  const role = STATE.roles.find(r => r.id === STATE.selected);
  if (role) openEdit(role);
}

async function deleteRole(rid, name) {
  if (!confirm('Delete role "' + name + '"?')) return;
  try {
    await exec('ROLE.DELETE', { role_id: rid });
    STATE.selected = null;
    $('detail-empty').classList.remove('hide');
    $('detail-body').classList.add('hide');
    await loadAll();
  } catch (e) { alert('Delete failed: ' + e.message); }
}

function renderPermChips() {
  const perms = STATE.perms;
  $('perm-chips').innerHTML = perms.map(p => {
    const code = p.code || p.name || p;
    const on = STATE.selPerms.has(code);
    return `<div class="sel-chip${on?' on':''}" data-pcode="${esc(code)}" data-click="togglePerm" data-args="${esc(JSON.stringify([code]))}">${esc(code)}</div>`;
  }).join('');
  if (perms.length === 0) $('perm-chips').innerHTML = '<span class="muted text-xs">No permissions defined yet.</span>';
}

function togglePerm(code) {
  STATE.selPerms.has(code) ? STATE.selPerms.delete(code) : STATE.selPerms.add(code);
  renderPermChips();
}

function openCreate() {
  STATE.editId = null;
  $('m-title').textContent = 'New role';
  $('btn-save-role').textContent = 'Create role';
  $('f-rname').value = ''; $('f-rdesc').value = '';
  STATE.selPerms = new Set();
  renderPermChips();
  $('role-err').innerHTML = '';
  $('m-role').classList.add('open');
  setTimeout(() => $('f-rname').focus(), 50);
}

function openEdit(role) {
  STATE.editId = role.id;
  $('m-title').textContent = 'Edit role';
  $('btn-save-role').textContent = 'Save changes';
  $('f-rname').value = role.name;
  $('f-rdesc').value = role.description || '';
  STATE.selPerms = new Set(role.permission_codes || []);
  renderPermChips();
  $('role-err').innerHTML = '';
  $('m-role').classList.add('open');
}

function closeModals() { document.querySelectorAll('.modal-bg').forEach(m => m.classList.remove('open')); }

async function loadAll() {
  try {
    const [rd, pd] = await Promise.all([
      exec('ROLE.LIST', {}),
      exec('PERM.LIST', {}),
    ]);
    STATE.roles = rd.items || [];
    STATE.perms = pd.items || [];
    $('stat-perms').textContent = STATE.perms.length;
    renderRoles();
  } catch (e) {
    $('auth-warn').innerHTML = `<div class="alert alert-err">${esc(e.message)}</div>`;
  }
}

async function saveRole() {
  const name = $('f-rname').value.trim();
  if (!name) { $('role-err').innerHTML = '<div class="alert alert-err">Name required</div>'; return; }
  const params = { name, description: $('f-rdesc').value.trim(), permission_codes: Array.from(STATE.selPerms) };
  if (STATE.editId) params.role_id = STATE.editId;
  $('btn-save-role').disabled = true;
  try {
    await exec(STATE.editId ? 'ROLE.UPDATE' : 'ROLE.CREATE', params);
    closeModals();
    await loadAll();
  } catch (e) {
    $('role-err').innerHTML = `<div class="alert alert-err">${esc(e.message)}</div>`;
  } finally { $('btn-save-role').disabled = false; }
}

async function assignRole() {
  const uid = $('a-uid').value.trim();
  const rid = $('a-role').value;
  if (!uid || !rid) { showAlert('assign-alert', 'err', 'User ID and role required'); return; }
  try {
    await exec('PERM.ASSIGN_ROLE', { user_id: uid, role_id: rid });
    showAlert('assign-alert', 'ok', 'Role assigned.');
  } catch (e) { showAlert('assign-alert', 'err', e.message); }
}

async function removeRole() {
  const uid = $('a-uid').value.trim();
  const rid = $('a-role').value;
  if (!uid || !rid) { showAlert('assign-alert', 'err', 'User ID and role required'); return; }
  if (!confirm('Remove this role from the user?')) return;
  try {
    await exec('PERM.REMOVE_ROLE', { user_id: uid, role_id: rid });
    showAlert('assign-alert', 'ok', 'Role removed.');
  } catch (e) { showAlert('assign-alert', 'err', e.message); }
}

async function lookupUser() {
  const uid = $('lu-uid').value.trim();
  if (!uid) { alert('Enter a user ID'); return; }
  try {
    const d = await exec('PERM.USER_PERMS', { user_id: uid });
    const box = $('lookup-result');
    box.classList.remove('hide');
    const roles = d.roles || [];
    const perms = d.permissions || d.permission_codes || [];
    box.innerHTML = `
      <div class="text-xs font-semibold uppercase tracking-wider text-white/60 mb-2">Assigned roles</div>
      <div class="flex flex-wrap gap-2 mb-3">${roles.length ? roles.map(r => `<span class="pill pill-purple">${esc(r.name || r)}</span>`).join('') : '<span class="muted text-xs">none</span>'}</div>
      <div class="text-xs font-semibold uppercase tracking-wider text-white/60 mb-2">Effective permissions</div>
      <div class="flex flex-wrap gap-1">${perms.length ? perms.map(p => `<span class="perm-chip">${esc(p.code || p)}</span>`).join('') : '<span class="muted text-xs">none</span>'}</div>
    `;
  } catch (e) {
    $('lookup-result').classList.remove('hide');
    $('lookup-result').innerHTML = `<div class="alert alert-err">${esc(e.message)}</div>`;
  }
}

function closeModalIfBackdrop(ev, el) { if (ev.target === el) closeModals(); }
document.addEventListener('keydown', e => { if (e.key === 'Escape') closeModals(); });

async function main() {
  if (!TOKEN) {
    $('auth-warn').innerHTML = `<div class="alert alert-err">Not signed in. <a href="/login" class="underline">Sign in</a> to manage roles.</div>`;
    return;
  }
  await loadAll();
}
main();

Actions.register({ openCreate, editSelectedRole, deleteSelectedRole, selectRole, togglePerm,
  saveRole, assignRole, removeRole, lookupUser, closeModals, closeModalIfBackdrop });
