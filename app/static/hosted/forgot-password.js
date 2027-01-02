    const API = '';
    function alertHTML(kind, text) { return `<div class="alert alert-${kind}">${text}</div>`; }
    function setBusy(btnId, textId, busy, label) {
      const b = document.getElementById(btnId); b.disabled = busy;
      document.getElementById(textId).innerHTML = busy ? '<span class="spinner"></span>' : label;
    }
    async function handleForgot(e) {
      e.preventDefault();
      const email = document.getElementById('fp-email').value;
      setBusy('fp-submit', 'fp-text', true, 'Send reset link');
      try {
        await bxFetch(`${API}/api/auth/forgot-password`, {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ email }),
        });
      } catch (err) { /* always show success to avoid email enumeration */ }
      document.getElementById('fp-msg').innerHTML = alertHTML('success', 'If that email exists, a reset link has been sent. Check your inbox.');
      setBusy('fp-submit', 'fp-text', false, 'Send reset link');
    }

    Actions.register({ handleForgot });
