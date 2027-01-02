(function () {
  'use strict';

  const TOKEN = sessionStorage.getItem('bastionary_token');
  const $ = function (id) { return document.getElementById(id); };
  const ns = function () {
    return ($('m-ns').value || '').trim() || 'default';
  };

  async function api(method, path, body) {
    const r = await bxFetch(path, {
      method: method,
      headers: {
        'Authorization': 'Bearer ' + TOKEN,
        'Content-Type': 'application/json'
      },
      body: body ? JSON.stringify(body) : undefined
    });
    let j;
    try { j = await bxJson(r); } catch (e) { j = {}; }
    if (!r.ok || !j.ok) {
      const detail = Array.isArray(j.detail) ? j.detail[0] : j.detail;
      const message = detail && typeof detail === 'object' ? detail.msg : detail;
      throw Error(message || (j.error && j.error.message) || 'HTTP ' + r.status);
    }
    return j.data;
  }

  window.FgaApi = { api: api, ns: ns, TOKEN: TOKEN };

  function show(html, kind) {
    const cls = kind === 'ok' ? ' text-green-400' : kind === 'err' ? ' text-red-400' : '';
    $('m-result').innerHTML = '<div class="' + cls.trim() + '">' + html + '</div>';
  }

  function esc(value) { return escH(String(value == null ? '' : value)); }
  function table(headers, rows) {
    return '<table class="tbl"><thead><tr>' + headers.map(function (h) { return '<th>' + esc(h) + '</th>'; }).join('') +
      '</tr></thead><tbody>' + rows.map(function (row) {
        return '<tr>' + row.map(function (cell) { return '<td>' + esc(cell) + '</td>'; }).join('') + '</tr>';
      }).join('') + '</tbody></table>';
  }
  function errorMessage(e) { show(esc(e.message || e), 'err'); }
  function withDisabled(button, work) {
    return async function () {
      button.disabled = true;
      try { await work(); } catch (e) { errorMessage(e); } finally { button.disabled = false; }
    };
  }

  async function loadModel() {
    try {
      const data = await api('GET', '/api/fga/model?namespace=' + encodeURIComponent(ns()));
      $('m-dsl').value = data.dsl || '';
    } catch (e) { errorMessage(e); }
  }

  async function loadVersions() {
    try {
      const data = await api('GET', '/api/fga/model/versions?namespace=' + encodeURIComponent(ns()) + '&limit=50');
      const versions = data.versions || [];
      if (!versions.length) {
        $('m-versions').innerHTML = '<div class="empty-state">No versions yet</div>';
        return;
      }
      $('m-versions').innerHTML = versions.map(function (v) {
        return '<div class="version"><span>v' + esc(v.seq) + '</span> ' + esc(new Date(v.created_at).toLocaleString()) +
          ' <span>' + esc(v.notes) + '</span> <button type="button" data-act="view" data-seq="' + esc(v.seq) + '">View</button>' +
          ' <button type="button" data-act="rollback" data-seq="' + esc(v.seq) + '">Roll back</button></div>';
      }).join('');
    } catch (e) {
      $('m-versions').innerHTML = '<div class="empty-state">' + esc(e.message || e) + '</div>';
      errorMessage(e);
    }
  }

  async function validate() {
    const data = await api('POST', '/api/fga/model/validate', { dsl: $('m-dsl').value });
    show(data.valid ? 'Valid' : (data.errors || []).map(esc).join('<br>'), data.valid ? 'ok' : 'err');
  }

  async function analyze() {
    const data = await api('POST', '/api/fga/model/analyze', { namespace: ns(), dsl: $('m-dsl').value });
    const summary = data.summary || {};
    const findings = data.findings || [];
    let html = 'Errors: ' + esc(summary.error || 0) + ', Warnings: ' + esc(summary.warning || 0) + ', Info: ' + esc(summary.info || 0);
    html += findings.length ? table(['Severity', 'Code', 'Message', 'Location'], findings.map(function (f) {
      return [f.severity, f.code, f.message, f.location];
    })) : '<br>No findings';
    show(html);
  }

  async function diff() {
    const data = await api('POST', '/api/fga/model/diff', { namespace: ns(), dsl: $('m-dsl').value });
    const labels = ['types_added', 'types_removed', 'relations_added', 'relations_removed', 'relations_changed'];
    const lines = labels.filter(function (key) { return (data[key] || []).length; }).map(function (key) {
      return '<div>' + esc(key) + ': ' + (data[key] || []).map(esc).join(', ') + '</div>';
    });
    const impacts = data.relations_impact || [];
    impacts.forEach(function (item) { lines.push('<div>' + esc(item.relation) + ': ' + esc(item.impact) + '</div>'); });
    show(lines.length ? lines.join('') : 'No changes');
  }

  async function impact() {
    const data = await api('POST', '/api/fga/model/impact', { namespace: ns(), dsl: $('m-dsl').value });
    let html = 'Checked ' + esc(data.checked) + ' of ' + esc(data.candidates_total) + ' candidate checks over ' + esc(data.tuples_loaded) +
      ' tuples; ' + esc(data.gained || 0) + ' gain access, ' + esc(data.lost || 0) + ' lose access';
    if (data.truncated || data.changes_truncated) html += '<br>partial result: limits reached';
    html += table(['Subject', 'Relation', 'Resource', 'Before', 'After'], (data.changes || []).map(function (c) {
      return [c.subject, c.relation, c.resource, c.before, c.after];
    }));
    show(html);
  }

  async function save() {
    const body = { namespace: ns(), dsl: $('m-dsl').value };
    const notes = $('m-notes').value;
    if (notes) body.notes = notes;
    await api('PUT', '/api/fga/model', body);
    show('Saved', 'ok');
    await loadVersions();
  }

  async function versionAction(button) {
    const seq = button.getAttribute('data-seq');
    button.disabled = true;
    try {
      if (button.getAttribute('data-act') === 'view') {
        const data = await api('GET', '/api/fga/model/versions/' + encodeURIComponent(seq) + '?namespace=' + encodeURIComponent(ns()));
        $('m-dsl').value = data.dsl || '';
        show('Loaded v' + esc(seq) + ' into the editor (not saved)', 'ok');
        return;
      }
      if (!confirm('Roll back to v' + seq + '? This saves it as a new version.')) return;
      await api('POST', '/api/fga/model/rollback', { version: Number(seq), namespace: ns() });
      await loadModel();
      await loadVersions();
      show('Rolled back to v' + esc(seq), 'ok');
    } finally { button.disabled = false; }
  }

  function init() {
    $('m-ns').addEventListener('change', function () { loadModel(); loadVersions(); });
    $('m-validate').addEventListener('click', withDisabled($('m-validate'), validate));
    $('m-analyze').addEventListener('click', withDisabled($('m-analyze'), analyze));
    $('m-diff').addEventListener('click', withDisabled($('m-diff'), diff));
    $('m-impact').addEventListener('click', withDisabled($('m-impact'), impact));
    $('m-save').addEventListener('click', withDisabled($('m-save'), save));
    $('m-versions-reload').addEventListener('click', withDisabled($('m-versions-reload'), loadVersions));
    $('m-versions').addEventListener('click', function (event) {
      const button = event.target.closest('button[data-seq]');
      if (button) versionAction(button).catch(errorMessage);
    });
    loadModel();
    loadVersions();
  }

  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', init);
  else init();
}());
