/* ==========================================================================
   StankinHub Authentication Manager & Route Protection
   ========================================================================== */

const AuthManager = {
    /**
     * Checks if user has a token and redirects if trying to access auth-only pages.
     * Pages: /profile, /matches, /explore, /admin require authorization.
     * Pages: /login should redirect to /profile if user is already authenticated.
     */
    checkRouteProtection() {
        const path = window.location.pathname;
        const token = API.getToken();
        const user = API.getUser();

        const protectedRoutes = ['/profile', '/matches', '/explore', '/admin'];
        const isProtectedRoute = protectedRoutes.some(r => path.includes(r));

        if (isProtectedRoute && !token) {
            console.log(`Protected route: ${path} accessed. Redirecting to /login.`);
            window.location.href = '/login';
            return false;
        }

        if (path.includes('/login') && token) {
            console.log("Logged-in user trying to access /login. Redirecting to /profile.");
            
            // Check if group is missing, then redirect to registration
            if (user && !user.group_prefix) {
                window.location.href = '/register';
            } else {
                window.location.href = '/profile';
            }
            return false;
        }

        if (path.includes('/admin') && user && !user.is_admin) {
            console.warn("Non-admin user trying to access /admin. Redirecting to /profile.");
            window.location.href = '/profile';
            return false;
        }

        return true;
    },

    /**
     * Handles Telegram Login Widget callback verification
     */
    async handleTelegramLogin(tgUser) {
        console.log("Telegram auth callback received:", tgUser);
        
        // Show loading spinner or message in login UI
        const loginBtn = document.getElementById('telegram-login-placeholder');
        if (loginBtn) loginBtn.innerHTML = '<span class="shimmer">Проверка авторизации...</span>';

        const { data, error } = await API.post('/auth/telegram', tgUser);

        if (error) {
            console.error("Auth server error:", error);
            Utils.toast(error, 'error');
            if (loginBtn) loginBtn.innerHTML = '<p class="error-msg">Ошибка авторизации. Попробуйте еще раз.</p>';
            return;
        }

        // Save token and user details
        API.setToken(data.token);
        API.setUser(data.user);

        Utils.toast(`Добро пожаловать, ${data.user.first_name}!`, 'success');

        // Redirect based on whether they need to complete registration
        setTimeout(() => {
            if (data.is_new) {
                window.location.href = '/register';
            } else {
                window.location.href = '/profile';
            }
        }, 1000);
    }
};

// Auto-run route guards when script loads
document.addEventListener('DOMContentLoaded', () => {
    AuthManager.checkRouteProtection();
});
