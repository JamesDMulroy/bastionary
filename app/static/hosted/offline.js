const API = '/api/v1/execute';
const TOKEN = sessionStorage.getItem('bastionary_token');
const STATE = { licence: null };
function $(id) { return document.getElementById(id); }
function esc(s) { return String(s ?? '').replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c])); }
async function exec(command, params = {}) {
  if (!TOKEN) throw new Error('Not signed in');
  const r = await fetch(API, { method:'POST', headers:{'Content-Type':'application/json','Authorization':'Bearer '+TOKEN}, body:JSON.stringify({command,params}) });
  const body = await r.json(); if (!body.ok) throw new Error(body.error?.message || body.detail || 'Command failed'); return body.data;
}
function showAlert(id, kind, msg) { $(id).innerHTML = `<div class="alert alert-${kind}">${esc(msg)}</div>`; }
function value(id, label) { const v = $(id).value.trim(); if (!v) throw new Error(label + ' is required'); return v; }
function graceDays() { const raw = $('issue-grace').value.trim(); if (!raw) return undefined; const v = Number(raw); if (!Number.isInteger(v) || v < 0 || v > 90) throw new Error('Grace days must be between 0 and 90'); return v; }
function renderObject(id, item) { $(id).innerHTML = Object.keys(item || {}).map(k => `<div class="flex justify-between gap-4 py-1"><span class="muted">${esc(k)}</span><span>${esc(typeof item[k] === 'object' ? JSON.stringify(item[k]) : item[k])}</span></div>`).join('') || 'No data returned.'; }
function renderIssue(item) {
  const file = item?.license_file || item?.licence_file || {};
  STATE.licence = file;
  $('issue-result').innerHTML = `<div class="space-y-1 mb-3"><div>Filename: ${esc(file.filename)}</div><div>Machine: ${esc(file.machine)}</div><div>Grace days: ${esc(file.grace_days)}</div><div>Expires: ${esc(file.expires_at)}</div></div><textarea id="issued-content" class="mono w-full" readonly>${esc(file.content)}</textarea><button class="btn-ghost mt-3" type="button" data-click="downloadLicence">Download .lic</button>`;
}
async function issueLicence(event) { event?.preventDefault(); try { const params = { key:value('issue-key','Licence key'), machine_fingerprint:value('issue-machine','Machine fingerprint') }; const days = graceDays(); if (days !== undefined) params.grace_days = days; renderIssue(await exec('LICENSE.ACTIVATE_OFFLINE', params)); } catch (e) { showAlert('auth-warn','err',e.message); } }
async function releaseMachine(event) { event?.preventDefault(); try { const data = await exec('LICENSE.DEACTIVATE_OFFLINE', { key:value('release-key','Licence key'), machine_fingerprint:value('release-machine','Machine fingerprint') }); renderObject('release-result', data); } catch (e) { showAlert('auth-warn','err',e.message); } }
async function verifyLicence(event) { event?.preventDefault(); try { const content = $('verify-content').value; if (!content.trim()) throw new Error('Licence file content is required'); const params = { content }; const machine = $('verify-machine').value.trim(); if (machine) params.machine_fingerprint = machine; const data = await exec('LICENSE.VERIFY_OFFLINE', params); const kind = data?.valid ? 'ok' : 'err'; $('verify-result').innerHTML = `<div class="alert alert-${kind}">${data?.valid ? 'Valid' : 'Not valid'}: ${esc(data?.status)}</div>`; const payload = data?.payload || {}; $('verify-result').innerHTML += '<div class="mt-3">' + Object.keys(payload).map(k => `<div class="flex justify-between gap-4 py-1"><span class="muted">${esc(k)}</span><span>${esc(typeof payload[k] === 'object' ? JSON.stringify(payload[k]) : payload[k])}</span></div>`).join('') + '</div>'; } catch (e) { showAlert('auth-warn','err',e.message); } }
function downloadLicence() { const file = STATE.licence || {}; const content = file.content || ''; const blob = new Blob([content], {type:'text/plain'}); const url = URL.createObjectURL(blob); const link = document.createElement('a'); link.href = url; link.download = file.filename || 'licence.lic'; document.body.appendChild(link); link.click(); link.remove(); URL.revokeObjectURL(url); }
function loadFile(event) { const file = event.target.files?.[0]; if (!file) return; if (file.size > 20000) { showAlert('auth-warn','err','Licence file must be 20000 characters or fewer'); return; } const reader = new FileReader(); reader.addEventListener('load', () => { const text = String(reader.result || ''); if (text.length > 20000) { showAlert('auth-warn','err','Licence file must be 20000 characters or fewer'); return; } $('verify-content').value = text; }); reader.addEventListener('error', () => showAlert('auth-warn','err','Could not read the licence file')); reader.readAsText(file); }
Actions.register({ issueLicence, releaseMachine, verifyLicence, downloadLicence });
if ($('verify-file')) $('verify-file').addEventListener('change', loadFile);
if (!TOKEN) $('auth-warn').innerHTML = '<div class="alert alert-err">Not signed in. <a href="/login" class="underline">Sign in</a> to manage offline activation.</div>';
