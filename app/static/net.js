/* Bastionary hosted pages: one place that turns a failed request into words a person can read.
   Load it before the page's own script.

   bxFetch(url, options)   like fetch, but a dropped connection throws Error(BX_OFFLINE)
                           instead of the browser's bare "Failed to fetch".
   bxJson(response)        the JSON body. A body that is not JSON, such as a proxy's error page,
                           becomes { ok: false, error: { code, message } } with text for its status.
   bxCommand(url, token, command, params)
                           never throws: the server's { ok: true, data, ... }, or
                           { ok: false, code, error: '<readable text>' }. */
var BX_OFFLINE = 'Cannot reach the server. Check your connection and try again.';

function bxStatusText(status) {
  if (status === 401) return 'Your session has ended. Sign in again.';
  if (status === 403) return 'You do not have permission to do this.';
  if (status === 404) return 'Not found.';
  if (status === 429) return 'Too many requests. Wait a moment and try again.';
  if (status >= 500) return 'The server had a problem (status ' + status + '). Try again shortly.';
  return 'Request failed (status ' + status + ').';
}

async function bxFetch(url, options) {
  try {
    return await fetch(url, options);
  } catch (e) {
    if (e && e.name === 'AbortError') throw e;
    throw new Error(BX_OFFLINE);
  }
}

async function bxJson(response) {
  try {
    return await response.json();
  } catch (e) {
    if (response.ok) return {};
    return { ok: false, error: { code: 'HTTP_' + response.status, message: bxStatusText(response.status) } };
  }
}

async function bxCommand(url, token, command, params) {
  var r;
  try {
    r = await bxFetch(url, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json', 'Authorization': 'Bearer ' + token },
      body: JSON.stringify({ command: command, params: params || {} })
    });
  } catch (e) {
    return { ok: false, error: BX_OFFLINE, code: 'OFFLINE' };
  }
  var body = await bxJson(r);
  if (body.ok) return body;
  var err = body.error || {};
  var text = (typeof err === 'string' ? err : err.message) || body.detail || bxStatusText(r.status);
  return Object.assign({}, body, { ok: false, code: err.code || 'HTTP_' + r.status, error: text });
}
