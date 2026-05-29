/* ==========================================================================
   StankinHub Visual and Formatting Utilities
   ========================================================================== */

const Utils = {
    /**
     * Display a modern Notion-style Toast notification
     */
    toast(message, type = 'success') {
        let container = document.querySelector('.toast-container');
        if (!container) {
            container = document.createElement('div');
            container.className = 'toast-container';
            document.body.appendChild(container);
        }

        const toast = document.createElement('div');
        toast.className = `toast toast-${type}`;
        
        // Add minimal SVG status icons
        const icon = type === 'success' 
            ? '<svg width="18" height="18" viewBox="0 0 20 20" fill="currentColor"><path fill-rule="evenodd" d="M10 18a8 8 0 100-16 8 8 0 000 16zm3.707-9.293a1 1 0 00-1.414-1.414L9 10.586 7.707 9.293a1 1 0 00-1.414 1.414l2 2a1 1 0 001.414 0l4-4z" clip-rule="evenodd"/></svg>'
            : '<svg width="18" height="18" viewBox="0 0 20 20" fill="currentColor"><path fill-rule="evenodd" d="M18 10a8 8 0 11-16 0 8 8 0 0116 0zm-7 4a1 1 0 11-2 0 1 1 0 012 0zm-1-9a1 1 0 00-1 1v4a1 1 0 102 0V6a1 1 0 00-1-1z" clip-rule="evenodd"/></svg>';

        toast.innerHTML = `${icon} <span>${message}</span>`;
        container.appendChild(toast);

        // Slide out and remove
        setTimeout(() => {
            toast.style.animation = 'toast-out 300ms ease forwards';
            setTimeout(() => toast.remove(), 300);
        }, 3000);
    },

    /**
     * Resolve color hex code based on Stankin group prefix
     * Group: e.g. ИДБ-23-07 -> direction letter is 'И'
     */
    getDirectionColor(groupStr) {
        if (!groupStr || typeof groupStr !== 'string') return '#6b7280';
        const letter = groupStr.trim().toUpperCase()[0];
        
        const colors = {
            'И': '#4149f2', // IT (Blue)
            'М': '#dc2626', // Machine (Red)
            'А': '#0891b2', // Auto (Sky Blue)
            'К': '#7c3aed', // Computers (Purple)
            'Э': '#059669'  // Econ (Green)
        };

        return colors[letter] || '#6b7280';
    },

    /**
     * Resolve direction name in Russian
     */
    getDirectionName(groupStr) {
        if (!groupStr || typeof groupStr !== 'string') return 'Другое';
        const letter = groupStr.trim().toUpperCase()[0];
        
        const names = {
            'И': 'Информационные технологии',
            'М': 'Машиностроение',
            'А': 'Автоматизация',
            'К': 'Компьютерные системы',
            'Э': 'Экономика'
        };

        return names[letter] || 'Другое направление';
    },

    /**
     * Generates initials for initial avatar: e.g. "Алексей Иванов" -> "АИ"
     */
    getInitials(firstName, lastName) {
        const f = firstName ? firstName.trim()[0].toUpperCase() : '';
        const l = lastName ? lastName.trim()[0].toUpperCase() : '';
        return `${f}${l}`;
    },

    /**
     * Create initial HTML Avatar node with background resolved from group prefix
     */
    createAvatarHTML(firstName, lastName, groupStr, sizeClass = '') {
        const color = this.getDirectionColor(groupStr);
        const initials = this.getInitials(firstName, lastName);
        return `
            <div class="avatar ${sizeClass}" style="--direction-color: ${color}">
                ${initials}
            </div>
        `;
    },

    /**
     * Initialize Scroll Reveal Observer for slick fading transitions
     */
    initScrollReveal() {
        const observer = new IntersectionObserver((entries) => {
            entries.forEach(entry => {
                if (entry.isIntersecting) {
                    entry.target.classList.add('active');
                }
            });
        }, { threshold: 0.15 });

        document.querySelectorAll('.reveal').forEach(el => observer.observe(el));
    },

    /**
     * Simple Date formatter: e.g. "2026-05-29 10:00:00" -> "29 мая 2026"
     */
    formatDate(dateStr) {
        if (!dateStr) return '';
        try {
            const date = new Date(dateStr);
            return date.toLocaleDateString('ru-RU', {
                day: 'numeric',
                month: 'long',
                year: 'numeric'
            });
        } catch (e) {
            return dateStr;
        }
    }
};

// Auto run reveal animations
document.addEventListener('DOMContentLoaded', () => {
    Utils.initScrollReveal();
});
