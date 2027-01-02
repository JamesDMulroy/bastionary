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
}

function scoreRing(score, el) {
  const pct = Math.min(100, Math.max(0, score));
  const color = pct < 30 ? '#22c55e' : pct < 70 ? '#eab308' : '#ef4444';
  const bg = pct < 30 ? 'rgba(34,197,94,0.15)' : pct < 70 ? 'rgba(234,179,8,0.15)' : 'rgba(239,68,68,0.15)';
  el.style.background = `conic-gradient(${color} ${pct * 3.6}deg, rgba(255,255,255,0.05) 0deg), ${bg}`;
  el.textContent = score;
  el.style.color = color;
}

async function botDetect() {
  const result = document.getElementById('bot-result');
  const ring = document.getElementById('bot-ring');
  const verdict = document.getElementById('bot-verdict');
  const reasons = document.getElementById('bot-reasons');
  const out = document.getElementById('bot-out');
  result.classList.add('hidden');
  try {
    const params = {};
    const email = document.getElementById('bot-email').value.trim();
    const ip = document.getElementById('bot-ip').value.trim();
    const ua = document.getElementById('bot-ua').value.trim();
    const timing = document.getElementById('bot-timing').value.trim();
    if (email) params.email = email;
    if (ip) params.ip = ip;
    if (ua) params.user_agent = ua;
    if (timing) params.timing_ms = parseInt(timing);
    const data = await cmd('SECURITY.BOT_DETECT', params);
    result.classList.remove('hidden');
    const score = data.score ?? data.bot_score ?? 0;
    scoreRing(score, ring);
    verdict.textContent = data.is_bot ? 'Bot detected' : 'Likely human';
    verdict.style.color = data.is_bot ? '#fca5a5' : '#86efac';
    reasons.textContent = (data.reasons || []).join(', ') || '';
    out.textContent = JSON.stringify(data, null, 2);
  } catch (e) {
    result.classList.remove('hidden');
    out.textContent = 'Error: ' + e.message;
  }
}

async function botScore() {
  const result = document.getElementById('score-result');
  const ring = document.getElementById('score-ring');
  const label = document.getElementById('score-label');
  const out = document.getElementById('score-out');
  result.classList.add('hidden');
  try {
    const params = {};
    const ip = document.getElementById('score-ip').value.trim();
    const ua = document.getElementById('score-ua').value.trim();
    const att = document.getElementById('score-attempts').value.trim();
    if (ip) params.ip = ip;
    if (ua) params.user_agent = ua;
    if (att) params.attempts_last_hour = parseInt(att);
    const data = await cmd('SECURITY.BOT_SCORE', params);
    result.classList.remove('hidden');
    const score = data.score ?? data.bot_score ?? 0;
    scoreRing(score, ring);
    label.textContent = score < 30 ? 'Low risk' : score < 70 ? 'Moderate risk' : 'High risk';
    label.style.color = score < 30 ? '#86efac' : score < 70 ? '#fde68a' : '#fca5a5';
    out.textContent = JSON.stringify(data, null, 2);
  } catch (e) {
    result.classList.remove('hidden');
    out.textContent = 'Error: ' + e.message;
  }
}

async function hibpCheck() {
  const pw = document.getElementById('hibp-pw').value;
  const result = document.getElementById('hibp-result');
  const verdict = document.getElementById('hibp-verdict');
  const out = document.getElementById('hibp-out');
  if (!pw) { alert('Enter a password'); return; }
  result.classList.remove('hidden');
  verdict.textContent = 'Checking…';
  verdict.className = 'p-4 rounded-xl glass flex items-center gap-3';
  out.textContent = '';
  try {
    const data = await cmd('SECURITY.HIBP_CHECK', { password: pw });
    out.textContent = JSON.stringify(data, null, 2);
    const count = data.breach_count ?? data.count ?? 0;
    if (count > 0) {
      verdict.innerHTML = `<span class="text-2xl">⚠️</span><div><div class="font-bold text-red-300">Compromised password</div><div class="text-xs text-white/50 mt-0.5">Seen ${count.toLocaleString()} times in data breaches</div></div>`;
    } else {
      verdict.innerHTML = `<span class="text-2xl">✅</span><div><div class="font-bold text-green-300">Not found in breaches</div><div class="text-xs text-white/50 mt-0.5">No known breach exposure found</div></div>`;
    }
  } catch (e) { verdict.textContent = 'Error: ' + e.message; }
}

