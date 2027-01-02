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

let allSteps = [];

async function loadSteps() {
  const container = document.getElementById('steps-container');
  container.innerHTML = '<div class="glass rounded-2xl p-6 text-white/60 text-sm">Loading…</div>';
  try {
    const data = await cmd('PROFILE.GET_STEPS');
    document.getElementById('raw-out').textContent = JSON.stringify(data, null, 2);
    allSteps = data.steps || data.items || (Array.isArray(data) ? data : []);
    renderSteps(allSteps);
  } catch (e) {
    container.innerHTML = `<div class="glass rounded-2xl p-6 text-red-300 text-sm">${escH(e.message)}</div>`;
  }
}

function renderSteps(steps) {
  const container = document.getElementById('steps-container');
  if (!steps.length) {
    container.innerHTML = '<div class="glass rounded-2xl p-6 text-white/60 text-sm">No onboarding steps found.</div>';
    updateProgress(0, 0);
    return;
  }

  const done = steps.filter(s => s.completed || s.status === 'completed').length;
  updateProgress(done, steps.length);

  container.innerHTML = steps.map((s, i) => {
    const isCompleted = s.completed || s.status === 'completed';
    const isCurrent = !isCompleted && (i === 0 || steps[i-1].completed || steps[i-1].status === 'completed');
    const circleClass = isCompleted ? 'step-done' : isCurrent ? 'step-active' : 'step-pending';
    const circleContent = isCompleted ? '✓' : (i + 1);
    return `
      <div class="glass step-card rounded-2xl p-5 mb-3 ${isCurrent ? 'current' : ''}">
        <div class="flex items-start gap-4">
          <div class="step-circle ${circleClass}">${circleContent}</div>
          <div class="flex-1 min-w-0">
            <div class="flex items-center justify-between gap-3">
              <div>
                <div class="font-semibold text-sm ${isCompleted ? 'text-white/50 line-through' : ''}">${escH(s.title || s.name || s.step_id || 'Step ' + (i+1))}</div>
                ${s.description ? `<div class="text-xs text-white/60 mt-0.5">${escH(s.description)}</div>` : ''}
              </div>
              ${!isCompleted ? `
                <button data-click="openCompletePanel" data-args="${escH(JSON.stringify([s.step_id || s.id, s.title || s.name || '']))}"
                  class="btn ${isCurrent ? 'btn-primary' : 'btn-ghost'} text-xs py-1.5 px-3 flex-shrink-0">
                  ${isCurrent ? 'Complete' : 'Skip to this'}
                </button>` : ''}
            </div>
          </div>
        </div>
      </div>`;
  }).join('');
}

function updateProgress(done, total) {
  const pct = total > 0 ? Math.round((done / total) * 100) : 0;
  document.getElementById('progress-fill').style.width = pct + '%';
  document.getElementById('progress-label').textContent = total > 0 ? `${done} / ${total} steps (${pct}%)` : '—';
}

async function getNextStep() {
  const msg = document.getElementById('next-step-msg');
  msg.textContent = 'Loading next step…';
  try {
    const data = await cmd('PROFILE.NEXT_STEP');
    document.getElementById('raw-out').textContent = JSON.stringify(data, null, 2);
    document.getElementById('raw-out').classList.remove('hidden');
    const s = data.step || data;
    if (!s || s.all_complete || s.completed_all) {
      msg.innerHTML = '<span class="text-green-300">✓ All steps complete!</span>';
      return;
    }
    const id = s.step_id || s.id;
    const title = s.title || s.name || id;
    msg.innerHTML = `Next: <span class="text-purple-300 font-semibold">${escH(title)}</span>`;
    openCompletePanel(id, title, s.description || '');
  } catch (e) { msg.innerHTML = `<span class="text-red-300">${escH(e.message)}</span>`; }
}

function openCompletePanel(stepId, title, description = '') {
  document.getElementById('complete-id').value = stepId;
  document.getElementById('complete-value').value = '';
  document.getElementById('complete-step-info').textContent = title + (description ? ' — ' + description : '');
  document.getElementById('complete-msg').innerHTML = '';
  document.getElementById('complete-panel').classList.remove('hidden');
  document.getElementById('complete-panel').scrollIntoView({ behavior: 'smooth', block: 'center' });
}

function closeCompletePanel() {
  document.getElementById('complete-panel').classList.add('hidden');
}

function toggleRawOutput() {
  document.getElementById('raw-out').classList.toggle('hidden');
}

async function completeStep() {
  const stepId = document.getElementById('complete-id').value.trim();
  const value = document.getElementById('complete-value').value.trim();
  const msg = document.getElementById('complete-msg');
  if (!stepId) { msg.innerHTML = '<span class="text-red-300">Step ID required</span>'; return; }
  msg.innerHTML = '<span class="text-white/60">Completing step…</span>';
  try {
    const params = { step_id: stepId };
    if (value) params.value = value;
    const data = await cmd('PROFILE.COMPLETE_STEP', params);
    document.getElementById('raw-out').textContent = JSON.stringify(data, null, 2);
    msg.innerHTML = '<span class="text-green-300">✓ Step completed!</span>';
    setTimeout(() => {
      closeCompletePanel();
      loadSteps();
    }, 800);
  } catch (e) { msg.innerHTML = `<span class="text-red-300">✗ ${escH(e.message)}</span>`; }
}

document.addEventListener('DOMContentLoaded', loadSteps);

const t = token();
if (t) {
  try {
    const payload = JSON.parse(atob(t.split('.')[1]));
    const el = document.getElementById('nav-user');
    if (el) el.textContent = payload.sub || payload.email || '';
  } catch {}
}

Actions.register({ loadSteps, getNextStep, openCompletePanel, closeCompletePanel, toggleRawOutput, completeStep });
