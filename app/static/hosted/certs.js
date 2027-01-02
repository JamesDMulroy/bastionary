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

function daysUntil(dateStr) {
  if (!dateStr) return null;
  return Math.ceil((new Date(dateStr) - Date.now()) / 86400000);
}

function certStatus(expiresAt) {
  const days = daysUntil(expiresAt);
  if (days === null) return { cls: 'pill-type', label: 'unknown', bar: 'u-bar-unknown', pct: 50 };
  if (days < 0) return { cls: 'pill-expired', label: 'expired', bar: 'u-bar-expired', pct: 0 };
  if (days < 30) return { cls: 'pill-expiring', label: `${days}d left`, bar: 'u-bar-expiring', pct: Math.max(5, (days/30)*100) };
  return { cls: 'pill-valid', label: `${days}d left`, bar: 'u-bar-valid', pct: Math.min(100, (days/365)*100) };
}

function fmtDate(d) {
  if (!d) return '—';
  return new Date(d).toLocaleDateString('en-US', { month: 'short', day: 'numeric', year: 'numeric' });
}

async function loadCerts() {
  const list = document.getElementById('cert-list');
  list.innerHTML = '<div class="text-white/60 text-sm">Loading…</div>';
  try {
    const data = await cmd('CERT.LIST', {});
    const certs = data.certificates || data.items || (Array.isArray(data) ? data : []);
    if (!certs.length) { list.innerHTML = '<div class="text-white/60 text-sm">No certificates found.</div>'; return; }
    list.innerHTML = certs.map(c => {
      const s = certStatus(c.expires_at || c.not_after);
      return `
        <div class="glass rounded-xl p-5">
          <div class="flex items-start justify-between mb-3">
            <div>
              <div class="flex items-center gap-2 flex-wrap">
                <span class="font-semibold mono">${escH(c.domain || c.common_name || c.id)}</span>
                <span class="pill ${escH(s.cls)}">${escH(s.label)}</span>
                ${c.type ? `<span class="pill pill-type">${escH(c.type)}</span>` : ''}
              </div>
              ${(c.sans || []).length ? `<div class="text-xs text-white/60 mt-0.5">SANs: ${escH([].concat(c.sans).join(', '))}</div>` : ''}
              <div class="text-xs text-white/50 mt-1">Issued: ${fmtDate(c.issued_at || c.not_before)} · Expires: ${fmtDate(c.expires_at || c.not_after)}</div>
            </div>
            <button class="btn btn-ghost text-xs py-1.5" data-click="renewCert" data-args="${escH(JSON.stringify([c.id]))}">Renew</button>
          </div>
          <div class="cert-bar">
            <div class="cert-bar-fill ${s.bar}" data-pct="${s.pct.toFixed(0)}"></div>
          </div>
        </div>`;
    }).join('');
    // Widths are set through the CSSOM: style-src has no 'unsafe-inline'.
    list.querySelectorAll('[data-pct]').forEach(el => { el.style.width = el.dataset.pct + '%'; });
  } catch (e) { list.innerHTML = `<div class="text-red-300 text-sm">${escH(e.message)}</div>`; }
}

async function issueCert() {
  const domain = document.getElementById('issue-domain').value.trim();
  const type = document.getElementById('issue-type').value;
  const algo = document.getElementById('issue-algo').value;
  const msg = document.getElementById('issue-msg');
  const out = document.getElementById('issue-out');
  if (!domain) { msg.innerHTML = '<span class="text-red-300">Domain required</span>'; return; }
  msg.innerHTML = '<span class="text-white/60">Issuing certificate (this may take up to 60s for ACME challenges)…</span>';
  out.classList.add('hidden');
  try {
    const domains = domain.split(',').map(s => s.trim()).filter(Boolean);
    const params = { domain: domains[0], type, key_algorithm: algo };
    if (domains.length > 1) params.sans = domains.slice(1);
    const data = await cmd('CERT.ISSUE', params);
    msg.innerHTML = '<span class="text-green-300">✓ Certificate issued.</span>';
    out.classList.remove('hidden');
    out.textContent = JSON.stringify(data, null, 2);
    loadCerts();
  } catch (e) {
    msg.innerHTML = `<span class="text-red-300">✗ ${escH(e.message)}</span>`;
  }
}

async function renewCert(id) {
  if (!confirm('Renew this certificate?')) return;
  try {
    const data = await cmd('CERT.RENEW', { cert_id: id });
    alert('Renewed: ' + JSON.stringify(data));
    loadCerts();
  } catch (e) { alert(e.message); }
}

Actions.register({ loadCerts, issueCert, renewCert });

loadCerts();

const t = token();
if (t) {
  try {
    const payload = JSON.parse(atob(t.split('.')[1]));
    const el = document.getElementById('nav-user');
    if (el) el.textContent = payload.sub || payload.email || '';
  } catch {}
}
