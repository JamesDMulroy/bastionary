  const fmtUptime = (s) => {
    if (s < 60) return [s.toFixed(0), 's'];
    if (s < 3600) return [(s/60).toFixed(1), 'min'];
    if (s < 86400) return [(s/3600).toFixed(1), 'h'];
    return [(s/86400).toFixed(1), 'd'];
  };
  const set = (id, v) => {
    const el = document.getElementById(id);
    if (el && el.textContent !== String(v)) {
      el.textContent = v;
      el.classList.remove('flash');
      void el.offsetWidth;
      el.classList.add('flash');
    }
  };
  let timer = null;

  function degradeRestricted() {
    document.getElementById('metrics-grid').style.display = 'none';
    document.getElementById('providers-card').style.display = 'none';
    document.getElementById('metrics-restricted').classList.remove('u-display-none');
    document.getElementById('metrics-restricted').style.display = '';
    const pill = document.getElementById('status-pill');
    pill.textContent = 'Healthy — metrics restricted';
    pill.style.background = 'rgba(148,163,184,0.12)';
    pill.style.borderColor = 'rgba(148,163,184,0.3)';
    pill.style.color = '';
    if (timer) {
      clearInterval(timer);
      timer = null;
    }
  }

  async function tick() {
    try {
      const t0 = performance.now();
      const r = await bxFetch('/metrics', { cache: 'no-store' });
      if (r.status === 403 || r.status === 401) {
        degradeRestricted();
        return;
      }
      const dt = performance.now() - t0;
      const j = await bxJson(r);
      const [u, unit] = fmtUptime(j.uptime_seconds || 0);
      set('uptime', u);
      document.getElementById('uptime-unit').textContent = unit;
      set('cmds', j.commands_registered);
      set('users', (j.users_total || 0).toLocaleString());
      set('sessions', (j.active_sessions || 0).toLocaleString());
      set('p-sms', j.providers.sms);
      set('p-email', j.providers.email);
      const lat = j.latency_ms || {};
      set('lat-p50', lat.p50 ?? '—');
      set('lat-p95', lat.p95 ?? '—');
      set('lat-p99', lat.p99 ?? '—');
      const req = j.requests || {};
      set('req-total', (req.total || 0).toLocaleString());
      const total = req.total || 0;
      const errs = (req['4xx'] || 0) + (req['5xx'] || 0);
      const rate = total > 0 ? ((errs / total) * 100).toFixed(2) : '0.00';
      set('err-rate', rate);
    } catch (e) {
      const pill = document.getElementById('status-pill');
      pill.textContent = 'Unreachable';
      pill.style.background = 'rgba(248,113,113,0.1)';
      pill.style.borderColor = 'rgba(248,113,113,0.3)';
      pill.style.color = 'var(--err)';
    }
  }
  tick();
  timer = setInterval(tick, 2000);
