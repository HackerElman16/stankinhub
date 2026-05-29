/* ==========================================================================
   StankinHub HTTP Client Wrapper & Local Token Storage
   ========================================================================== */

const API_BASE = '/api';

const API = {
    /**
     * Set JWT Access Token in localStorage
     */
    setToken(token) {
        localStorage.setItem('sh_token', token);
    },

    /**
     * Get JWT Access Token from localStorage
     */
    getToken() {
        return localStorage.getItem('sh_token');
    },

    /**
     * Clear active session credentials
     */
    logout() {
        localStorage.removeItem('sh_token');
        localStorage.removeItem('sh_user');
        window.location.href = '/login';
    },

    /**
     * Save logged-in user profile dictionary
     */
    setUser(user) {
        localStorage.setItem('sh_user', JSON.stringify(user));
    },

    /**
     * Fetch saved user from cache
     */
    getUser() {
        const u = localStorage.getItem('sh_user');
        return u ? JSON.parse(u) : null;
    },

    /**
     * Unified HTTP Request client with try/catch wrapping and token injection
     */
    async request(endpoint, options = {}) {
        const url = `${API_BASE}${endpoint}`;
        
        // Setup defaults
        options.headers = options.headers || {};
        options.headers['Content-Type'] = 'application/json';

        const token = this.getToken();
        if (token) {
            options.headers['Authorization'] = `Bearer ${token}`;
        }

        try {
            const response = await fetch(url, options);

            // Handle unauthorized redirects
            if (response.status === 401) {
                console.warn("API request returned 401. Session expired, logging out...");
                // Avoid infinite redirect loops if we are already on login page
                if (!window.location.pathname.includes('/login')) {
                    this.logout();
                }
                return { error: 'Сессия истекла. Войдите заново.' };
            }

            // Return response payload
            const data = await response.json();
            
            if (!response.ok) {
                return { error: data.error || `HTTP Ошибка: ${response.status}` };
            }

            return { data };
        } catch (error) {
            console.error(`API Fetch Failure [${endpoint}]:`, error);
            return { error: 'Не удалось подключиться к серверу. Проверьте соединение с интернетом.' };
        }
    },

    /**
     * GET request helper
     */
    async get(endpoint) {
        return this.request(endpoint, { method: 'GET' });
    },

    /**
     * POST request helper
     */
    async post(endpoint, payload) {
        return this.request(endpoint, {
            method: 'POST',
            body: JSON.stringify(payload)
        });
    }
};
