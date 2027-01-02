    const API = '';
    function escT(s) { return String(s == null ? '' : s).replace(/[&<>"']/g, c => '&#' + c.charCodeAt(0) + ';'); } function alertHTML(kind, text) { return `<div class="alert alert-${kind}">${text}</div>`; }
    function setBusy(btnId, textId, busy, label) {
      const b = document.getElementById(btnId); b.disabled = busy;
      document.getElementById(textId).innerHTML = busy ? '<span class="spinner"></span>' : label;
    }

    // The link carries the token in the fragment (#token=...): browsers never send the
    // fragment to the server, so it stays out of access logs and Referer headers.
    // ?token= is still read for older links. Either way, strip it from the address bar.
    const RESET_TOKEN = new URLSearchParams(location.hash.slice(1)).get('token')
      || new URLSearchParams(location.search).get('token') || '';
    if (RESET_TOKEN) history.replaceState(null, '', location.pathname);
    if (!RESET_TOKEN) {
      document.getElementById('rp-msg').innerHTML = alertHTML('error', 'Missing reset token. Use the link from your email, or <a class="underline" href="/forgot-password">request a new one</a>.');
      document.getElementById('rp-submit').disabled = true;
    }

    async function handleReset(e) {
      e.preventDefault();
      const pw = document.getElementById('rp-password').value;
      const confirm = document.getElementById('rp-confirm').value;
      if (pw !== confirm) {
        document.getElementById('rp-msg').innerHTML = alertHTML('error', 'Passwords do not match.');
        return;
      }
      setBusy('rp-submit', 'rp-text', true, 'Update password');
      try {
        const resp = await bxFetch(`${API}/api/auth/reset-password`, {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ token: RESET_TOKEN, new_password: pw }),
        });
        if (resp.ok) {
          document.getElementById('rp-msg').innerHTML = alertHTML('success', 'Password updated. <a class="underline" href="/login">Sign in &rarr;</a>');
          document.getElementById('rp-submit').disabled = true;
        } else {
          let j = null;
          try { j = await bxJson(resp); } catch (parseErr) { j = null; }
          document.getElementById('rp-msg').innerHTML = alertHTML('error', (j && escT(typeof (j.detail || j.error) === 'string' ? (j.detail || j.error) : '')) || 'Reset failed - the link may have expired. <a class="underline" href="/forgot-password">Request a new one</a>.');
        }
      } catch (err) {
        document.getElementById('rp-msg').innerHTML = alertHTML('error', `Network error: ${String(err.message).replace(/[&<>"']/g, c => '&#' + c.charCodeAt(0) + ';')}`);
      } finally {
        setBusy('rp-submit', 'rp-text', false, 'Update password');
      }
    }

    Actions.register({ handleReset });
    
