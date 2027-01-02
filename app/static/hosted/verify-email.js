(async () => {
  // The link carries the token in the fragment (#token=...): browsers never send the
  // fragment to the server, so it stays out of access logs and Referer headers.
  // ?token= is still read for older links. Either way, strip it from the address bar.
  const token = new URLSearchParams(location.hash.slice(1)).get('token')
    || new URLSearchParams(location.search).get('token');
  if (token) history.replaceState(null, '', location.pathname);
  const title = document.getElementById('title');
  const body = document.getElementById('body');

  // Built with DOM nodes + textContent so a server message can never inject markup.
  const show = (icon, heading, text, cta, href) => {
    title.textContent = heading;
    const iconEl = document.createElement('div');
    iconEl.className = 'icon';
    iconEl.textContent = icon;
    const p = document.createElement('p');
    p.textContent = text;
    body.replaceChildren(iconEl, p);
    if (cta) {
      const a = document.createElement('a');
      a.className = 'btn';
      a.href = href;
      a.textContent = cta;
      body.appendChild(a);
    }
  };

  if (!token) {
    return show('⚠️', 'Invalid link', 'This verification link is missing a token. Please check your email and try again.', null, null);
  }

  try {
    const res = await bxFetch('/api/auth/verify-email', {
      method: 'POST',
      headers: {'Content-Type': 'application/json'},
      body: JSON.stringify({token})
    });
    const data = await bxJson(res);
    if (data.ok) {
      show('✅', 'Email verified!', 'Your account is now active. You can sign in.', 'Sign in →', '/login');
    } else {
      const msg = (data.error && data.error.message) ? data.error.message : 'Verification failed.';
      show('❌', 'Verification failed', msg + ' The link may have expired — try registering again.', 'Back to login', '/login');
    }
  } catch (e) {
    show('❌', 'Something went wrong', 'Could not reach the server. Please try again shortly.', 'Back to login', '/login');
  }
})();
