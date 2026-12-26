/**
 * Bastionary Admin — API Client
 * Fetch wrapper with JWT auth, error handling, and 401 redirect.
 */

const API_BASE = 'http://localhost:8400/api/v1';

const api = {
    /** Get stored JWT access token */
    getToken() {
        return sessionStorage.getItem('bastion_access_token');
    },

    /** Get stored refresh token */
    getRefreshToken() {
        return sessionStorage.getItem('bastion_refresh_token');
    },

    /** Store tokens after login */
    setTokens(access, refresh) {
        sessionStorage.setItem('bastion_access_token', access);
        sessionStorage.setItem('bastion_refresh_token', refresh);
    },

    /** Store user info */
    setUser(user) {
        sessionStorage.setItem('bastion_user', JSON.stringify(user));
    },

    /** Get stored user info */
    getUser() {
        try {
            return JSON.parse(sessionStorage.getItem('bastion_user'));
        } catch {
            return null;
        }
    },

    /** Clear all auth state */
    clearAuth() {
        sessionStorage.removeItem('bastion_access_token');
        sessionStorage.removeItem('bastion_refresh_token');
        sessionStorage.removeItem('bastion_user');
    },

    /** Redirect to login page */
    redirectToLogin() {
        api.clearAuth();
        const loc = window.location.pathname;
        if (!loc.endsWith('index.html') && !loc.endsWith('/admin/')) {
            window.location.href = 'index.html';
        }
    },

    /** Check if user is authenticated */
    isAuthenticated() {
        return !!api.getToken();
    },

    /** Require auth — call at top of every protected page */
    requireAuth() {
        if (!api.isAuthenticated()) {
            api.redirectToLogin();
            return false;
        }
        return true;
    },

    /**
     * Core fetch wrapper.
     * @param {string} path — e.g. '/users/' or '/auth/login'
     * @param {object} options — { method, body, params }
     * @returns {Promise<object>} — parsed JSON response
     */
    async request(path, options = {}) {
        const { method = 'GET', body, params } = options;

        let url = `${API_BASE}${path}`;
        if (params) {
            const sp = new URLSearchParams();
            for (const [k, v] of Object.entries(params)) {
                if (v !== null && v !== undefined && v !== '') sp.append(k, v);
            }
            const qs = sp.toString();
            if (qs) url += '?' + qs;
        }

        const headers = { 'Content-Type': 'application/json' };
        const token = api.getToken();
        if (token) headers['Authorization'] = `Bearer ${token}`;

        const fetchOpts = { method, headers };
        if (body && method !== 'GET') {
            fetchOpts.body = JSON.stringify(body);
        }

        let resp;
        try {
            resp = await fetch(url, fetchOpts);
        } catch (err) {
            throw new Error('Network error: Unable to reach Bastionary API. Is the server running on port 8400?');
        }

        if (resp.status === 401) {
            // Try token refresh before redirecting
            const refreshed = await api.tryRefresh();
            if (refreshed) {
                // Retry original request with new token
                headers['Authorization'] = `Bearer ${api.getToken()}`;
                fetchOpts.headers = headers;
                resp = await fetch(url, fetchOpts);
            } else {
                api.redirectToLogin();
                throw new Error('Session expired');
            }
        }

        const data = await resp.json();

        if (!resp.ok || data.ok === false) {
            const msg = data.error?.message || data.detail || `Request failed (${resp.status})`;
            throw new Error(msg);
        }

        return data;
    },

    /** Try to refresh the access token */
    async tryRefresh() {
        const refreshToken = api.getRefreshToken();
        if (!refreshToken) return false;
        try {
            const resp = await fetch(`${API_BASE}/auth/refresh`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ refresh_token: refreshToken }),
            });
            if (!resp.ok) return false;
            const data = await resp.json();
            if (data.ok && data.data) {
                api.setTokens(data.data.access_token, data.data.refresh_token);
                if (data.data.user) api.setUser(data.data.user);
                return true;
            }
            return false;
        } catch {
            return false;
        }
    },

    /**
     * Execute a Bastionary command via POST /execute.
     * Used for license, product, metrics, etc.
     */
    async execute(command, params = {}) {
        return api.request('/execute', {
            method: 'POST',
            body: { command, params },
        });
    },

    // ── Convenience methods ──────────────────────────────────────────────

    // Auth
    async login(email, password) {
        const data = await api.request('/auth/login', {
            method: 'POST',
            body: { email, password },
        });
        if (data.ok && data.data) {
            api.setTokens(data.data.access_token, data.data.refresh_token);
            if (data.data.user) api.setUser(data.data.user);
        }
        return data;
    },

    async logout() {
        try {
            await api.request('/auth/logout', { method: 'POST' });
        } catch { /* ignore */ }
        api.clearAuth();
    },

    // Users
    async listUsers(page = 1, perPage = 50) {
        return api.request('/users/', { params: { page, per_page: perPage } });
    },

    async searchUsers(query, page = 1) {
        return api.request('/users/search', { params: { q: query, page } });
    },

    async getUser(userId) {
        return api.request(`/users/${userId}`);
    },

    async createUser(email, username, password, displayName) {
        return api.request('/auth/register', {
            method: 'POST',
            body: { email, username, password, display_name: displayName || undefined },
        });
    },

    async deleteUser(userId) {
        return api.request(`/users/${userId}`, { method: 'DELETE' });
    },

    // Teams
    async listTeams(page = 1, perPage = 50) {
        return api.request('/teams/all', { params: { page, per_page: perPage } });
    },

    async getTeam(teamId) {
        return api.request(`/teams/${teamId}`);
    },

    async createTeam(name, slug, description) {
        return api.request('/teams/', {
            method: 'POST',
            body: { name, slug, description: description || undefined },
        });
    },

    async listTeamMembers(teamId, page = 1) {
        return api.request(`/teams/${teamId}/members`, { params: { page } });
    },

    // Apps
    async listApps() {
        return api.request('/apps');
    },

    async getApp(appId) {
        return api.request(`/apps/${appId}`);
    },

    async registerApp(name, slug, description) {
        return api.request('/apps', {
            method: 'POST',
            body: { name, slug, description: description || undefined },
        });
    },

    // Licenses (via command system)
    async listLicenses(params = {}) {
        return api.execute('LICENSE.LIST_ALL', params);
    },

    async createLicense(appSlug, tier, maxActivations, userId) {
        return api.execute('LICENSE.CREATE', {
            app_slug: appSlug,
            tier,
            max_activations: maxActivations,
            user_id: userId || undefined,
        });
    },

    async revokeLicense(licenseId) {
        return api.execute('LICENSE.REVOKE', { license_id: licenseId });
    },

    async getLicense(licenseId) {
        return api.execute('LICENSE.GET', { license_id: licenseId });
    },

    // Audit
    async listAudit(params = {}) {
        return api.request('/audit', { params });
    },

    // Metrics
    async getMetrics() {
        return api.execute('SYS.METRICS');
    },

    // System
    async getHealth() {
        return api.execute('SYS.HEALTH');
    },
};

