const API = '/api/v1/execute';
let token = sessionStorage.getItem('bastionary_token');
const history = [];

// Never throws: returns { ok, data } or { ok: false, error: '<readable text>', code }.
async function cmd(command, params = {}) {
  let r;
  try {
    r = await fetch(API, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json', 'Authorization': `Bearer ${token}` },
      body: JSON.stringify({ command, params })
    });
  } catch {
    return { ok: false, error: 'Cannot reach the server. Check your connection and try again.', code: 'OFFLINE' };
  }
  const body = await r.json().catch(() => ({}));
  if (body.ok) return body;
  const err = body.error || {};
  const fallback = r.status === 403 ? 'You do not have permission to do this.'
    : r.status === 401 ? 'Your session has ended. Sign in again.'
    : `Request failed (status ${r.status}).`;
  return { ...body, ok: false, code: err.code || `HTTP_${r.status}`,
           error: (typeof err === 'string' ? err : err.message) || body.detail || fallback };
}

function resetForm() {
  document.getElementById('r-uid').value = '';
  document.getElementById('r-new-user').checked = false;
  document.getElementById('r-untrusted-loc').checked = false;
  document.getElementById('r-new-device').checked = false;
  document.getElementById('r-mfa').checked = true;
  document.getElementById('r-verified').checked = true;
  document.getElementById('r-attempts').value = '0';
  document.getElementById('result-panel').style.display = 'none';
  document.getElementById('result-empty').classList.remove('u-display-none');
  document.getElementById('result-empty').style.display = '';
}

function riskColor(score) {
  if (score < 30) return '#22c55e';
  if (score < 60) return '#f59e0b';
  return '#ef4444';
}

function riskLabel(score) {
  if (score < 30) return 'Low';
  if (score < 60) return 'Medium';
  return 'High';
}

const DECISIONS = {
  allow: { icon: '✅', text: 'Allow', sub: 'Authentication may proceed normally', color: '#22c55e' },
  step_up: { icon: '🔐', text: 'Step Up Required', sub: 'Additional authentication factor required', color: '#f59e0b' },
  block: { icon: '⛔', text: 'Blocked', sub: 'Authentication is denied due to high risk', color: '#ef4444' },
  challenge: { icon: '🤔', text: 'Challenge', sub: 'CAPTCHA or additional verification required', color: '#f4a56a' },
};

async function assessRisk() {
  const params = {
    is_new_user: document.getElementById('r-new-user').checked,
    is_from_untrusted_location: document.getElementById('r-untrusted-loc').checked,
    is_new_device: document.getElementById('r-new-device').checked,
    mfa_enabled: document.getElementById('r-mfa').checked,
    email_verified: document.getElementById('r-verified').checked,
    login_attempts: parseInt(document.getElementById('r-attempts').value) || 0,
  };
  const uid = document.getElementById('r-uid').value.trim();
  if (uid) params.user_id = uid;

  const r = await cmd('RISK.ASSESS', params);
  const d = r.data || {};

  document.getElementById('result-empty').style.display = 'none';
  document.getElementById('result-panel').classList.remove('u-display-none');
  document.getElementById('result-panel').style.display = '';

  const score = d.risk_score ?? d.score ?? 0;
  const pct = Math.min(100, score);
  const color = riskColor(score);
  const label = riskLabel(score);

  document.getElementById('score-num').textContent = score;
  document.getElementById('score-label').textContent = label + ' Risk';
  document.getElementById('score-ring').style.borderColor = color;
  document.getElementById('risk-bar').style.width = pct + '%';
  document.getElementById('risk-bar').style.background = `linear-gradient(90deg, ${color}, ${color}99)`;

  const dec = d.decision || d.action || (score < 30 ? 'allow' : score < 60 ? 'step_up' : 'block');
  const decInfo = DECISIONS[dec] || { icon: '❓', text: dec, sub: '', color: '#e8702a' };
  document.getElementById('decision-icon').textContent = decInfo.icon;
  document.getElementById('decision-text').textContent = decInfo.text;
  document.getElementById('decision-sub').textContent = decInfo.sub;
  document.getElementById('decision-badge').style.borderColor = decInfo.color + '40';
  document.getElementById('decision-badge').style.background = decInfo.color + '08';

  const factors = d.factors || d.signals || d.risk_factors || [];
  document.getElementById('factors-list').innerHTML = factors.length ? `
    <div class="u-font-size-a9231e">Risk Factors</div>
    ${factors.map(f => `
      <div class="u-display-db767d">
        <span class="u-color-f3dd70">▲</span>
        <span class="u-font-size-12px">${escH(typeof f === 'object' ? (f.factor || f.name || JSON.stringify(f)) : f)}</span>
        ${typeof f === 'object' && f.weight ? `<span class="pill pill-red u-margin-left-auto">+${escH(f.weight)}</span>` : ''}
      </div>`).join('')}
  ` : '';

  // Add to history
  history.unshift({ ts: new Date().toLocaleTimeString(), score, label, decision: dec, params });
  renderHistory();
}

function renderHistory() {
  const el = document.getElementById('history-list');
  const empty = document.getElementById('history-empty');
  if (!history.length) { empty.classList.remove('u-display-none'); empty.style.display = ''; el.innerHTML = ''; return; }
  empty.style.display = 'none';
  el.innerHTML = history.slice(0, 20).map(h => {
    const tone = h.score < 30 ? 'low' : h.score < 60 ? 'medium' : 'high';
    const dec = DECISIONS[h.decision] || { icon: '❓', text: h.decision };
    return `
      <div class="u-display-a5a01b">
        <span class="u-font-size-18px">${escH(dec.icon)}</span>
        <div class="u-flex-1">
          <div class="u-font-size-eb5cb5">${escH(dec.text)} — Score ${escH(h.score)} <span class="u-risk-${tone}">(${escH(h.label)})</span></div>
          <div class="muted u-font-size-11px">${escH(h.ts)} · ${escH(Object.entries(h.params).filter(([,v]) => v === true).map(([k]) => k.replace(/_/g,' ')).join(', ') || 'baseline')}</div>
        </div>
      </div>`;
  }).join('');
}

Actions.register({ assessRisk, resetForm });
