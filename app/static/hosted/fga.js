const TOKEN = sessionStorage.getItem('bastionary_token');

async function exec(command, params = {}) {
  const r = await bxFetch('/api/v1/execute', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json', 'Authorization': `Bearer ${TOKEN}` },
    body: JSON.stringify({ command, params })
  });
  const body = await bxJson(r);
  if (!body.ok) throw new Error(body.error?.message || 'Command failed');
  return body.data;
}

function relTime(ts) {
  if (!ts) return '—';
  const d = Math.floor((Date.now() - new Date(ts)) / 1000);
  if (d < 60) return `${d}s ago`;
  if (d < 3600) return `${Math.floor(d/60)}m ago`;
  if (d < 86400) return `${Math.floor(d/3600)}h ago`;
  return `${Math.floor(d/86400)}d ago`;
}

if (!TOKEN) {
  document.getElementById('auth-warn').innerHTML =
    `<div class="alert alert-err mb-6">Not authenticated. <a href="/login" class="underline">Log in</a> first.</div>`;
}

let allTuples = [];

// ── Load tuples ──────────────────────────────────────────────────────────────
async function loadTuples(filters = {}) {
  try {
    const params = { limit: 200, ...filters };
    // Remove empty string values
    Object.keys(params).forEach(k => { if (params[k] === '') delete params[k]; });
    const d = await exec('FGA.READ', params);
    allTuples = d.tuples || [];
    renderTuples(allTuples);
    // Update stats
    const objects = new Set(allTuples.map(t => t.object)).size;
    const subjects = new Set(allTuples.map(t => t.subject)).size;
    const namespaces = new Set(allTuples.map(t => t.namespace)).size;
    document.getElementById('stat-total').textContent = d.total || allTuples.length;
    document.getElementById('stat-objects').textContent = objects;
    document.getElementById('stat-subjects').textContent = subjects;
    document.getElementById('stat-namespaces').textContent = namespaces;
  } catch(e) {
    document.getElementById('tuples-wrap').innerHTML = `<div class="alert alert-err">${escH(e.message)}</div>`;
  }
}

function renderTuples(tuples) {
  const wrap = document.getElementById('tuples-wrap');
  if (!tuples.length) {
    wrap.innerHTML = `<div class="empty-state">
      <svg class="u-margin-0-auto-12px" width="40" height="40" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5"><path d="M12 2L2 7l10 5 10-5-10-5zM2 17l10 5 10-5M2 12l10 5 10-5"/></svg>
      <div>No tuples found</div>
      <div class="u-font-size-70179e">Write your first tuple to get started</div>
    </div>`;
    return;
  }
  const rows = tuples.map(t => {
    const [objType, ...objRest] = (t.object || '').split(':');
    const [subType, ...subRest] = (t.subject || '').split(':');
    return `<tr>
      <td class="mono"><span class="tuple-sub">${escH(subType)}:<strong>${escH(subRest.join(':'))}</strong></span></td>
      <td class="mono"><span class="tuple-rel">${escH(t.relation)}</span></td>
      <td class="mono"><span class="tuple-obj">${escH(objType)}:<strong>${escH(objRest.join(':'))}</strong></span></td>
      <td><span class="tuple-ns">${escH(t.namespace || 'default')}</span></td>
      <td class="muted text-xs">${relTime(t.created_at)}</td>
      <td><button class="btn-danger" data-click="deleteTuple" data-args="${escH(JSON.stringify([t.id]))}">Delete</button></td>
    </tr>`;
  }).join('');
  wrap.innerHTML = `<div class="u-overflow-x-d7111f">
    <table class="tbl">
      <thead class="u-position-18f25f"><tr>
        <th>Subject</th><th>Relation</th><th>Object</th><th>Namespace</th><th>Created</th><th></th>
      </tr></thead>
      <tbody>${rows}</tbody>
    </table>
  </div>`;
}

// ── Filter handler ────────────────────────────────────────────────────────────
document.getElementById('btn-filter').addEventListener('click', () => {
  loadTuples({
    object_type: document.getElementById('f-obj-type').value.trim(),
    object_id: document.getElementById('f-obj-id').value.trim(),
    relation: document.getElementById('f-rel').value.trim(),
    subject_type: document.getElementById('f-sub-type').value.trim(),
    subject_id: document.getElementById('f-sub-id').value.trim(),
  });
});

// Enter to filter
['f-obj-type','f-obj-id','f-rel','f-sub-type','f-sub-id'].forEach(id => {
  document.getElementById(id).addEventListener('keydown', e => {
    if (e.key === 'Enter') document.getElementById('btn-filter').click();
  });
});

