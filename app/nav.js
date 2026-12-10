/**
 * Bastionary shared nav — injected on all dashboard pages.
 * Replaces the existing nav links section with a dropdown-grouped nav.
 * Reads window.location.pathname to highlight the active link.
 */
(function () {
  const PATH = window.location.pathname;

  const PRIMARY = [
    { href: '/', label: 'Home' },
    { href: '/admin', label: 'Admin' },
    { href: '/users-ui', label: 'Users' },
    { href: '/teams', label: 'Teams' },
    { href: '/products', label: 'Products' },
    { href: '/audit', label: 'Audit' },
  ];

  // DEVELOP: sections with labels for grouping
  const DEVELOP = [
    { section: 'Apps & Auth' },
    { href: '/apps', label: 'App Registry' },
    { href: '/auth-methods', label: 'Auth Methods' },
    { href: '/flows', label: 'Auth Flows' },
    { href: '/sessions', label: 'Sessions' },
    { href: '/consent', label: 'Consent' },
    { href: '/tokens', label: 'Token Mgmt' },
    { href: '/dpop', label: 'DPoP Bindings' },
    { href: '/m2m', label: 'M2M Tokens' },
    { section: 'Platform' },
    { href: '/hooks', label: 'Auth Hooks' },
    { href: '/flags', label: 'Feature Flags' },
    { href: '/entitlements', label: 'Entitlements' },
    { href: '/risk', label: 'Risk Engine' },
    { href: '/threat', label: 'Threat Intel' },
    { href: '/onboarding', label: 'Onboarding' },
    { section: 'Delivery' },
    { href: '/mcp-clients', label: 'MCP Clients' },
    { href: '/agents', label: 'AI Agents' },
    { href: '/updates', label: 'App Updates' },
    { href: '/installs', label: 'Installs' },
    { href: '/channels', label: 'Channels' },
    { href: '/webhooks', label: 'Webhooks' },
    { href: '/api-keys', label: 'API Keys' },
    { href: '/security', label: 'Security' },
    { href: '/developers', label: 'API Docs' },
  ];

  const ENTERPRISE = [
    { section: 'Identity & Access' },
    { href: '/saml', label: 'SAML / SSO' },
    { href: '/sso-enforcement', label: 'SSO Enforcement' },
    { href: '/enterprise-connections', label: 'Connections' },
    { href: '/roles', label: 'Roles & Perms' },
    { href: '/fga', label: 'Fine-Grained Authz' },
    { href: '/jit', label: 'JIT Provisioning' },
    { href: '/policy', label: 'Policies' },
    { section: 'Licensing' },
    { href: '/licenses', label: 'Licenses' },
    { section: 'Compliance & Infra' },
    { href: '/domains', label: 'Domain Verification' },
    { href: '/gdpr', label: 'GDPR' },
    { href: '/certs', label: 'Certificates' },
    { href: '/keys', label: 'Signing Keys' },
    { href: '/network', label: 'Networks' },
    { href: '/services', label: 'Services' },
    { href: '/downloads', label: 'Downloads' },
    { href: '/system', label: 'System Admin' },
  ];

  function isActive(href) {
    return PATH === href || (href !== '/' && PATH.startsWith(href));
  }

  function linkHtml(item) {
    const active = isActive(item.href);
    const cls = active ? 'nav-link nav-link-active' : 'nav-link';
    return `<a href="${item.href}" class="${cls}">${item.label}</a>`;
  }

  const style = document.createElement('style');
  style.textContent = `
    .nav-link {
      color: rgba(255,255,255,0.65);
      font-size: 13px;
      font-weight: 500;
      text-decoration: none;
      transition: color .15s;
      white-space: nowrap;
    }
    .nav-link:hover { color: #fafafa; }
    .nav-link-active { color: #fafafa; font-weight: 700; }

    .nav-dropdown { position: relative; display: inline-flex; }
    .nav-dropdown-btn {
      color: rgba(255,255,255,0.65);
      font-size: 13px; font-weight: 500;
      background: none; border: none; cursor: pointer;
      display: flex; align-items: center; gap: 4px;
      padding: 0; transition: color .15s;
    }
    .nav-dropdown-btn:hover, .nav-dropdown-btn.active-group { color: #fafafa; }
    .nav-dropdown-btn svg { transition: transform .15s; }
    .nav-dropdown-btn.open svg { transform: rotate(180deg); }

    .nav-dropdown-menu {
      position: absolute; top: calc(100% + 10px); left: 50%;
      transform: translateX(-50%);
      background: rgba(15,15,25,0.97);
      backdrop-filter: blur(20px) saturate(160%);
      border: 1px solid rgba(255,255,255,0.1);
      border-radius: 12px;
      padding: 6px;
      min-width: 180px;
      max-height: 480px;
      overflow-y: auto;
      box-shadow: 0 20px 60px -10px rgba(0,0,0,0.8);
      display: none;
      z-index: 100;
      scrollbar-width: thin;
      scrollbar-color: rgba(168,85,247,0.3) transparent;
    }
    .nav-dropdown-menu::-webkit-scrollbar { width: 4px; }
    .nav-dropdown-menu::-webkit-scrollbar-thumb { background: rgba(168,85,247,0.3); border-radius: 2px; }
    .nav-dropdown-menu.open { display: block; }
    .nav-dropdown-menu a {
      display: block;
      padding: 7px 12px;
      border-radius: 7px;
      color: rgba(255,255,255,0.75);
      font-size: 13px;
      font-weight: 500;
      text-decoration: none;
      transition: all .12s;
      white-space: nowrap;
    }
    .nav-dropdown-menu a:hover { background: rgba(255,255,255,0.07); color: #fafafa; }
    .nav-dropdown-menu a.nav-link-active { color: #ddd6fe; font-weight: 700; }
    .nav-section-label {
      display: block;
      padding: 8px 12px 4px;
      font-size: 10px;
      font-weight: 700;
      text-transform: uppercase;
      letter-spacing: 0.08em;
      color: rgba(255,255,255,0.25);
      pointer-events: none;
    }
    .nav-section-divider {
      height: 1px;
      background: rgba(255,255,255,0.06);
      margin: 4px 8px;
    }
  `;
  document.head.appendChild(style);

  function makeDropdown(label, items) {
    const anyActive = items.filter(i => i.href).some(i => isActive(i.href));
    const id = 'nd-' + label.replace(/\W/g, '');
    let html = `
      <div class="nav-dropdown">
        <button class="nav-dropdown-btn${anyActive ? ' active-group' : ''}" data-menu="${id}">
          ${label}
          <svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5"><path d="M6 9l6 6 6-6"/></svg>
        </button>
        <div class="nav-dropdown-menu" id="${id}">`;

    let firstSection = true;
    for (const i of items) {
      if (i.section) {
        if (!firstSection) html += '<div class="nav-section-divider"></div>';
        html += `<span class="nav-section-label">${i.section}</span>`;
        firstSection = false;
      } else {
        html += `<a href="${i.href}" class="${isActive(i.href) ? 'nav-link-active' : ''}">${i.label}</a>`;
      }
    }

    html += `</div></div>`;
    return html;
  }

  function injectNav() {
    const navEl = document.querySelector('nav');
    if (!navEl) return;
    const linksDiv = navEl.querySelector('.hidden.md\\:flex');
    if (!linksDiv) return;

    linksDiv.innerHTML =
      PRIMARY.map(linkHtml).join('') +
      makeDropdown('Develop ▾', DEVELOP) +
      makeDropdown('Enterprise ▾', ENTERPRISE);

    navEl.querySelectorAll('[data-menu]').forEach(btn => {
      btn.addEventListener('click', (e) => {
        e.stopPropagation();
        const menu = document.getElementById(btn.dataset.menu);
        const isOpen = menu.classList.contains('open');
        navEl.querySelectorAll('.nav-dropdown-menu').forEach(m => m.classList.remove('open'));
        navEl.querySelectorAll('.nav-dropdown-btn').forEach(b => b.classList.remove('open'));
        if (!isOpen) {
          menu.classList.add('open');
          btn.classList.add('open');
        }
      });
    });

    document.addEventListener('click', () => {
      navEl.querySelectorAll('.nav-dropdown-menu').forEach(m => m.classList.remove('open'));
      navEl.querySelectorAll('.nav-dropdown-btn').forEach(b => b.classList.remove('open'));
    });
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', injectNav);
  } else {
    injectNav();
  }
})();
