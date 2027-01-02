const API = window.location.origin;
function token() {
  return sessionStorage.getItem('bastionary_token');
}
async function cmd(command, params = {}) {
  const t = token();
  if (!t) throw new Error('Not signed in');
  const r = await bxFetch(`${API}/api/v1/execute`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json', 'Authorization': `Bearer ${t}` },
    body: JSON.stringify({ command, params }),
  });
  const d = await bxJson(r);
  if (!r.ok || d.ok === false) throw new Error((d.error && d.error.message) || d.detail || 'API error');
  return d.data || d;
}

function switchTab(name, btn) {
  document.querySelectorAll('[id^="tab-"]').forEach(t => t.classList.add('hidden'));
  document.querySelectorAll('.tab-btn').forEach(b => b.classList.remove('active'));
  document.getElementById('tab-' + name).classList.remove('hidden');
  btn.classList.add('active');
  if (name === 'stacks') loadStacks();
}

function statusDot(status) {
  const cls = { running:'pulse-green', stopped:'pulse-red', degraded:'pulse-yellow' }[status] || '';
  return `<span class="pulse ${cls}"></span>`;
}

function statusPill(status) {
  const cls = { running:'pill-running', stopped:'pill-stopped', degraded:'pill-degraded' }[status] || 'pill-unknown';
  return `<span class="pill ${cls}">${escH(status || 'unknown')}</span>`;
}

async function loadServices() {
  const list = document.getElementById('svc-list');
  list.innerHTML = '<div class="text-white/60 text-sm">Loading…</div>';
  try {
    const data = await cmd('SERVICE.LIST', {});
    const svcs = data.services || data.items || (Array.isArray(data) ? data : []);
    if (!svcs.length) { list.innerHTML = '<div class="text-white/60 text-sm">No services registered.</div>'; return; }
    list.innerHTML = svcs.map(s => `
      <div class="glass rounded-xl p-5 flex items-center justify-between gap-4">
        <div class="flex items-center gap-3 min-w-0">
          ${statusDot(s.status)}
          <div class="min-w-0">
            <div class="flex items-center gap-2">
              <span class="font-semibold">${escH(s.name || s.service_name || s.id)}</span>
              ${statusPill(s.status)}
              ${s.version ? `<span class="text-xs text-white/60">v${escH(s.version)}</span>` : ''}
            </div>
            <div class="text-xs text-white/50 mt-0.5">${escH(s.host || '')}${s.port ? ':'+escH(s.port) : ''} · ${escH(s.description || '')}</div>
          </div>
        </div>
        <div class="flex gap-2 shrink-0">
          <button class="btn btn-ghost text-xs py-1.5" data-click="svcHealth" data-args="${escH(JSON.stringify([s.name || s.id]))}">Health</button>
          <button class="btn btn-ghost text-xs py-1.5" data-click="svcRestart" data-args="${escH(JSON.stringify([s.name || s.id]))}">Restart</button>
          <button class="btn btn-danger text-xs py-1.5" data-click="svcStop" data-args="${escH(JSON.stringify([s.name || s.id]))}">Stop</button>
        </div>
      </div>`).join('');
  } catch (e) { list.innerHTML = `<div class="text-red-300 text-sm">${escH(e.message)}</div>`; }
}

async function svcHealth(name) {
  try {
    const data = await cmd('SERVICE.HEALTH', { service_name: name });
    alert(JSON.stringify(data, null, 2));
  } catch (e) { alert(e.message); }
}

async function checkAllHealth() {
  try {
    const data = await cmd('SERVICE.HEALTH_ALL', {});
    alert(JSON.stringify(data, null, 2));
  } catch (e) { alert(e.message); }
}

async function svcRestart(name) {
  if (!confirm(`Restart service "${name}"?`)) return;
  try { await cmd('SERVICE.RESTART', { service_name: name }); loadServices(); }
  catch (e) { alert(e.message); }
}

async function svcStop(name) {
  if (!confirm(`Stop service "${name}"?`)) return;
  try { await cmd('SERVICE.STOP', { service_name: name }); loadServices(); }
  catch (e) { alert(e.message); }
}