async function geoValidate() {
  const ip = document.getElementById('geo-ip').value.trim();
  const expected = document.getElementById('geo-expected').value.trim();
  const trusted = document.getElementById('geo-trusted').value.trim();
  const result = document.getElementById('geo-result');
  const verdict = document.getElementById('geo-verdict');
  const out = document.getElementById('geo-out');
  if (!ip) { alert('Session IP required'); return; }
  result.classList.remove('hidden');
  try {
    const params = { session_ip: ip };
    if (expected) params.expected_location = expected;
    if (trusted) params.trusted_locations = trusted.split(',').map(s => s.trim());
    const data = await cmd('SECURITY.GEO_VALIDATE', params);
    out.textContent = JSON.stringify(data, null, 2);
    if (data.is_valid || data.valid) {
      verdict.innerHTML = `<span class="text-2xl">✅</span><div class="font-bold text-green-300">Location valid</div>`;
    } else {
      verdict.innerHTML = `<span class="text-2xl">🚨</span><div><div class="font-bold text-red-300">Anomalous location</div><div class="text-xs text-white/50 mt-0.5">${escH(data.detected_country || ip)} is outside trusted zones</div></div>`;
    }
  } catch (e) {
    out.textContent = 'Error: ' + e.message;
    verdict.textContent = e.message;
  }
}

async function checkPerm() {
  const uid = document.getElementById('pc-uid').value.trim();
  const perm = document.getElementById('pc-perm').value.trim();
  const team = document.getElementById('pc-team').value.trim();
  const result = document.getElementById('pc-result');
  if (!uid || !perm) { result.innerHTML = '<span class="text-red-300">User ID and permission code required</span>'; return; }
  result.innerHTML = '<span class="text-white/60">Checking…</span>';
  try {
    const params = { user_id: uid, permission_code: perm };
    if (team) params.team_id = team;
    const data = await cmd('PERM.CHECK', params);
    result.innerHTML = (data.allowed || data.has_permission)
      ? '<span class="text-green-300 font-semibold">✓ Allowed</span>'
      : '<span class="text-red-300 font-semibold">✗ Denied</span>';
  } catch (e) { result.innerHTML = `<span class="text-red-300">✗ ${escH(e.message)}</span>`; }
}

async function userPerms() {
  const uid = document.getElementById('up-uid').value.trim();
  const team = document.getElementById('up-team').value.trim();
  const out = document.getElementById('up-out');
  if (!uid) { alert('User ID required'); return; }
  out.classList.remove('hidden');
  out.textContent = 'Loading…';
  try {
    const params = { user_id: uid };
    if (team) params.team_id = team;
    const data = await cmd('PERM.USER_PERMS', params);
    out.textContent = JSON.stringify(data, null, 2);
  } catch (e) { out.textContent = 'Error: ' + e.message; }
}

async function assignRole() {
  const uid = document.getElementById('ar-uid').value.trim();
  const role = document.getElementById('ar-role').value.trim();
  const team = document.getElementById('ar-team').value.trim();
  const msg = document.getElementById('ar-msg');
  if (!uid || !role) { msg.innerHTML = '<span class="text-red-300">User ID and Role ID required</span>'; return; }
  msg.innerHTML = '<span class="text-white/60">Assigning…</span>';
  try {
    const params = { user_id: uid, role_id: role };
    if (team) params.team_id = team;
    await cmd('PERM.ASSIGN_ROLE', params);
    msg.innerHTML = '<span class="text-green-300">✓ Role assigned.</span>';
  } catch (e) { msg.innerHTML = `<span class="text-red-300">✗ ${escH(e.message)}</span>`; }
}

async function removeRole() {
  const uid = document.getElementById('ar-uid').value.trim();
  const role = document.getElementById('ar-role').value.trim();
  const team = document.getElementById('ar-team').value.trim();
  const msg = document.getElementById('ar-msg');
  if (!uid || !role) { msg.innerHTML = '<span class="text-red-300">User ID and Role ID required</span>'; return; }
  if (!confirm(`Remove role ${role} from user ${uid}?`)) return;
  msg.innerHTML = '<span class="text-white/60">Removing…</span>';
  try {
    const params = { user_id: uid, role_id: role };
    if (team) params.team_id = team;
    await cmd('PERM.REMOVE_ROLE', params);
    msg.innerHTML = '<span class="text-green-300">✓ Role removed.</span>';
  } catch (e) { msg.innerHTML = `<span class="text-red-300">✗ ${escH(e.message)}</span>`; }
}

const t = token();
if (t) {
  try {
    const payload = JSON.parse(atob(t.split('.')[1]));
    const el = document.getElementById('nav-user');
    if (el) el.textContent = payload.sub || payload.email || '';
  } catch {}
}

Actions.register({ switchTab, botDetect, botScore, hibpCheck, geoValidate, checkPerm, userPerms, assignRole, removeRole });