// ── Delete tuple ──────────────────────────────────────────────────────────────
async function deleteTuple(id) {
  const t = allTuples.find(x => x.id === id);
  if (!t) return;
  if (!confirm(`Delete tuple?\n${t.subject} → ${t.relation} → ${t.object}`)) return;
  try {
    const [objType, ...objRest] = (t.object || '').split(':');
    const [subType, ...subRest] = (t.subject || '').split(':');
    await exec('FGA.DELETE', {
      object_type: objType, object_id: objRest.join(':'),
      relation: t.relation,
      subject_type: subType, subject_id: subRest.join(':'),
      namespace: t.namespace || 'default',
    });
    document.getElementById('tuples-alert').innerHTML = `<div class="alert alert-ok">Tuple deleted.</div>`;
    await loadTuples();
    setTimeout(() => document.getElementById('tuples-alert').innerHTML = '', 3000);
  } catch(e) {
    document.getElementById('tuples-alert').innerHTML = `<div class="alert alert-err">${escH(e.message)}</div>`;
  }
}

// ── Permission check ──────────────────────────────────────────────────────────
document.getElementById('btn-check').addEventListener('click', async () => {
  const params = {
    subject_type: document.getElementById('chk-sub-type').value.trim(),
    subject_id: document.getElementById('chk-sub-id').value.trim(),
    relation: document.getElementById('chk-rel').value.trim(),
    object_type: document.getElementById('chk-obj-type').value.trim(),
    object_id: document.getElementById('chk-obj-id').value.trim(),
  };
  if (!params.subject_type || !params.subject_id || !params.relation || !params.object_type || !params.object_id) {
    document.getElementById('check-result').innerHTML = `<div class="alert alert-err">All fields required.</div>`;
    return;
  }
  const btn = document.getElementById('btn-check');
  btn.disabled = true; btn.textContent = 'Checking…';
  document.getElementById('check-result').innerHTML = '';
  try {
    const d = await exec('FGA.CHECK', params);
    document.getElementById('check-result').innerHTML = d.allowed
      ? `<div class="alert alert-ok text-center">
          <div class="check-allowed">✓ ALLOWED</div>
          <div class="mt-1 mono text-xs opacity-70">${escH(d.subject)} → ${escH(d.relation)} → ${escH(d.object)}</div>
        </div>`
      : `<div class="alert alert-deny text-center">
          <div class="check-denied">✗ DENIED</div>
          <div class="mt-1 mono text-xs opacity-70">${escH(d.subject)} → ${escH(d.relation)} → ${escH(d.object)}</div>
        </div>`;
  } catch(e) {
    document.getElementById('check-result').innerHTML = `<div class="alert alert-err">${escH(e.message)}</div>`;
  } finally {
    btn.disabled = false; btn.textContent = 'Check Permission';
  }
});

