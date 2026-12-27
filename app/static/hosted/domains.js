const TOKEN = sessionStorage.getItem('bastionary_token');

async function exec(command, params = {}) {
  const r = await fetch('/api/v1/execute', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json', 'Authorization': `Bearer ${TOKEN}` },
    body: JSON.stringify({ command, params })
  });
  const body = await r.json();
  if (!body.ok) throw new Error(body.error?.message || 'Command failed');
  return body.data;
}

if (!TOKEN) {
  document.getElementById('auth-warn').innerHTML =
    `<div class="alert alert-err mb-6">Not authenticated. <a href="/login" class="underline">Log in</a> first.</div>`;
}

let currentOrgId = '';
let currentDomain = '';

document.getElementById('btn-create-challenge').addEventListener('click', async () => {
  const orgId = document.getElementById('org-id').value.trim();
  const domain = document.getElementById('domain-input').value.trim();
  if (!orgId || !domain) {
    document.getElementById('create-alert').innerHTML = `<div class="alert alert-err">Organization ID and domain are required.</div>`;
    return;
  }
  const btn = document.getElementById('btn-create-challenge');
  btn.disabled = true; btn.textContent = 'Generating…';
  document.getElementById('create-alert').innerHTML = '';
  try {
    const d = await exec('DOMAIN.CREATE', { org_id: orgId, domain });
    currentOrgId = orgId;
    currentDomain = domain;
    // Show challenge panel
    document.getElementById('challenge-host').textContent = '@';
    document.getElementById('challenge-txt').textContent = d.txt_record || d.challenge || JSON.stringify(d);
    document.getElementById('challenge-panel').classList.remove('hide');
    document.getElementById('verify-alert').innerHTML = '';
    document.getElementById('create-alert').innerHTML = `<div class="alert alert-ok mt-3">DNS challenge created for <strong>${escH(domain)}</strong>. Add the TXT record below and click Verify when done.</div>`;
  } catch(e) {
    document.getElementById('create-alert').innerHTML = `<div class="alert alert-err">${escH(e.message)}</div>`;
  } finally {
    btn.disabled = false; btn.textContent = 'Generate DNS Challenge';
  }
});

document.getElementById('btn-copy-txt').addEventListener('click', () => {
  const val = document.getElementById('challenge-txt').textContent;
  navigator.clipboard.writeText(val).then(() => {
    document.getElementById('btn-copy-txt').textContent = 'Copied!';
    setTimeout(() => document.getElementById('btn-copy-txt').textContent = 'Copy Value', 2000);
  });
});

document.getElementById('btn-verify-domain').addEventListener('click', async () => {
  if (!currentOrgId || !currentDomain) return;
  const btn = document.getElementById('btn-verify-domain');
  btn.disabled = true; btn.textContent = 'Verifying DNS…';
  document.getElementById('verify-alert').innerHTML = '';
  try {
    const d = await exec('DOMAIN.VERIFY', { org_id: currentOrgId, domain: currentDomain });
    const verified = d.verified === true || d.status === 'verified';
    document.getElementById('verify-alert').innerHTML = verified
      ? `<div class="alert alert-ok">
          <div class="font-semibold">✓ Domain verified!</div>
          <div class="text-xs mt-1">${escH(currentDomain)} is now linked to your organization.</div>
        </div>`
      : `<div class="alert" style="background:rgba(251,191,36,0.10);color:#fde68a;border:1px solid rgba(251,191,36,0.25)">
          <div class="font-semibold">⏳ Not yet verified</div>
          <div class="text-xs mt-1">DNS record not found. Check the TXT record is correct and wait for propagation, then try again.</div>
          ${d.message ? `<div class="text-xs mt-1 opacity-70">${escH(d.message)}</div>` : ''}
        </div>`;
  } catch(e) {
    document.getElementById('verify-alert').innerHTML = `<div class="alert alert-err">${escH(e.message)}</div>`;
  } finally {
    btn.disabled = false; btn.textContent = 'Verify Domain';
    btn.innerHTML = `<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5"><path d="M20 6L9 17l-5-5"/></svg> Verify Domain`;
  }
});