async function loadStacks() {
  const list = document.getElementById('stack-list');
  list.innerHTML = '<div class="text-white/60 text-sm">Loading…</div>';
  try {
    const data = await cmd('SERVICE.STACK_LIST', {});
    const stacks = data.stacks || data.items || (Array.isArray(data) ? data : []);
    if (!stacks.length) { list.innerHTML = '<div class="text-white/60 text-sm">No stacks defined.</div>'; return; }
    list.innerHTML = stacks.map(s => `
      <div class="glass rounded-xl p-4 flex items-center justify-between">
        <div>
          <span class="font-semibold">${escH(s.name)}</span>
          <span class="text-xs text-white/50 ml-2">${(s.services || []).length} services</span>
        </div>
        <div class="flex gap-2">
          <button class="btn btn-ghost text-xs py-1.5" data-click="startStack" data-args="${escH(JSON.stringify([s.name]))}">▶ Start</button>
          <button class="btn btn-danger text-xs py-1.5" data-click="stopStack" data-args="${escH(JSON.stringify([s.name]))}">■ Stop</button>
        </div>
      </div>`).join('');
  } catch (e) { list.innerHTML = `<div class="text-red-300 text-sm">${escH(e.message)}</div>`; }
}

async function startStack(name) {
  try { await cmd('SERVICE.START_STACK', { stack_name: name }); alert('Stack started.'); }
  catch (e) { alert(e.message); }
}

async function stopStack(name) {
  if (!confirm(`Stop stack "${name}"?`)) return;
  try { await cmd('SERVICE.STOP_STACK', { stack_name: name }); alert('Stack stopped.'); }
  catch (e) { alert(e.message); }
}

async function defineStack() {
  const name = document.getElementById('stack-name').value.trim();
  const rawDef = document.getElementById('stack-def').value.trim();
  const msg = document.getElementById('stack-def-msg');
  if (!name) { msg.innerHTML = '<span class="text-red-300">Stack name required</span>'; return; }
  msg.innerHTML = '<span class="text-white/60">Saving…</span>';
  try {
    const def = rawDef ? JSON.parse(rawDef) : {};
    def.name = name;
    const svcs = document.getElementById('stack-services').value.trim();
    if (svcs && !def.services) def.services = svcs.split(',').map(s => s.trim());
    await cmd('SERVICE.STACK_DEFINE', { definition: def });
    msg.innerHTML = '<span class="text-green-300">✓ Stack defined.</span>';
    loadStacks();
  } catch (e) { msg.innerHTML = `<span class="text-red-300">✗ ${escH(e.message)}</span>`; }
}

async function getConfig() {
  const svc = document.getElementById('cfg-get-svc').value.trim();
  const key = document.getElementById('cfg-get-key').value.trim();
  const out = document.getElementById('cfg-get-out');
  if (!svc) { alert('Service name required'); return; }
  out.classList.remove('hidden');
  out.textContent = 'Loading…';
  try {
    const params = { service_name: svc };
    if (key) params.key = key;
    const cmd_name = key ? 'SERVICE.CONFIG_GET' : 'SERVICE.CONFIG_LIST';
    const data = await cmd(cmd_name, params);
    out.textContent = JSON.stringify(data, null, 2);
  } catch (e) { out.textContent = 'Error: ' + e.message; }
}

async function setConfig() {
  const svc = document.getElementById('cfg-set-svc').value.trim();
  const key = document.getElementById('cfg-set-key').value.trim();
  const valStr = document.getElementById('cfg-set-val').value.trim();
  const msg = document.getElementById('cfg-set-msg');
  if (!svc || !key) { msg.innerHTML = '<span class="text-red-300">Service and key required</span>'; return; }
  msg.innerHTML = '<span class="text-white/60">Setting…</span>';
  try {
    let val;
    try { val = JSON.parse(valStr); } catch { val = valStr; }
    await cmd('SERVICE.CONFIG_SET', { service_name: svc, key, value: val });
    msg.innerHTML = '<span class="text-green-300">✓ Config set.</span>';
  } catch (e) { msg.innerHTML = `<span class="text-red-300">✗ ${escH(e.message)}</span>`; }
}

async function meshEnable() {
  const svc = document.getElementById('mesh-svc').value.trim();
  const msg = document.getElementById('mesh-msg');
  if (!svc) { msg.innerHTML = '<span class="text-red-300">Service name required</span>'; return; }
  try { await cmd('SERVICE.MESH.ENABLE', { service_name: svc }); msg.innerHTML = '<span class="text-green-300">✓ Mesh enabled.</span>'; }
  catch (e) { msg.innerHTML = `<span class="text-red-300">✗ ${escH(e.message)}</span>`; }
}