// ── Expand ────────────────────────────────────────────────────────────────────
const escFga = (s) => String(s == null ? "" : s).replace(/[&<>]/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;" }[c]));
document.getElementById("btn-explain").addEventListener("click", async () => {
  const subject_type = document.getElementById("chk-sub-type").value.trim();
  const subject_id = document.getElementById("chk-sub-id").value.trim();
  const relation = document.getElementById("chk-rel").value.trim();
  const object_type = document.getElementById("chk-obj-type").value.trim();
  const object_id = document.getElementById("chk-obj-id").value.trim();
  const out = document.getElementById("explain-result");
  if (!subject_type || !subject_id || !relation || !object_type || !object_id) {
    out.innerHTML = `<div class="alert alert-err">All fields required.</div>`;
    return;
  }
  const btn = document.getElementById("btn-explain");
  btn.disabled = true;
  btn.textContent = "Explaining...";
  out.innerHTML = "";
  try {
    const d = await exec("FGA.EXPLAIN", { subject_type, subject_id, relation, object_type, object_id });
    const head = `<div class="alert ${d.allowed ? "alert-ok" : "alert-deny"}">${escFga(d.reason)}</div>`;
    const rows = (d.trace || []).map(r => `<div data-depth="${Number(r.depth) || 0}" class="text-xs mono">${r.matched ? "OK " : "- "}${escFga(r.step)} [${escFga(r.kind)}]</div>`).join("");
    out.innerHTML = head + rows;
    out.querySelectorAll('[data-depth]').forEach(el => { el.style.marginLeft = (Number(el.dataset.depth) * 16) + 'px'; });
  } catch (e) {
    out.innerHTML = `<div class="alert alert-err">${escFga(e.message)}</div>`;
  } finally {
    btn.disabled = false;
    btn.textContent = "Explain decision";
  }
});

document.getElementById('btn-expand').addEventListener('click', async () => {
  const params = {
    object_type: document.getElementById('exp-obj-type').value.trim(),
    object_id: document.getElementById('exp-obj-id').value.trim(),
    relation: document.getElementById('exp-rel').value.trim(),
  };
  if (!params.object_type || !params.object_id || !params.relation) {
    document.getElementById('expand-result').innerHTML = `<div class="alert alert-err">All fields required.</div>`;
    return;
  }
  const btn = document.getElementById('btn-expand');
  btn.disabled = true; btn.textContent = 'Expanding…';
  document.getElementById('expand-result').innerHTML = '';
  try {
    const d = await exec('FGA.EXPAND', params);
    const subjects = d.subjects || [];
    if (!subjects.length) {
      document.getElementById('expand-result').innerHTML = `<div class="muted text-sm">No subjects found with <span class="mono">${escH(params.relation)}</span> on <span class="mono">${escH(params.object_type)}:${escH(params.object_id)}</span></div>`;
      return;
    }
    document.getElementById('expand-result').innerHTML = `
      <div class="text-xs muted mb-2">${subjects.length} subject(s) with <span class="mono text-amber-300">${escH(params.relation)}</span> on <span class="mono text-blue-300">${escH(params.object_type)}:${escH(params.object_id)}</span></div>
      <div class="flex flex-wrap gap-2">
        ${subjects.map(s => `<span class="pill pill-purple u-font-family-jetbrains-mono-monospace">${escH(typeof s === 'string' ? s : JSON.stringify(s))}</span>`).join('')}
      </div>`;
  } catch(e) {
    document.getElementById('expand-result').innerHTML = `<div class="alert alert-err">${escH(e.message)}</div>`;
  } finally {
    btn.disabled = false; btn.textContent = 'Expand';
  }
});

// ── Write tuple modal ─────────────────────────────────────────────────────────
document.getElementById('btn-write').addEventListener('click', () => {
  ['w-sub-type','w-sub-id','w-rel','w-obj-type','w-obj-id','w-ns'].forEach(id => {
    const el = document.getElementById(id);
    if (el) el.value = '';
  });
  document.getElementById('write-alert').innerHTML = '';
  document.getElementById('write-preview').textContent = 'Fill in the fields above to preview the tuple';
  document.getElementById('write-preview').style.color = 'rgba(255,255,255,0.3)';
  document.getElementById('modal-write').classList.add('open');
});

// Live preview
['w-sub-type','w-sub-id','w-rel','w-obj-type','w-obj-id'].forEach(id => {
  document.getElementById(id).addEventListener('input', updatePreview);
});

function updatePreview() {
  const st = document.getElementById('w-sub-type').value || '?';
  const si = document.getElementById('w-sub-id').value || '?';
  const rel = document.getElementById('w-rel').value || '?';
  const ot = document.getElementById('w-obj-type').value || '?';
  const oi = document.getElementById('w-obj-id').value || '?';
  const prev = document.getElementById('write-preview');
  prev.style.color = '';
  prev.innerHTML = `<span class="tuple-sub">${escH(st)}:${escH(si)}</span>  <span class="tuple-rel">${escH(rel)}</span>  <span class="tuple-obj">${escH(ot)}:${escH(oi)}</span>`;
}

document.getElementById('btn-do-write').addEventListener('click', async () => {
  const params = {
    subject_type: document.getElementById('w-sub-type').value.trim(),
    subject_id: document.getElementById('w-sub-id').value.trim(),
    relation: document.getElementById('w-rel').value.trim(),
    object_type: document.getElementById('w-obj-type').value.trim(),
    object_id: document.getElementById('w-obj-id').value.trim(),
  };
  const ns = document.getElementById('w-ns').value.trim();
  if (ns) params.namespace = ns;
  if (!params.subject_type || !params.subject_id || !params.relation || !params.object_type || !params.object_id) {
    document.getElementById('write-alert').innerHTML = `<div class="alert alert-err">All required fields must be filled.</div>`;
    return;
  }
  const btn = document.getElementById('btn-do-write');
  btn.disabled = true; btn.textContent = 'Writing…';
  document.getElementById('write-alert').innerHTML = '';
  try {
    await exec('FGA.WRITE', params);
    document.getElementById('modal-write').classList.remove('open');
    document.getElementById('tuples-alert').innerHTML = `<div class="alert alert-ok">Tuple written.</div>`;
    await loadTuples();
    setTimeout(() => document.getElementById('tuples-alert').innerHTML = '', 3000);
  } catch(e) {
    document.getElementById('write-alert').innerHTML = `<div class="alert alert-err">${escH(e.message)}</div>`;
  } finally {
    btn.disabled = false; btn.textContent = 'Write Tuple';
  }
});

// ── Modal close ───────────────────────────────────────────────────────────────
document.querySelectorAll('[data-close-modal]').forEach(btn => {
  btn.addEventListener('click', () => document.getElementById(btn.dataset.closeModal)?.classList.remove('open'));
});
document.querySelectorAll('.modal-bg').forEach(bg => {
  bg.addEventListener('click', e => { if (e.target === bg) bg.classList.remove('open'); });
});
document.addEventListener('keydown', e => {
  if (e.key === 'Escape') document.querySelectorAll('.modal-bg.open').forEach(m => m.classList.remove('open'));
});

// ── Boot ──────────────────────────────────────────────────────────────────────
loadTuples();

Actions.register({ deleteTuple });
