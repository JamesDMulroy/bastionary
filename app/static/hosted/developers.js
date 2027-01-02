// ─── Code tab switching ─────────────────────────────────────────────
document.querySelectorAll('.code-tab-group').forEach(group => {
  const groupKey = group.dataset.group;
  group.querySelectorAll('.code-tab').forEach(tab => {
    tab.addEventListener('click', () => {
      const lang = tab.dataset.lang;
      group.querySelectorAll('.code-tab').forEach(t => t.classList.toggle('active', t === tab));
      document.querySelectorAll(`pre[data-group="${groupKey}"]`).forEach(pre => {
        pre.classList.toggle('hide', pre.dataset.lang !== lang);
      });
    });
  });
});

// ─── Copy buttons ───────────────────────────────────────────────────
document.querySelectorAll('.copy-btn[data-copy-group]').forEach(btn => {
  btn.addEventListener('click', async () => {
    const group = btn.dataset.copyGroup;
    const visible = document.querySelector(`pre[data-group="${group}"]:not(.hide)`);
    if (!visible) return;
    try {
      await navigator.clipboard.writeText(visible.innerText);
      btn.textContent = 'Copied ✓';
      btn.classList.add('copied');
      setTimeout(() => { btn.textContent = 'Copy'; btn.classList.remove('copied'); }, 1600);
    } catch (e) {
      btn.textContent = 'Failed';
      setTimeout(() => { btn.textContent = 'Copy'; }, 1600);
    }
  });
});

// ─── Command search (loads /api/v1/commands if available) ──────────
(async function loadCommands() {
  const listEl = document.getElementById('cmd-list');
  const loadEl = document.getElementById('cmd-loading');
  const searchEl = document.getElementById('cmd-search');
  let commands = [];

  try {
    const r = await bxFetch('/api/v1/commands');
    if (r.ok) {
      const body = await bxJson(r);
      commands = body.commands || body.data || body || [];
      if (!Array.isArray(commands)) commands = Object.keys(commands);
    }
  } catch (e) { /* fall through */ }

  if (!commands.length) {
    try {
      const r = await bxFetch('/api/openapi.json');
      if (r.ok) {
        const spec = await bxJson(r);
        const bag = new Set();
        Object.values(spec.paths || {}).forEach(methods => {
          Object.values(methods).forEach(op => {
            (op.tags || []).forEach(t => bag.add(t));
            if (op.operationId) bag.add(op.operationId);
          });
        });
        commands = [...bag];
      }
    } catch (e) { /* ignore */ }
  }

  if (!commands.length) {
    loadEl.textContent = 'Registry endpoint unavailable. Reference the core command groups above.';
    return;
  }

  loadEl.classList.add('hide');

  const normalized = commands
    .map(c => typeof c === 'string'
      ? { code: c, description: '' }
      : { code: c.code || c.name || c.command || '', description: c.description || c.desc || '', category: c.category || '' })
    .filter(c => c.code);

  function render(filter = '') {
    const f = filter.trim().toLowerCase();
    const matches = normalized
      .filter(c => !f || c.code.toLowerCase().includes(f) || (c.description || '').toLowerCase().includes(f))
      .sort((a, b) => a.code.localeCompare(b.code));
    listEl.innerHTML = matches.slice(0, 400).map(c =>
      `<div class="cmd-row" data-name="${escH(c.code)}">
         <span class="cmd-name">${escH(c.code)}</span>
         ${c.description ? `<span class="cmd-desc">${escH(c.description)}</span>` : ''}
       </div>`
    ).join('') || '<div class="muted text-sm col-span-2 px-3">No commands match.</div>';
    listEl.querySelectorAll('.cmd-row').forEach(row => {
      row.addEventListener('click', async () => {
        try { await navigator.clipboard.writeText(row.dataset.name); } catch (e) {}
        const name = row.querySelector('.cmd-name');
        const orig = name.textContent;
        name.textContent = orig + ' · copied';
        setTimeout(() => { name.textContent = orig; }, 1200);
      });
    });
  }

  render();
  searchEl.addEventListener('input', e => render(e.target.value));
})();

// ─── Active sidebar link on scroll ──────────────────────────────────
const sections = [...document.querySelectorAll('section[id], header[id]')];
const links = [...document.querySelectorAll('.side-link')];
function updateActive() {
  const y = window.scrollY + 140;
  let current = sections[0]?.id;
  for (const s of sections) {
    if (s.offsetTop <= y) current = s.id;
  }
  links.forEach(l => l.classList.toggle('active', l.getAttribute('href') === '#' + current));
}
window.addEventListener('scroll', updateActive, { passive: true });
updateActive();
