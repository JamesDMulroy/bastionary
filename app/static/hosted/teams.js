const API = location.origin;
let TOKEN = sessionStorage.getItem('bastionary_token') || '';
let STATE = { teams: [], selected: null, members: [], me: null };

function $(id) { return document.getElementById(id); }
function esc(s) { return String(s == null ? '' : s).replace(/[&<>"']/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c])); }
function initials(s) {
  const parts = String(s || '?').trim().split(/\s+/).filter(Boolean);
  if (parts.length >= 2) return (parts[0][0] + parts[1][0]).toUpperCase();
  return (parts[0] || '?').slice(0, 2).toUpperCase();
}
function relTime(iso) {
  if (!iso) return '';
  const diff = (Date.now() - new Date(iso).getTime()) / 1000;
  if (diff < 60) return 'just now';
  if (diff < 3600) return Math.floor(diff / 60) + 'm ago';
  if (diff < 86400) return Math.floor(diff / 3600) + 'h ago';
  return Math.floor(diff / 86400) + 'd ago';
}

async function exec(command, params = {}) {
  if (!TOKEN) throw new Error('Not signed in');
  const r = await bxFetch(`${API}/api/v1/execute`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json', Authorization: `Bearer ${TOKEN}` },
    body: JSON.stringify({ command, params }),
  });
  const body = await bxJson(r);
  if (!r.ok || body.ok === false) {
    const msg = (body.error && (body.error.message || body.error)) || body.detail || 'Command failed';
    throw new Error(typeof msg === 'string' ? msg : JSON.stringify(msg));
  }
  return body.data;
}

function showAlert(id, kind, msg) {
  const el = $(id);
  el.innerHTML = `<div class="alert alert-${kind}">${esc(msg)}</div>`;
  if (kind === 'ok') setTimeout(() => { el.innerHTML = ''; }, 3000);
}

if (!TOKEN) {
  $('auth-warn').innerHTML = `<div class="alert alert-err">You're not signed in. <a href="/login" class="underline">Sign in</a> to manage teams.</div>`;
}

// ────────────────────────────────────────────────────────────────────
async function loadMe() {
  try { STATE.me = await exec('USER.ME', {}); } catch (e) {}
}
async function loadTeams() {
  try {
    const d = await exec('TEAM.LIST', {});
    STATE.teams = Array.isArray(d) ? d : (d.items || d.teams || []);
    renderTeams();
    if (STATE.teams.length && !STATE.selected) selectTeam(STATE.teams[0]);
    else if (!STATE.teams.length) { STATE.selected = null; showDetail(); }
  } catch (e) {
    showAlert('team-alert', 'err', e.message);
  }
}

function renderTeams() {
  $('team-count').textContent = STATE.teams.length;
  const list = $('team-list');
  if (!STATE.teams.length) {
    list.innerHTML = '<div class="muted text-sm">No teams yet. Create one to get started.</div>';
    return;
  }
  list.innerHTML = STATE.teams.map(t => {
    const isActive = STATE.selected && t.id === STATE.selected.id;
    const name = t.name || t.slug || 'Team';
    return `
      <div class="team-row ${isActive ? 'active' : ''}" data-team-id="${esc(t.id)}">
        <div class="team-avatar">${esc(initials(name))}</div>
        <div class="flex-1 min-w-0">
          <div class="text-sm font-semibold truncate">${esc(name)}</div>
          <div class="mono text-[11px] text-white/60 truncate">${esc(t.slug || '')}</div>
        </div>
      </div>
    `;
  }).join('');
  list.querySelectorAll('[data-team-id]').forEach(row => {
    row.addEventListener('click', () => {
      const t = STATE.teams.find(x => x.id === row.dataset.teamId);
      if (t) selectTeam(t);
    });
  });
}

function selectTeam(t) {
  STATE.selected = t;
  renderTeams();
  showDetail();
  loadMembers();
}

function showDetail() {
  const show = !!STATE.selected;
  $('team-detail').classList.toggle('hide', !show);
  $('team-detail-empty-hide').classList.toggle('hide', show);
  if (!show) return;
  const t = STATE.selected;
  $('d-avatar').textContent = initials(t.name || t.slug);
  $('d-name').textContent = t.name || t.slug || 'Team';
  $('d-slug').textContent = t.slug || '';
  const bits = [];
  if (t.plan) bits.push(t.plan);
  if (t.max_members) bits.push(`max ${t.max_members} members`);
  if (t.created_at) bits.push('created ' + relTime(t.created_at));
  $('d-meta').textContent = bits.join(' · ');
}

async function loadMembers() {
  if (!STATE.selected) return;
  try {
    const d = await exec('MEMBER.LIST', { team_id: STATE.selected.id });
    STATE.members = d.items || d.members || [];
    renderMembers();
  } catch (e) {
    $('d-members').innerHTML = `<div class="muted text-sm">${esc(e.message)}</div>`;
  }
}

function renderMembers() {
  const members = STATE.members;
  $('d-member-count').textContent = `${members.length} member${members.length === 1 ? '' : 's'}`;
  if (!members.length) {
    $('d-members').innerHTML = '<div class="muted text-sm">No members yet. Invite your first teammate.</div>';
    return;
  }
  const meId = STATE.me?.id;
  $('d-members').innerHTML = members.map(m => {
    const name = m.user_display_name || m.display_name || m.user_email || m.email || m.user_id;
    const email = m.user_email || m.email || '';
    const role = (m.role || 'member').toLowerCase();
    const roleCls = role === 'owner' ? 'pill-red' : (role === 'admin' ? 'pill-amber' : 'pill-purple');
    const isMe = meId && m.user_id === meId;
    const canModify = !isMe && role !== 'owner';
    return `
      <div class="member-row">
        <div class="avatar-sm">${esc(initials(name))}</div>
        <div class="min-w-0">
          <div class="font-semibold truncate">${esc(name)} ${isMe ? '<span class="pill pill-blue ml-1">you</span>' : ''}</div>
          <div class="muted text-[11px] mono truncate">${esc(email)}</div>
        </div>
        <div><span class="pill ${roleCls}">${esc(role)}</span></div>
        <div>
          ${canModify ? `
            <select class="bg-black/40 border border-white/10 rounded-md px-2 py-1 text-xs mr-1" data-role="${esc(m.user_id)}">
              <option value="member" ${role==='member'?'selected':''}>member</option>
              <option value="admin" ${role==='admin'?'selected':''}>admin</option>
            </select>
            <button class="btn-danger" data-remove="${esc(m.user_id)}">Remove</button>
          ` : ''}
        </div>
      </div>
    `;
  }).join('');

  $('d-members').querySelectorAll('[data-role]').forEach(sel => {
    sel.addEventListener('change', async () => {
      try {
        await exec('MEMBER.UPDATE_ROLE', { team_id: STATE.selected.id, user_id: sel.dataset.role, role: sel.value });
        showAlert('d-alert', 'ok', 'Role updated.');
        loadMembers();
      } catch (e) { showAlert('d-alert', 'err', e.message); }
    });
  });
  $('d-members').querySelectorAll('[data-remove]').forEach(btn => {
    btn.addEventListener('click', async () => {
      if (!confirm('Remove this member from the team?')) return;
      btn.disabled = true;
      try {
        await exec('MEMBER.REMOVE', { team_id: STATE.selected.id, user_id: btn.dataset.remove });
        showAlert('d-alert', 'ok', 'Member removed.');
        loadMembers();
      } catch (e) { showAlert('d-alert', 'err', e.message); }
      finally { btn.disabled = false; }
    });
  });
}

// ────────────────────────────────────────────────────────────────────
// Modals
// ────────────────────────────────────────────────────────────────────
function openModal(id) { $(id).classList.add('open'); }
function closeModal(id) { $(id).classList.remove('open'); }
document.querySelectorAll('[data-close-modal]').forEach(b =>
  b.addEventListener('click', () => document.querySelectorAll('.modal-bg.open').forEach(m => m.classList.remove('open')))
);
document.addEventListener('keydown', e => { if (e.key === 'Escape') document.querySelectorAll('.modal-bg.open').forEach(m => m.classList.remove('open')); });

$('btn-create').addEventListener('click', () => {
  $('c-name').value = $('c-slug').value = $('c-desc').value = '';
  $('c-max').value = 10;
  $('c-plan').value = 'free';
  $('create-alert').innerHTML = '';
  openModal('modal-create');
  setTimeout(() => $('c-name').focus(), 50);
});

$('btn-submit-create').addEventListener('click', async () => {
  const params = { name: $('c-name').value.trim() };
  if (!params.name) { showAlert('create-alert', 'err', 'Name required.'); return; }
  const slug = $('c-slug').value.trim(); if (slug) params.slug = slug;
  const desc = $('c-desc').value.trim(); if (desc) params.description = desc;
  params.plan = $('c-plan').value;
  const mx = parseInt($('c-max').value, 10); if (mx > 0) params.max_members = mx;
  const btn = $('btn-submit-create'); btn.disabled = true;
  try {
    const d = await exec('TEAM.CREATE', params);
    showAlert('create-alert', 'ok', 'Team created.');
    setTimeout(async () => {
      closeModal('modal-create');
      await loadTeams();
      const created = STATE.teams.find(t => t.id === d.id);
      if (created) selectTeam(created);
    }, 500);
  } catch (e) { showAlert('create-alert', 'err', e.message); }
  finally { btn.disabled = false; }
});

$('btn-invite').addEventListener('click', () => {
  $('i-email').value = '';
  $('i-role').value = 'member';
  $('invite-alert').innerHTML = '';
  openModal('modal-invite');
  setTimeout(() => $('i-email').focus(), 50);
});
$('btn-submit-invite').addEventListener('click', async () => {
  const email = $('i-email').value.trim();
  const role = $('i-role').value;
  if (!email) { showAlert('invite-alert', 'err', 'Email required.'); return; }
  const btn = $('btn-submit-invite'); btn.disabled = true;
  try {
    await exec('MEMBER.INVITE', { team_id: STATE.selected.id, email, role });
    showAlert('invite-alert', 'ok', 'Invite sent.');
    setTimeout(() => { closeModal('modal-invite'); loadMembers(); }, 600);
  } catch (e) { showAlert('invite-alert', 'err', e.message); }
  finally { btn.disabled = false; }
});

$('btn-delete-team').addEventListener('click', async () => {
  if (!STATE.selected) return;
  if (!confirm(`Delete team "${STATE.selected.name}"? This cannot be undone.`)) return;
  try {
    await exec('TEAM.DELETE', { team_id: STATE.selected.id });
    STATE.selected = null;
    await loadTeams();
    showAlert('team-alert', 'ok', 'Team deleted.');
  } catch (e) {
    showAlert('d-alert', 'err', e.message);
  }
});

// ────────────────────────────────────────────────────────────────────
if (TOKEN) {
  (async () => {
    await loadMe();
    await loadTeams();
  })();
}
