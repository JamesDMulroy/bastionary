const API = '/api/v1/execute';
let token = sessionStorage.getItem('bastionary_token');
const history = [];

async function cmd(command, params = {}) {
  const r = await fetch(API, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json', 'Authorization': `Bearer ${token}` },
    body: JSON.stringify({ command, params })
  });
  return r.json();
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
    <div style="font-size:12px;font-weight:700;text-transform:uppercase;letter-spacing:0.06em;color:rgba(255,255,255,0.4);margin-bottom:8px">Risk Factors</div>
    ${factors.map(f => `
      <div style="display:flex;align-items:center;gap:8px;padding:6px 0;border-bottom:1px solid rgba(255,255,255,0.04)">
        <span style="color:#ef4444;font-size:12px">▲</span>
        <span style="font-size:12px">${escH(typeof f === 'object' ? (f.factor || f.name || JSON.stringify(f)) : f)}</span>
        ${typeof f === 'object' && f.weight ? `<span class="pill pill-red" style="margin-left:auto">+${escH(f.weight)}</span>` : ''}
      </div>`).join('')}
  ` : '';

  // Add to history
  history.unshift({ ts: new Date().toLocaleTimeString(), score, label, decision: dec, params });
  renderHistory();
}

function renderHistory() {
  const el = document.getElementById('history-list');
  const empty = document.getElementById('history-empty');
  if (!history.length) { empty.style.display = ''; el.innerHTML = ''; return; }
  empty.style.display = 'none';
  el.innerHTML = history.slice(0, 20).map(h => {
    const color = riskColor(h.score);
    const dec = DECISIONS[h.decision] || { icon: '❓', text: h.decision };
    return `
      <div style="display:flex;align-items:center;gap:12px;padding:10px 12px;border-radius:10px;background:rgba(255,255,255,0.02);border:1px solid rgba(255,255,255,0.04);margin-bottom:6px">
        <span style="font-size:18px">${escH(dec.icon)}</span>
        <div style="flex:1">
          <div style="font-size:12px;font-weight:600">${escH(dec.text)} — Score ${escH(h.score)} <span style="color:${color};font-weight:700">(${escH(h.label)})</span></div>
          <div class="muted" style="font-size:11px">${escH(h.ts)} · ${escH(Object.entries(h.params).filter(([,v]) => v === true).map(([k]) => k.replace(/_/g,' ')).join(', ') || 'baseline')}</div>
        </div>
      </div>`;
  }).join('');
}

Actions.register({ assessRisk, resetForm });
