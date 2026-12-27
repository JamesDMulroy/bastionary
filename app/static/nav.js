/**
 * Bastionary shared nav — injected on all app pages.
 * Handles auth state: redirects unauthenticated users on protected pages,
 * injects full nav when logged in, minimal nav on public pages.
 * Reads window.location.pathname to highlight the active link.
 */
(function () {
  const PATH = window.location.pathname;

  // Pages accessible without a token
  const PUBLIC_PATHS = ['/', '/developers', '/status'];

  const PRIMARY = [
    { href: '/admin', label: 'Dashboard' },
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
    { href: '/trials', label: 'Trials' },
    { href: '/offline', label: 'Offline Activation' },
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
    .nav-logout-btn {
      color: rgba(255,255,255,0.45);
      font-size: 13px; font-weight: 500;
      background: none; border: none; cursor: pointer;
      padding: 0; transition: color .15s;
      white-space: nowrap;
    }
    .nav-logout-btn:hover { color: #fca5a5; }
  `;
  document.head.appendChild(style);

  async function doLogout() {
    const tok = sessionStorage.getItem('bastionary_token') || '';
    if (tok) {
      try {
        await fetch('/api/auth/logout', { method: 'POST', headers: { Authorization: 'Bearer ' + tok } });
      } catch(e) {}
    }
    localStorage.removeItem('bastionary_token');
    sessionStorage.removeItem('bastionary_token');
    window.location.href = '/login';
  }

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
    const tok = sessionStorage.getItem('bastionary_token');

    // Landing page: if logged in, go to dashboard
    if (PATH === '/') {
      if (tok) window.location.href = '/admin';
      return; // public landing — don't touch its nav
    }

    // Protected page: redirect to login if no token
    if (!tok && !PUBLIC_PATHS.includes(PATH)) {
      window.location.href = '/login?next=' + encodeURIComponent(PATH);
      return;
    }

    const navEl = document.querySelector('nav');
    if (!navEl) return;
    const linksDiv = navEl.querySelector('.hidden.md\\:flex');
    if (!linksDiv) return;

    if (tok) {
      // Logged-in: inject full app nav
      linksDiv.innerHTML =
        PRIMARY.map(linkHtml).join('') +
        makeDropdown('Develop ▾', DEVELOP) +
        makeDropdown('Enterprise ▾', ENTERPRISE) +
        `<button type="button" class="nav-logout-btn">Sign out</button>`;
      linksDiv.querySelector('.nav-logout-btn').addEventListener('click', () => {
        const t = sessionStorage.getItem('bastionary_token') || '';
        if (t) {
          fetch('/api/auth/logout', { method: 'POST', headers: { Authorization: 'Bearer ' + t } }).catch(() => {});
        }
        localStorage.removeItem('bastionary_token');
        sessionStorage.removeItem('bastionary_token');
        window.location.href = '/login';
      });

      // Remove any login-link buttons from the right side of the nav
      const rightDiv = linksDiv.nextElementSibling;
      if (rightDiv && rightDiv.querySelector('a[href="/login"]')) {
        rightDiv.innerHTML = '';
      }
    } else {
      // Not logged in (public path): minimal nav
      linksDiv.innerHTML =
        `<a href="/developers" class="nav-link${PATH === '/developers' ? ' nav-link-active' : ''}">Developers</a>` +
        `<a href="/status" class="nav-link${PATH === '/status' ? ' nav-link-active' : ''}">Status</a>`;
    }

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
(function () {
  function injectA11yStyles() {
    if (document.getElementById("bastion-a11y")) return;

    var style = document.createElement("style");
    style.id = "bastion-a11y";
    style.textContent = [
      ".skip-link{position:absolute;left:8px;top:8px;z-index:10000;padding:8px 12px;background:#111827;color:#fff;border-radius:4px;transform:translateY(-150%);transition:transform .15s ease;}",
      ".skip-link:focus{transform:translateY(0);}",
      "input:focus-visible,button:focus-visible,select:focus-visible,textarea:focus-visible,a:focus-visible,[tabindex]:focus-visible,.input:focus-visible{outline:2px solid #a855f7 !important;outline-offset:2px !important;border-radius:4px;}",
      ".empty-state,.tuple-ns,.nav-section-label{color:rgba(255,255,255,0.62) !important;}"
    ].join("\n");
    document.head.appendChild(style);
  }

  function uniqueId(prefix) {
    var id;

    do {
      id = prefix + "-" + Math.random().toString(36).slice(2, 10);
    } while (document.getElementById(id));

    return id;
  }

  function syncDropdownAria() {
    var buttons = document.querySelectorAll(".nav-dropdown-btn");

    buttons.forEach(function (button) {
      var menu = null;
      var menuKey = button.getAttribute("data-menu");

      button.setAttribute("aria-haspopup", "true");

      if (menuKey) {
        menu = document.querySelector('[data-menu-panel="' + menuKey + '"], [data-menu="' + menuKey + '"].nav-dropdown-menu, #' + menuKey);
      }

      if (!menu) {
        menu = button.nextElementSibling;
      }

      button.setAttribute("aria-expanded", menu && menu.classList.contains("open") ? "true" : "false");
    });
  }

  function associateFieldLabels() {
    document.querySelectorAll(".field").forEach(function (field) {
      var label = field.querySelector("label");
      var controls = field.querySelectorAll("input, select, textarea");

      if (!label || controls.length !== 1) return;

      var control = controls[0];
      if (!control.id) {
        control.id = uniqueId("field");
      }
      label.htmlFor = control.id;
    });
  }

  function enhanceClickControls() {
    document.querySelectorAll("[onclick]").forEach(function (element) {
      var tagName = element.tagName.toLowerCase();

      if (tagName === "button" || tagName === "a" || tagName === "input") return;

      if (!element.getAttribute("role")) {
        element.setAttribute("role", "button");
      }
      if (!element.hasAttribute("tabindex")) {
        element.setAttribute("tabindex", "0");
      }
      if (element.dataset.a11yKeydown === "true") return;

      element.dataset.a11yKeydown = "true";
      element.addEventListener("keydown", function (event) {
        if (event.key !== "Enter" && event.key !== " ") return;

        event.preventDefault();
        element.click();
      });
    });
  }

  function findMainTarget() {
    var nav = document.querySelector("nav");
    var header = nav && nav.closest("header");
    var cand = (header && header.nextElementSibling) || (nav && nav.nextElementSibling) || null;
    // Only treat a real block container as the main region — never a heading,
    // inline node, or a single nested .panel fragment. If there's no clean
    // wrapper (legacy <header><nav></header> pages), skip the landmark entirely
    // rather than mislabel a partial region.
    if (cand && /^(DIV|SECTION|MAIN|ARTICLE)$/.test(cand.tagName) && !cand.matches(".panel")) {
      return cand;
    }
    return null;
  }

  function ensureMainLandmark() {
    var target;
    var skipLink;

    if (!document.querySelector("main")) {
      target = document.getElementById("main") || findMainTarget();
      if (target) {
        target.setAttribute("role", "main");
        target.id = "main";
      }
    }

    if (!document.getElementById("main")) return;

    skipLink = document.querySelector('a[href="#main"].skip-link');
    if (skipLink) return;

    skipLink = document.createElement("a");
    skipLink.className = "skip-link";
    skipLink.href = "#main";
    skipLink.textContent = "Skip to main content";
    document.body.insertBefore(skipLink, document.body.firstChild);
  }

  function enhanceA11y() {
    if (!document.head || !document.body) return;

    injectA11yStyles();
    syncDropdownAria();
    associateFieldLabels();
    enhanceClickControls();
    ensureMainLandmark();
  }

  function scheduleEnhanceA11y() {
    window.setTimeout(enhanceA11y, 0);
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", scheduleEnhanceA11y);
  } else {
    scheduleEnhanceA11y();
  }

  document.addEventListener("click", function () {
    window.setTimeout(syncDropdownAria, 0);
  });

  window.enhanceA11y = window.enhanceA11y || enhanceA11y;
})();
(function () {
  var dialogOpeners = new WeakMap();
  var dialogStack = [];
  var dialogClassObserver = null;
  var dialogKeydownBound = false;
  var dialogSelector = ".modal-bg, .detail-panel, [data-dialog]";
  var focusableDialogSelector = [
    "input",
    "button",
    "select",
    "textarea",
    "a[href]",
    "[tabindex]:not([tabindex='-1'])"
  ].join(",");

  function syncDropdownAriaA11yFix() {
    document.querySelectorAll(".nav-dropdown-btn").forEach(function (button) {
      var menu = button.dataset && button.dataset.menu ? document.getElementById(button.dataset.menu) : null;
      var expanded = !!(menu && menu.classList.contains("open"));
      button.setAttribute("aria-expanded", expanded ? "true" : "false");
      if (menu) menu.setAttribute("aria-hidden", expanded ? "false" : "true");
    });
  }

  function enhanceClickControlsA11yFix(root) {
    var scope = root && root.querySelectorAll ? root : document;
    var selector = '[onclick], [role="button"], .cell-edit, .chip, .tag, .pill';
    var controls = Array.prototype.slice.call(scope.querySelectorAll(selector));

    if (scope.nodeType === 1 && scope.matches && scope.matches(selector)) controls.push(scope);

    controls.forEach(function (element) {
      var tag = element.tagName && element.tagName.toLowerCase();
      var hasClickHandler = element.hasAttribute("onclick") || typeof element.onclick === "function";
      if (tag === "button" || tag === "a" || tag === "input" || tag === "select") return;
      if (!hasClickHandler && element.getAttribute("role") !== "button") return;

      if (!element.hasAttribute("role")) element.setAttribute("role", "button");
      if (!element.hasAttribute("tabindex")) element.setAttribute("tabindex", "0");
      if (element.dataset.a11yKeydownBound === "true") return;

      element.dataset.a11yKeydownBound = "true";
      element.addEventListener("keydown", function (event) {
        if (event.key !== "Enter" && event.key !== " ") return;
        event.preventDefault();
        element.click();
      });
    });
  }

  function associateFieldLabelsA11yFix(root) {
    var scope = root && root.querySelectorAll ? root : document;
    scope.querySelectorAll("input, select, textarea").forEach(function (field, index) {
      if (field.id || field.getAttribute("aria-label") || field.getAttribute("aria-labelledby")) return;

      var labelText = "";
      var previous = field.previousElementSibling;
      if (previous && previous.textContent) labelText = previous.textContent.trim();
      if (!labelText && field.placeholder) labelText = field.placeholder.trim();
      if (!labelText) return;

      field.setAttribute("aria-label", labelText);
      if (!field.id) field.id = "field-" + Date.now().toString(36) + "-" + index;
    });
  }

  function hideDecorativeAdminBackgroundsA11yFix() {
    document.querySelectorAll(".aurora, .grid-bg").forEach(function (element) {
      if (!element.hasAttribute("aria-hidden")) element.setAttribute("aria-hidden", "true");
    });
  }

  function bindDropdownButtonsA11yFix() {
    document.querySelectorAll(".nav-dropdown-btn").forEach(function (button) {
      if (button.dataset.a11yDropdownSyncBound === "true") return;
      button.dataset.a11yDropdownSyncBound = "true";
      button.addEventListener("click", function () {
        window.setTimeout(syncDropdownAriaA11yFix, 0);
      });
    });
  }

  function getDialogBoxA11yFix(root) {
    if (!root) return null;
    if (root.classList && root.classList.contains("modal-bg")) {
      return root.querySelector(".modal") || root;
    }
    return root;
  }

  function getScopedDialogRootsA11yFix(root) {
    var scope = root && root.querySelectorAll ? root : document;
    var roots = Array.prototype.slice.call(scope.querySelectorAll(dialogSelector));

    if (scope.nodeType === 1 && scope.matches && scope.matches(dialogSelector)) {
      roots.push(scope);
    }

    return roots;
  }

  function isVisibleA11yFix(element) {
    var style;

    if (!element || !element.ownerDocument || !element.ownerDocument.documentElement.contains(element)) return false;
    if (element.hidden || element.getAttribute("aria-hidden") === "true") return false;

    style = window.getComputedStyle ? window.getComputedStyle(element) : null;
    if (style && (style.display === "none" || style.visibility === "hidden")) return false;

    return !!(element.offsetWidth || element.offsetHeight || (element.getClientRects && element.getClientRects().length));
  }

  function isFocusableA11yFix(element) {
    var tag;
    var tabindex;

    if (!element || !isVisibleA11yFix(element)) return false;
    if (element.disabled || element.getAttribute("aria-disabled") === "true") return false;

    tag = element.tagName ? element.tagName.toLowerCase() : "";
    tabindex = element.getAttribute("tabindex");

    if (tabindex !== null && parseInt(tabindex, 10) < 0) return false;
    if (tag === "a") return !!element.getAttribute("href");
    if (/^(input|button|select|textarea)$/.test(tag)) return true;
    return tabindex !== null;
  }

  function getFocusableInDialogA11yFix(box) {
    if (!box || !box.querySelectorAll) return [];

    return Array.prototype.slice.call(box.querySelectorAll(focusableDialogSelector)).filter(isFocusableA11yFix);
  }

  function getTopOpenDialogRootA11yFix() {
    var index;
    var root;

    for (index = dialogStack.length - 1; index >= 0; index -= 1) {
      root = dialogStack[index];
      if (root && root.dataset && root.dataset.dialogOpen === "1" && root.classList.contains("open")) {
        return root;
      }
      dialogStack.splice(index, 1);
    }

    return null;
  }

  function focusDialogA11yFix(root) {
    var box = getDialogBoxA11yFix(root);
    var focusables = getFocusableInDialogA11yFix(box);
    var target = focusables[0] || box;

    if (!target || !target.focus) return;
    if (!focusables.length && !target.hasAttribute("tabindex")) {
      target.setAttribute("tabindex", "-1");
    }
    target.focus({ preventScroll: true });
  }

  function handleDialogOpenStateA11yFix(root) {
    var opener;
    var wasOpen;
    var isOpen;

    if (!root || !root.dataset || !root.classList) return;

    wasOpen = root.dataset.dialogOpen === "1";
    isOpen = root.classList.contains("open");

    if (isOpen && !wasOpen) {
      opener = document.activeElement && document.activeElement !== document.body ? document.activeElement : null;
      if (opener) dialogOpeners.set(root, opener);
      root.dataset.dialogOpen = "1";
      dialogStack = dialogStack.filter(function (item) { return item !== root; });
      dialogStack.push(root);
      window.setTimeout(function () {
        if (root.classList.contains("open")) focusDialogA11yFix(root);
      }, 0);
      return;
    }

    if (!isOpen && wasOpen) {
      opener = dialogOpeners.get(root);
      delete root.dataset.dialogOpen;
      dialogStack = dialogStack.filter(function (item) { return item !== root; });

      window.setTimeout(function () {
        var active = document.activeElement;
        var fallback;

        if (opener && document.documentElement.contains(opener) && isFocusableA11yFix(opener)) {
          opener.focus({ preventScroll: true });
          return;
        }

        if (!active || active === document.body || root.contains(active)) {
          fallback = document.querySelector("main, [role='main']") || document.querySelector("h1") || document.body;
          if (fallback && fallback.focus) {
            if (!isFocusableA11yFix(fallback) && !fallback.hasAttribute("tabindex")) {
              fallback.setAttribute("tabindex", "-1");
            }
            fallback.focus({ preventScroll: true });
          }
        }
      }, 0);
    }
  }

  function installDialogClassObserverA11yFix() {
    if (dialogClassObserver) return;

    dialogClassObserver = new MutationObserver(function (mutations) {
      mutations.forEach(function (mutation) {
        if (mutation.type === "attributes" && mutation.attributeName === "class") {
          handleDialogOpenStateA11yFix(mutation.target);
        }
      });
    });
  }

  function observeDialogRootA11yFix(root) {
    if (!root || !root.dataset) return;

    installDialogClassObserverA11yFix();
    if (root.dataset.dialogClassObserverBound !== "true") {
      root.dataset.dialogClassObserverBound = "true";
      dialogClassObserver.observe(root, { attributes: true, attributeFilter: ["class"] });
    }
    handleDialogOpenStateA11yFix(root);
  }

  function closeOpenDialogA11yFix(root) {
    var box = getDialogBoxA11yFix(root);
    var closeControl = box && box.querySelector(
      "[data-close-modal], #dp-close, button[aria-label='Close'], button[aria-label='close']"
    );

    if (closeControl && closeControl.click) {
      closeControl.click();
      return;
    }

    if (root && root.classList) root.classList.remove("open");
  }

  function bindDialogKeydownA11yFix() {
    if (dialogKeydownBound) return;

    dialogKeydownBound = true;
    document.addEventListener("keydown", function (event) {
      var root = getTopOpenDialogRootA11yFix();
      var box;
      var focusables;
      var first;
      var last;
      var active;

      if (!root) return;

      if (event.key === "Escape") {
        event.preventDefault();
        closeOpenDialogA11yFix(root);
        return;
      }

      if (event.key !== "Tab") return;

      box = getDialogBoxA11yFix(root);
      if (!box) return;

      focusables = getFocusableInDialogA11yFix(box);
      if (!focusables.length) {
        event.preventDefault();
        focusDialogA11yFix(root);
        return;
      }

      first = focusables[0];
      last = focusables[focusables.length - 1];
      active = document.activeElement;

      if (event.shiftKey && (active === first || !box.contains(active))) {
        event.preventDefault();
        last.focus({ preventScroll: true });
      } else if (!event.shiftKey && active === last) {
        event.preventDefault();
        first.focus({ preventScroll: true });
      } else if (!box.contains(active)) {
        event.preventDefault();
        first.focus({ preventScroll: true });
      }
    });
  }

  function closeButtonNeedsLabelA11yFix(button) {
    var text;

    if (!button || button.getAttribute("aria-label") || button.getAttribute("aria-labelledby")) return false;

    text = (button.textContent || "").trim();
    return text === "" || text === "\u00d7" || text === "\u2715";
  }

  function enhanceDialogCloseControlsA11yFix(box) {
    if (!box || !box.querySelectorAll) return;

    box.querySelectorAll("[data-close-modal], #dp-close, button").forEach(function (button) {
      var text = (button.textContent || "").trim();
      var isGlyphButton = button.tagName && button.tagName.toLowerCase() === "button" && (text === "\u00d7" || text === "\u2715");

      if (!button.matches("[data-close-modal], #dp-close") && !isGlyphButton) return;
      if (closeButtonNeedsLabelA11yFix(button)) button.setAttribute("aria-label", "Close");
    });
  }

  function labelDialogBoxA11yFix(box) {
    var heading;

    if (!box) return;

    heading = box.querySelector("h1, h2, h3, .h-lg, .h-md, .panel-title");
    if (heading) {
      if (!heading.id) heading.id = "dialog-title-" + Date.now().toString(36) + "-" + Math.random().toString(36).slice(2, 8);
      box.setAttribute("aria-labelledby", heading.id);
      if (box.getAttribute("aria-label") === "Dialog") box.removeAttribute("aria-label");
    } else if (!box.getAttribute("aria-label") && !box.getAttribute("aria-labelledby")) {
      box.setAttribute("aria-label", "Dialog");
    }
  }

  function enhanceDialogsA11y(root) {
    getScopedDialogRootsA11yFix(root).forEach(function (dialogRoot) {
      var box = getDialogBoxA11yFix(dialogRoot);

      if (!dialogRoot || !box) return;

      dialogRoot.dataset.dialogRoot = "1";
      observeDialogRootA11yFix(dialogRoot);

      if (dialogRoot.dataset.dialogA11yReady === "true") return;
      dialogRoot.dataset.dialogA11yReady = "true";

      // A dialog box must be role=dialog. Force it even if the click-control
      // enhancer (or a backdrop onclick) previously set role=button — a dialog is
      // not a button, and the guarded-set left some overlays announced wrong (NXT-31).
      box.setAttribute("role", "dialog");
      box.setAttribute("aria-modal", "true");
      labelDialogBoxA11yFix(box);
      enhanceDialogCloseControlsA11yFix(box);
    });

    bindDialogKeydownA11yFix();
  }

  function markHeadingsA11yFix(root) {
    const scope = root && root.querySelectorAll ? root : document;
    scope.querySelectorAll(".h-lg, .panel-title").forEach((el) => {
      if (!el || el.hasAttribute("role")) return;
      el.setAttribute("role", "heading");
      el.setAttribute("aria-level", "2");
    });
  }

  function markLiveRegionsA11yFix(root) {
    const scope = root && root.querySelectorAll ? root : document;
    scope.querySelectorAll(".alert-err").forEach((el) => {
      if (!el || el.hasAttribute("role")) return;
      el.setAttribute("role", "alert");
    });
    scope.querySelectorAll(".alert, .notice, .result").forEach((el) => {
      if (!el || el.hasAttribute("role") || el.hasAttribute("aria-live")) return;
      el.setAttribute("role", "status");
      el.setAttribute("aria-live", "polite");
    });
  }

  function runA11yFixes(root) {
    syncDropdownAriaA11yFix();
    enhanceClickControlsA11yFix(root);
    markHeadingsA11yFix(root);
    markLiveRegionsA11yFix(root);
    associateFieldLabelsA11yFix(root);
    hideDecorativeAdminBackgroundsA11yFix();
    bindDropdownButtonsA11yFix();
    enhanceDialogsA11y(root);
  }

  function observeDynamicA11yFixes() {
    if (!document.body || document.body.dataset.a11yMutationObserverBound === "true") return;

    var timer = null;
    document.body.dataset.a11yMutationObserverBound = "true";
    new MutationObserver(function (mutations) {
      var addedRoot = null;
      var hasAddedNodes = mutations.some(function (mutation) {
        if (!mutation.addedNodes || !mutation.addedNodes.length) return false;
        addedRoot = mutation.target;
        return true;
      });

      if (!hasAddedNodes) return;
      window.clearTimeout(timer);
      timer = window.setTimeout(function () {
        // Run the full idempotent fixer set on newly-added content so
        // dynamically-rendered headings, live regions, labels, and click
        // controls all get marked (not just the init pass).
        runA11yFixes(addedRoot || document);
      }, 50);
    }).observe(document.body, { childList: true, subtree: true });
  }

  function initA11yFixes() {
    runA11yFixes(document);
    window.setTimeout(function () {
      runA11yFixes(document);
    }, 0);
    window.setTimeout(function () {
      runA11yFixes(document);
    }, 100);
    observeDynamicA11yFixes();
    document.addEventListener("click", function () {
      window.setTimeout(syncDropdownAriaA11yFix, 0);
    });
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", initA11yFixes);
  } else {
    initA11yFixes();
  }
})();
