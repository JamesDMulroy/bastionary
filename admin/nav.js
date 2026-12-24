/**
 * Bastionary Admin — Sidebar Navigation Component
 * Injects sidebar + mobile toggle into each page.
 */

const NAV_ITEMS = [
    { section: 'Overview' },
    { label: 'Dashboard', href: 'dashboard.html', icon: '\u25A6' },
    { section: 'Management' },
    { label: 'Users', href: 'users.html', icon: '\u2B24' },
    { label: 'Teams', href: 'teams.html', icon: '\u25C6' },
    { label: 'Applications', href: 'apps.html', icon: '\u25A3' },
    { label: 'Licenses', href: 'licenses.html', icon: '\u26BF' },
    { section: 'System' },
    { label: 'Audit Log', href: 'audit.html', icon: '\u2630' },
];

function initNav() {
    if (!api.requireAuth()) return;

    const user = api.getUser();
    const currentPage = window.location.pathname.split('/').pop() || 'dashboard.html';

    // Build sidebar HTML
    let navLinks = '';
    for (const item of NAV_ITEMS) {
        if (item.section) {
            navLinks += `<div class="nav-section">${item.section}</div>`;
        } else {
            const active = currentPage === item.href ? ' active' : '';
            navLinks += `<a href="${item.href}" class="${active}"${active ? ' aria-current="page"' : ''}><span class="nav-icon">${item.icon}</span>${item.label}</a>`;
        }
    }

    const initials = user
        ? (user.display_name || user.username || user.email || '?').substring(0, 2).toUpperCase()
        : '??';
    const displayName = user ? (user.display_name || user.username || 'Admin') : 'Admin';
    const email = user ? (user.email || '') : '';

    const sidebarHtml = `
        <div class="sidebar-brand">
            <h1>Bastionary</h1>
            <div class="version">Admin Dashboard v0.2.0</div>
        </div>
        <nav class="sidebar-nav" aria-label="Administration">
            ${navLinks}
        </nav>
        <div class="sidebar-footer">
            <div class="sidebar-user" id="user-menu" title="Click to logout">
                <div class="avatar">${escapeHtml(initials)}</div>
                <div class="user-info">
                    <div class="user-name">${escapeHtml(displayName)}</div>
                    <div class="user-email">${escapeHtml(email)}</div>
                </div>
            </div>
        </div>
    `;

    // Inject sidebar
    const sidebar = document.querySelector('.sidebar');
    if (sidebar) {
        sidebar.innerHTML = sidebarHtml;
    }

    // Mobile toggle
    let toggle = document.querySelector('.mobile-toggle');
    if (!toggle) {
        toggle = document.createElement('button');
        toggle.className = 'mobile-toggle';
        toggle.innerHTML = '\u2630';
        document.body.prepend(toggle);
    }
    if (sidebar) {
        sidebar.id ||= 'admin-sidebar';
        toggle.type = 'button';
        toggle.setAttribute('aria-label', 'Administration navigation');
        toggle.setAttribute('aria-controls', sidebar.id);
        const mobile = window.matchMedia('(max-width: 768px)');
        function update(open) {
            const expanded = mobile.matches && open;
            sidebar.classList.toggle('open', expanded);
            sidebar.inert = mobile.matches && !expanded;
            toggle.setAttribute('aria-expanded', String(expanded));
        }
        update(false);
        mobile.addEventListener('change', () => {
            const hadFocus = sidebar.contains(document.activeElement);
            update(false);
            if (mobile.matches && hadFocus) toggle.focus();
        });
        toggle.addEventListener('click', () => update(!sidebar.classList.contains('open')));
        document.addEventListener('keydown', (event) => {
            if (event.key !== 'Escape' || !mobile.matches || !sidebar.classList.contains('open')) return;
            if (event.target !== toggle && !sidebar.contains(event.target)) return;
            event.preventDefault();
            update(false);
            toggle.focus();
        });
        sidebar.querySelectorAll('.sidebar-nav a').forEach(link => {
            link.addEventListener('click', () => {
                if (!mobile.matches) return;
                if (sidebar.contains(document.activeElement)) toggle.focus();
                update(false);
            });
        });
    }

    // Logout
    const userMenu = document.getElementById('user-menu');
    if (userMenu) {
        userMenu.addEventListener('click', async () => {
            if (confirm('Log out of the admin dashboard?')) {
                await api.logout();
                window.location.href = 'index.html';
            }
        });
    }
}

// Auto-init when DOM is ready
if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', initNav);
} else {
    initNav();
}