// ── Toast notifications ──────────────────────────────────────────────────

function showToast(message, type = 'info') {
    let container = document.querySelector('.toast-container');
    if (!container) {
        container = document.createElement('div');
        container.className = 'toast-container';
        document.body.appendChild(container);
    }
    const toast = document.createElement('div');
    toast.className = `toast ${type}`;
    toast.textContent = message;
    container.appendChild(toast);
    setTimeout(() => {
        toast.style.opacity = '0';
        toast.style.transition = 'opacity 0.3s';
        setTimeout(() => toast.remove(), 300);
    }, 4000);
}

// ── Utility helpers ──────────────────────────────────────────────────────

function formatDate(dateStr) {
    if (!dateStr) return '—';
    const d = new Date(dateStr);
    return d.toLocaleDateString('en-US', {
        year: 'numeric', month: 'short', day: 'numeric',
        hour: '2-digit', minute: '2-digit',
    });
}

function shortId(id) {
    if (!id) return '—';
    id = String(id);
    return escapeHtml(id.length > 12 ? id.substring(0, 8) + '...' : id);
}

function escapeHtml(str) {
    if (!str) return '';
    const div = document.createElement('div');
    div.textContent = str;
    return div.innerHTML.replace(/"/g, '&quot;').replace(/'/g, '&#39;');
}

function renderPagination(container, page, total, perPage, onPageChange) {
    const totalPages = Math.ceil(total / perPage);
    if (totalPages <= 1) { container.innerHTML = ''; return; }

    let html = '';
    html += `<button ${page <= 1 ? 'disabled' : ''} data-page="${page - 1}">&laquo; Prev</button>`;

    const start = Math.max(1, page - 2);
    const end = Math.min(totalPages, page + 2);

    if (start > 1) html += `<button data-page="1">1</button>`;
    if (start > 2) html += `<span class="page-info">...</span>`;

    for (let i = start; i <= end; i++) {
        html += `<button data-page="${i}" class="${i === page ? 'active' : ''}">${i}</button>`;
    }

    if (end < totalPages - 1) html += `<span class="page-info">...</span>`;
    if (end < totalPages) html += `<button data-page="${totalPages}">${totalPages}</button>`;

    html += `<button ${page >= totalPages ? 'disabled' : ''} data-page="${page + 1}">Next &raquo;</button>`;

    container.innerHTML = html;
    container.querySelectorAll('button[data-page]').forEach(btn => {
        btn.addEventListener('click', () => {
            const p = parseInt(btn.dataset.page);
            if (p >= 1 && p <= totalPages) onPageChange(p);
        });
    });
}
