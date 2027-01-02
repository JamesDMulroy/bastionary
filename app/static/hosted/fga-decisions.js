(function () {
  'use strict';

  var CURSOR = '';

  function byId(id) {
    return document.getElementById(id);
  }

  function params() {
    var query = new URLSearchParams();
    var subject = byId('d-subject').value.trim();
    var resource = byId('d-resource').value.trim();
    var allowed = byId('d-allowed').value;
    var since = byId('d-since').value;
    var until = byId('d-until').value;
    query.set('namespace', FgaApi.ns());
    if (subject) query.set('subject', subject);
    if (resource) query.set('resource', resource);
    if (allowed) query.set('allowed', allowed);
    if (since) query.set('since', new Date(since).toISOString());
    if (until) query.set('until', new Date(until).toISOString());
    return query;
  }

  function showError(error) {
    var wrap = byId('d-wrap');
    wrap.textContent = error && error.message ? error.message : String(error);
    wrap.className = 'text-red-400';
  }

  function render(data, append) {
    var wrap = byId('d-wrap');
    wrap.className = '';
    var decisions = data.decisions || [];
    var rows = decisions.map(function (item) {
      var result = item.allowed ? '<span class="allowed">Allowed</span>' : '<span class="denied">Denied</span>';
      return '<tr><td>' + escH(String(item.timestamp == null ? '' : item.timestamp)) +
        '</td><td>' + escH(String(item.subject == null ? '' : item.subject)) +
        '</td><td>' + escH(String(item.action == null ? '' : item.action)) +
        '</td><td>' + escH(String(item.resource == null ? '' : item.resource)) +
        '</td><td>' + result + '</td><td>' + escH(String(item.matched_by == null ? '' : item.matched_by)) +
        '</td><td>' + escH(String(item.latency_ms == null ? '' : item.latency_ms)) + '</td></tr>';
    }).join('');
    var table = append ? wrap.querySelector('table.tbl') : null;
    if (table) {
      table.tBodies[0].insertAdjacentHTML('beforeend', rows);
    } else if (!decisions.length && !append) {
      wrap.innerHTML = '<div class="empty-state">No decisions logged</div>';
    } else if (!append || !wrap.querySelector('table.tbl')) {
      wrap.innerHTML = '<table class="tbl"><thead><tr><th>Time</th><th>Subject</th><th>Action</th><th>Resource</th><th>Result</th><th>Matched by</th><th>Latency (ms)</th></tr></thead><tbody>' + rows + '</tbody></table>';
    }
    CURSOR = data.next_before || '';
    byId('d-more').hidden = !CURSOR;
  }

  async function loadDecisions(append) {
    try {
      var query = params();
      query.set('limit', '100');
      if (append && CURSOR) query.set('before', CURSOR);
      var data = await FgaApi.api('GET', '/api/fga/decisions?' + query.toString());
      render(data, append);
    } catch (error) {
      showError(error);
    }
  }

  async function exportDecisions(fmt) {
    try {
      var query = params();
      query.set('format', fmt);
      var response = await bxFetch('/api/fga/decisions/export?' + query.toString(), {
        headers: { Authorization: 'Bearer ' + FgaApi.TOKEN }
      });
      if (!response.ok) throw new Error(await response.text());
      var blob = await response.blob();
      var link = document.createElement('a');
      link.href = URL.createObjectURL(blob);
      link.download = 'fga-decisions.' + (fmt === 'cef' ? 'cef.txt' : 'jsonl');
      link.click();
      setTimeout(function () { URL.revokeObjectURL(link.href); }, 1000);
    } catch (error) {
      showError(error);
    }
  }

  function init() {
    byId('d-filter').addEventListener('click', function () {
      CURSOR = '';
      loadDecisions(false);
    });
    byId('m-ns').addEventListener('change', function () { CURSOR = ''; loadDecisions(false); });
    byId('d-more').addEventListener('click', function () { loadDecisions(true); });
    byId('d-export-jsonl').addEventListener('click', function () { exportDecisions('jsonl'); });
    byId('d-export-cef').addEventListener('click', function () { exportDecisions('cef'); });
    loadDecisions(false);
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', init);
  } else {
    init();
  }
}());