async function meshDisable() {
  const svc = document.getElementById('mesh-svc').value.trim();
  const msg = document.getElementById('mesh-msg');
  if (!svc) { msg.innerHTML = '<span class="text-red-300">Service name required</span>'; return; }
  if (!confirm(`Disable the mesh for "${svc}"?`)) return;
  try { await cmd('SERVICE.MESH.DISABLE', { service_name: svc }); msg.innerHTML = '<span class="text-green-300">✓ Mesh disabled.</span>'; }
  catch (e) { msg.innerHTML = `<span class="text-red-300">✗ ${escH(e.message)}</span>`; }
}

async function setLB() {
  const svc = document.getElementById('lb-svc').value.trim();
  const strategy = document.getElementById('lb-strategy').value;
  const msg = document.getElementById('lb-msg');
  if (!svc) { msg.innerHTML = '<span class="text-red-300">Service name required</span>'; return; }
  try { await cmd('SERVICE.LB.SET', { service_name: svc, strategy }); msg.innerHTML = '<span class="text-green-300">✓ LB strategy set.</span>'; }
  catch (e) { msg.innerHTML = `<span class="text-red-300">✗ ${escH(e.message)}</span>`; }
}

async function canaryDeploy() {
  const svc = document.getElementById('canary-svc').value.trim();
  const version = document.getElementById('canary-version').value.trim();
  const pct = parseInt(document.getElementById('canary-pct').value) || 10;
  const msg = document.getElementById('canary-msg');
  if (!svc || !version) { msg.innerHTML = '<span class="text-red-300">Service name and version required</span>'; return; }
  try {
    await cmd('SERVICE.CANARY', { service_name: svc, version, traffic_percentage: pct });
    msg.innerHTML = '<span class="text-green-300">✓ Canary deployed.</span>';
  } catch (e) { msg.innerHTML = `<span class="text-red-300">✗ ${escH(e.message)}</span>`; }
}

async function loadLogs() {
  const svc = document.getElementById('log-svc').value.trim();
  const lines = parseInt(document.getElementById('log-lines').value) || 100;
  const out = document.getElementById('log-out');
  if (!svc) { alert('Service name required'); return; }
  out.classList.remove('hidden');
  out.textContent = 'Loading…';
  try {
    const data = await cmd('SERVICE.LOGS', { service_name: svc, lines });
    out.textContent = typeof data === 'string' ? data : JSON.stringify(data, null, 2);
  } catch (e) { out.textContent = 'Error: ' + e.message; }
}

async function backupService() {
  const svc = document.getElementById('bk-svc').value.trim();
  const name = document.getElementById('bk-name-svc').value.trim();
  const msg = document.getElementById('bk-svc-msg');
  if (!svc || !name) { msg.innerHTML = '<span class="text-red-300">Service name and backup name required</span>'; return; }
  msg.innerHTML = '<span class="text-white/60">Creating backup…</span>';
  try {
    const data = await cmd('BACKUP.SERVICE', { service_name: svc, name });
    const backupId = data.backup_id || data.id || name;
    msg.innerHTML = `<span class="text-green-300">✓ Backup created: <span class="font-mono text-xs">${escH(backupId)}</span></span>`;
  } catch (e) { msg.innerHTML = `<span class="text-red-300">✗ ${escH(e.message)}</span>`; }
}

async function restoreService() {
  const id = document.getElementById('restore-id').value.trim();
  const msg = document.getElementById('restore-svc-msg');
  if (!id) { msg.innerHTML = '<span class="text-red-300">Backup ID required</span>'; return; }
  if (!confirm(`Restore from backup ${id}? This will overwrite the current service state.`)) return;
  msg.innerHTML = '<span class="text-white/60">Restoring…</span>';
  try {
    await cmd('RESTORE.SERVICE', { backup_id: id });
    msg.innerHTML = '<span class="text-green-300">✓ Restore initiated.</span>';
  } catch (e) { msg.innerHTML = `<span class="text-red-300">✗ ${escH(e.message)}</span>`; }
}

// Init
loadServices();

const t = token();
if (t) {
  try {
    const payload = JSON.parse(atob(t.split('.')[1]));
    const el = document.getElementById('nav-user');
    if (el) el.textContent = payload.sub || payload.email || '';
  } catch {}
}

Actions.register({
  checkAllHealth, loadServices, switchTab, loadStacks, defineStack, getConfig,
  setConfig, meshEnable, meshDisable, setLB, canaryDeploy, loadLogs,
  backupService, restoreService, svcHealth, svcRestart, svcStop, startStack, stopStack,
});
