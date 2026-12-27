const API = '/api/v1/execute';
const TOKEN = sessionStorage.getItem('bastionary_token');
const STATE = { apps: [] };
function $(id) { return document.getElementById(id); }
function esc(s) { return String(s ?? '').replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c])); }
async function exec(command, params = {}) {
  if (!TOKEN) throw new Error('Not signed in');
  const r = await fetch(API, { method:'POST', headers:{'Content-Type':'application/json','Authorization':'Bearer '+TOKEN}, body:JSON.stringify({command,params}) });
  const body = await r.json(); if (!body.ok) throw new Error(body.error?.message || body.detail || 'Command failed'); return body.data;
}
function showAlert(id, kind, msg) { $(id).innerHTML = `<div class="alert alert-${kind}">${esc(msg)}</div>`; }
function days(id) { const value = Number($(id).value || 14); if (!Number.isInteger(value) || value < 1 || value > 365) throw new Error('Days must be between 1 and 365'); return value; }
function userParam(id) { const value = $(id).value.trim(); return value ? { user_id:value } : {}; }
function showLicence(value) {
  const item = value?.licence || value?.license || value; const keys = ['id','key','tier','status','trial_started_at','trial_ends_at','trial_extended_count'];
  $('result').innerHTML = keys.map(k => `<div class="flex justify-between gap-4 py-1"><span class="muted">${esc(k)}</span><span class="${k === 'key' ? 'mono' : ''}">${esc(item?.[k])}</span></div>`).join('');
}
function showObject(id, value) { const item = value?.status || value; $(''+id).innerHTML = Object.keys(item || {}).map(k => `<div class="flex justify-between gap-4 py-1"><span class="muted">${esc(k)}</span><span>${esc(item[k])}</span></div>`).join('') || 'No data returned.'; }
async function loadApps() {
  try { const d = await exec('APP.LIST', {}); STATE.apps = d.items || []; $('app-select').innerHTML = '<option value="">Select an app</option>' + STATE.apps.map(a => `<option value="${esc(a.slug)}">${esc(a.name || a.slug)}</option>`).join(''); }
  catch (e) { $('auth-warn').innerHTML = `<div class="alert alert-err">${esc(e.message)}</div>`; }
}
function app() { const value = $('app-select').value; if (!value) throw new Error('Select an app first'); return value; }
async function createTrial(event) { event?.preventDefault(); try { const params = { app_slug:app(), tier:$('create-tier').value.trim() || 'trial', days:days('create-days'), ...userParam('create-user') }; showLicence(await exec('TRIAL.CREATE', params)); } catch (e) { showAlert('auth-warn','err',e.message); } }
async function checkStatus(event) { event?.preventDefault(); try { const params = { app_slug:app(), ...userParam('status-user') }; showObject('status-result', await exec('TRIAL.STATUS', params)); } catch (e) { showAlert('auth-warn','err',e.message); } }
async function extendTrial(event) { event?.preventDefault(); try { const id = $('extend-id').value.trim(); if (!id) throw new Error('Licence ID is required'); showLicence(await exec('TRIAL.EXTEND', { license_id:id, days:days('extend-days') })); } catch (e) { showAlert('auth-warn','err',e.message); } }
Actions.register({ createTrial, checkStatus, extendTrial });
if (!TOKEN) $('auth-warn').innerHTML = '<div class="alert alert-err">Not signed in. <a href="/login" class="underline">Sign in</a> to manage trials.</div>'; else loadApps();
