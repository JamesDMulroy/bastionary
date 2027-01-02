const API = '/api/v1/execute';
const TOKEN = sessionStorage.getItem('bastionary_token');
let SELECTED_APP = null;
let SP_META = null;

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

function copyField(idOrEl) {
  const el = typeof idOrEl === 'string' ? $(idOrEl) : idOrEl;
  navigator.clipboard.writeText(el.value).catch(() => {});
  const btn = el.nextElementSibling || el.parentElement.querySelector('button');
  if (btn) { btn.textContent = 'Copied ✓'; setTimeout(() => { btn.textContent = 'Copy'; }, 1500); }
}

function copyFieldElement(button) {
  copyField(button.previousElementSibling);
}

async function loadMeta() {
  try {
    const params = SELECTED_APP ? { app_id: SELECTED_APP } : {};
    const d = await exec('SAML.METADATA', params);
    SP_META = d.metadata_xml;
    // Parse SP entity ID and ACS URL from metadata
    const entityMatch = d.metadata_xml.match(/entityID="([^"]+)"/);
    const acsMatch = d.metadata_xml.match(/Location="([^"]+)"/);
    $('sp-entity-id').value = entityMatch ? entityMatch[1] : 'Bastionary-sp';
    $('sp-acs-url').value = acsMatch ? acsMatch[1] : location.origin + '/api/auth/saml/acs';
  } catch (e) {
    $('sp-entity-id').value = 'Error loading metadata';
    $('sp-acs-url').value = '';
  }
}

async function loadConfig() {
  if (!SELECTED_APP) {
    $('config-status-text').textContent = 'Select an app to see its SAML configuration.';
    $('config-status-pill').className = 'pill pill-gray';
    $('config-status-pill').textContent = 'not set';
    $('f-idp-entity').value = '';
    $('f-idp-sso').value = '';
    $('f-idp-slo').value = '';
    return;
  }
  try {
    const d = await exec('SAML.CONFIG_GET', { app_id: SELECTED_APP });
    $('f-idp-entity').value = d.idp_entity_id || '';
    $('f-idp-sso').value = d.idp_sso_url || '';
    $('f-idp-slo').value = d.idp_slo_url || '';
    if (d.sp_acs_url) $('sp-acs-url').value = d.sp_acs_url;
    if (d.sp_entity_id) $('sp-entity-id').value = d.sp_entity_id;
    $('config-status-text').textContent = 'SAML is configured for this app.';
    $('config-status-pill').className = 'pill pill-green';
    $('config-status-pill').textContent = 'configured';
  } catch (e) {
    if (e.message.includes('NOT_FOUND') || e.message.includes('not found')) {
      $('config-status-text').textContent = 'No SAML configuration for this app yet. Fill in the IdP settings and save.';
      $('config-status-pill').className = 'pill pill-amber';
      $('config-status-pill').textContent = 'not configured';
    } else {
      $('config-status-text').textContent = 'Error loading config: ' + e.message;
    }
    $('f-idp-entity').value = '';
    $('f-idp-sso').value = '';
    $('f-idp-slo').value = '';
  }
}

async function loadApps() {
  try {
    const d = await exec('APP.LIST', {});
    const apps = d.items || [];
    const sel = $('app-select');
    if (apps.length === 0) {
      sel.innerHTML = '<option value="">No apps registered — create one in App Registry</option>';
    } else {
      sel.innerHTML = '<option value="">Select an app…</option>' +
        apps.map(a => `<option value="${esc(a.id)}">${esc(a.name || a.slug)}</option>`).join('');
    }
  } catch (e) {
    $('app-select').innerHTML = `<option value="">Error: ${esc(e.message)}</option>`;
  }
}

$('app-select').addEventListener('change', async () => {
  SELECTED_APP = $('app-select').value || null;
  await loadMeta();
  await loadConfig();
});

$('btn-save-saml').addEventListener('click', async () => {
  if (!SELECTED_APP) { $('saml-err').innerHTML = '<div class="alert alert-err">Select an app first.</div>'; return; }
  const params = {
    app_id: SELECTED_APP,
    idp_entity_id: $('f-idp-entity').value.trim(),
    idp_sso_url: $('f-idp-sso').value.trim(),
    sp_entity_id: $('sp-entity-id').value.trim(),
    sp_acs_url: $('sp-acs-url').value.trim(),
  };
  const slo = $('f-idp-slo').value.trim();
  if (slo) params.idp_slo_url = slo;
  if (!params.idp_entity_id || !params.idp_sso_url) {
    $('saml-err').innerHTML = '<div class="alert alert-err">IdP Entity ID and SSO URL are required.</div>'; return;
  }
  $('btn-save-saml').disabled = true;
  try {
    await exec('SAML.CONFIG_UPDATE', params);
    $('saml-err').innerHTML = '';
    $('saml-ok').innerHTML = '<div class="alert alert-ok mt-3">SAML configuration saved.</div>';
    setTimeout(() => { $('saml-ok').innerHTML = ''; }, 3000);
    await loadConfig();
  } catch (e) {
    $('saml-err').innerHTML = `<div class="alert alert-err">${esc(e.message)}</div>`;
  } finally {
    $('btn-save-saml').disabled = false;
  }
});

$('btn-test-sso').addEventListener('click', async () => {
  if (!SELECTED_APP) { alert('Select an app first.'); return; }
  try {
    const d = await exec('SAML.LOGIN', { app_id: SELECTED_APP });
    const url = d.redirect_url || d.url;
    if (url) { window.open(url, '_blank'); }
    else { alert('SSO login initiated. Check your IdP.'); }
  } catch (e) { alert('Test failed: ' + e.message); }
});

$('btn-download-meta').addEventListener('click', () => {
  if (!SP_META) { alert('Load an app first.'); return; }
  const blob = new Blob([SP_META], { type: 'application/xml' });
  const a = document.createElement('a');
  a.href = URL.createObjectURL(blob);
  a.download = 'bastionary-sp-metadata.xml';
  a.click();
});

async function main() {
  if (!TOKEN) {
    $('auth-warn').innerHTML = `<div class="alert alert-err">Not signed in. <a href="/login" class="underline">Sign in</a> to configure SAML.</div>`;
    return;
  }
  await loadApps();
  await loadMeta();
}
main();

Actions.register({ copyField, copyFieldElement });
