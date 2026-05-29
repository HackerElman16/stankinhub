/* ==========================================================================
   StankinHub Global Client State Management
   ========================================================================== */

const Store = {
    // Reactive State Variables
    state: {
        currentUser: null,
        matches: [],
        savedMatches: [],
        notifications: [],
        exploreResults: [],
        loading: false,
        activeTab: 'profile'
    },

    // In-memory Listeners for state changes
    listeners: [],

    /**
     * Subscribe to state updates
     */
    subscribe(callback) {
        this.listeners.push(callback);
        // Return unsubscribe helper
        return () => {
            this.listeners = this.listeners.filter(l => l !== callback);
        };
    },

    /**
     * Update state elements and notify subscribers
     */
    setState(newState) {
        this.state = { ...this.state, ...newState };
        this.notify();
    },

    notify() {
        this.listeners.forEach(listener => listener(this.state));
    },

    /**
     * Actions to mutate global state elements asynchronously
     */
    async fetchCurrentUser() {
        this.setState({ loading: true });
        const { data, error } = await API.get('/auth/me');
        if (data) {
            this.setState({ currentUser: data });
            API.setUser(data);
        }
        this.setState({ loading: false });
        return { data, error };
    },

    async fetchMatches() {
        this.setState({ loading: true });
        const { data, error } = await API.get('/matches');
        if (data) {
            this.setState({ matches: data });
        }
        this.setState({ loading: false });
        return { data, error };
    },

    async fetchSavedMatches() {
        this.setState({ loading: true });
        const { data, error } = await API.get('/matches/saved');
        if (data) {
            this.setState({ savedMatches: data });
        }
        this.setState({ loading: false });
        return { data, error };
    },

    async fetchNotifications() {
        const { data } = await API.get('/notifications');
        if (data) {
            this.setState({ notifications: data });
        }
    }
};

// Initialize current user from local storage cache for immediate load
document.addEventListener('DOMContentLoaded', () => {
    const cachedUser = API.getUser();
    if (cachedUser) {
        Store.setState({ currentUser: cachedUser });
    }
});
