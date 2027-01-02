const API = '/api/v1/execute';
const TOKEN = sessionStorage.getItem('bastionary_token');
const STATE = { keys: [], selectedScopes: new Set(['read']) };
const KNOWN_SCOPES = ['decision-only','read-only','tuple-writer','policy-admin','auditor'];
function $(id) { return document.getElementById(id); }
function esc(s) { return String(s ?? '').replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c])); }
function fmtDate(s) { if (!s) return '-'; const d = new Date(s); return d.toLocaleDateString(undefined, {year:'numeric', month:'short', day:'numeric'}); }
function fmtRel(s) { if (!s) return 'never'; const d = new Date(s), now = new Date(); const diff = Math.floor((now - d) / 1000); if (diff < 60) return 'just now'; if (diff < 3600) return Math.floor(diff / 60) + 'm ago'; if (diff < 86400) return Math.floor(diff / 3600) + 'h ago'; if (diff < 604800) return Math.floor(diff / 86400) + 'd ago'; return fmtDate(s); }
async function exec(command, params = {}) {
  if (!TOKEN) throw new Error('Not signed in');
  const r = await bxFetch(API, { method: 'POST', headers: { 'Content-Type': 'application/json', 'Authorization': 'Bearer ' + TOKEN }, body: JSON.stringify({ command, params }) });
  const body = await bxJson(r);
  if (!body.ok) throw new Error(body.error?.message || body.detail || 'Command failed');
  return body.data;
}
function renderChips() {
  $('scope-chips').innerHTML = KNOWN_SCOPES.map(s => { const on = STATE.selectedScopes.has(s); return `<div class="scope-chip${on ? ' on' : ''}" data-scope="${esc(s)}" data-click="toggleScope" data-with="el">${esc(s)}</div>`; }).join('');
}
function renderKeys() {
  const keys = STATE.keys;
  $('stat-total').textContent = keys.length;
  $('stat-active').textContent = keys.length;
  const now = Date.now();
  $('stat-expiring').textContent = keys.filter(k => k.expires_at && (new Date(k.expires_at) - now) < 7 * 86400 * 1000).length;
  const scopes = new Set(); keys.forEach(k => (k.scopes || []).forEach(s => scopes.add(s))); $('stat-scopes').textContent = scopes.size;
  if (keys.length === 0) { $('empty').classList.remove('hide'); $('keys-wrap').classList.add('hide'); return; }
  $('empty').classList.add('hide'); $('keys-wrap').classList.remove('hide');
  $('keys-body').innerHTML = keys.map(k => {
    const scopePills = (k.scopes || []).map(s => `<span class="pill pill-purple mr-1">${esc(s)}</span>`).join('');
    const expires = k.expires_at ? fmtDate(k.expires_at) : '<span class="muted">never</span>';
    return `<tr><td><div class="font-semibold">${esc(k.name)}</div><div class="muted text-xs mono mt-0.5">${esc(k.id.slice(0,8))}.</div></td><td class="mono">${esc(k.key_prefix)}.</td><td>${scopePills || '<span class="muted text-xs">none</span>'}</td><td class="muted text-xs">${fmtRel(k.last_used_at)}</td><td class="text-xs">${expires}</td><td class="u-text-align-right"><button class="btn-danger" data-revoke="${esc(k.id)}" data-name="${esc(k.name)}" data-click="revokeKey" data-with="el">Revoke</button></td></tr>`;
  }).join('');
}
async function loadKeys() { try { const d = await exec('KEY.LIST', {}); STATE.keys = d.items || []; renderKeys(); } catch (e) { $('auth-warn').innerHTML = `<div class="alert alert-err">${esc(e.message)}</div>`; } }
function openModal(id) { $(id).classList.add('open'); }
function closeModals() { document.querySelectorAll('.modal-bg').forEach(m => m.classList.remove('open')); }
function toggleScope(el) { const s = el.dataset.scope; if (STATE.selectedScopes.has(s)) STATE.selectedScopes.delete(s); else STATE.selectedScopes.add(s); renderChips(); }
async function revokeKey(el) { if (!confirm(`Revoke "${el.dataset.name}"? Any integration using this key will stop working immediately.`)) return; try { await exec('KEY.REVOKE', { key_id: el.dataset.revoke }); await loadKeys(); } catch (e) { alert('Revoke failed: ' + e.message); } }
function newKey() { $('f-name').value = ''; $('f-expires').value = ''; $('new-err').innerHTML = ''; STATE.selectedScopes = new Set(['read']); renderChips(); openModal('m-new'); setTimeout(() => $('f-name').focus(), 50); }
async function createKey() {
  const name = $('f-name').value.trim();
  if (!name) { $('new-err').innerHTML = '<div class="alert alert-err">Name is required</div>'; return; }
  const scopes = Array.from(STATE.selectedScopes); const expires = $('f-expires').value; const params = { name, scopes }; if (expires) params.expires_in_days = parseInt(expires, 10); $('btn-create').disabled = true;
  try { const d = await exec('KEY.CREATE', params); closeModals(); $('reveal-key').textContent = d.key; openModal('m-reveal'); await loadKeys(); } catch (e) { $('new-err').innerHTML = `<div class="alert alert-err">${esc(e.message)}</div>`; } finally { $('btn-create').disabled = false; }
}
async function copyKey() { try { await navigator.clipboard.writeText($('reveal-key').textContent); $('btn-copy').textContent = 'Copied û'; setTimeout(() => { $('btn-copy').textContent = 'Copy to clipboard'; }, 1500); } catch { alert('Clipboard copy failed - select and copy manually.'); } }
function closeModalIfBackdrop(event, el) { if (event.target === el) closeModals(); }
function wireUI() { renderChips(); document.addEventListener('keydown', (e) => { if (e.key === 'Escape') closeModals(); }); }
async function main() { if (!TOKEN) { $('auth-warn').innerHTML = `<div class="alert alert-err">You're not signed in. <a href="/login" class="underline">Sign in</a> to manage API keys.</div>`; return; } wireUI(); await loadKeys(); }
Actions.register({ toggleScope, revokeKey, newKey, createKey, copyKey, closeModals, closeModalIfBackdrop });
main();
