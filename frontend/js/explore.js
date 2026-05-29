/* ==========================================================================
   StankinHub Students Directory & Search
   ========================================================================== */

document.addEventListener('DOMContentLoaded', () => {
    // Current filter configurations
    const filters = {
        query: '',
        direction: '',
        skill: ''
    };

    // DOM cache
    const searchInput = document.getElementById('explore-search-input');
    const directionButtons = document.querySelectorAll('.filter-dir-btn');
    const skillSelect = document.getElementById('explore-skill-select');
    const gridHolder = document.getElementById('explore-grid-holder');

    // Run first empty search
    fetchDirectory();

    // 1. Debounce implementation for input searches (prevents flooding backend API on typing)
    let debounceTimer;
    if (searchInput) {
        searchInput.addEventListener('input', () => {
            clearTimeout(debounceTimer);
            filters.query = searchInput.value.trim();
            debounceTimer = setTimeout(() => {
                fetchDirectory();
            }, 300);
        });
    }

    // 2. Department Direction filters triggers
    directionButtons.forEach(btn => {
        btn.addEventListener('click', () => {
            // Remove active classes
            directionButtons.forEach(b => b.classList.remove('btn-primary'));
            directionButtons.forEach(b => b.classList.add('btn-secondary'));

            const dir = btn.dataset.dir;
            if (filters.direction === dir) {
                // Toggle off
                filters.direction = '';
            } else {
                // Toggle on
                filters.direction = dir;
                btn.classList.remove('btn-secondary');
                btn.classList.add('btn-primary');
            }
            fetchDirectory();
        });
    });

    // 3. Skills select drop filter trigger
    if (skillSelect) {
        skillSelect.addEventListener('change', () => {
            filters.skill = skillSelect.value;
            fetchDirectory();
        });
    }

    // 4. Fetch students directory and render results
    async function fetchDirectory() {
        if (!gridHolder) return;

        // Shimmer loading
        gridHolder.innerHTML = `
            <div class="card shimmer" style="height: 180px;"></div>
            <div class="card shimmer" style="height: 180px;"></div>
            <div class="card shimmer" style="height: 180px;"></div>
        `;

        // Build query string
        let endpoint = `/explore?query=${encodeURIComponent(filters.query)}&direction=${encodeURIComponent(filters.direction)}&skill=${encodeURIComponent(filters.skill)}`;
        
        const { data, error } = await API.get(endpoint);

        if (error) {
            gridHolder.innerHTML = `<p class="error-msg">${error}</p>`;
            return;
        }

        if (!data || data.length === 0) {
            gridHolder.innerHTML = `
                <div style="text-align: center; padding: 40px 20px; grid-column: 1 / -1;">
                    <p class="empty-state">🔍 Студенты с такими критериями не найдены.</p>
                    <p class="empty-subtext">Попробуйте изменить поисковый запрос или фильтры направлений.</p>
                </div>
            `;
            return;
        }

        gridHolder.innerHTML = data.map((student, idx) => {
            const color = Utils.getDirectionColor(student.group_prefix);

            return `
                <div class="card reveal active" style="border-left: 4px solid ${color}; animation-delay: ${idx * 40}ms">
                    <div style="display: flex; justify-content: space-between; align-items: flex-start; margin-bottom: 12px;">
                        <div style="display: flex; align-items: center; gap: 16px;">
                            ${Utils.createAvatarHTML(student.first_name, student.last_name, student.group_prefix)}
                            <div>
                                <h3 style="font-size: 1.1rem; font-weight: 700;">${student.first_name} ${student.last_name || ''}</h3>
                                <code class="code-group" style="color: ${color}; font-size: 0.85rem; font-weight: 700;">${student.group_prefix}</code>
                            </div>
                        </div>
                    </div>

                    <p class="bio-text" style="font-size: 0.9rem; color: var(--color-text-muted); margin-bottom: 16px; line-height: 1.5;">
                        ${student.bio || '<i>Нет описания</i>'}
                    </p>

                    <div style="margin-bottom: 20px;">
                        <div class="tag-container">
                            ${student.skills.map(s => `<span class="tag">${s}</span>`).join('')}
                        </div>
                    </div>

                    <div style="display: flex; justify-content: space-between; align-items: center;">
                        <span style="font-size: 0.8rem; color: var(--color-text-muted);">
                            Целей: <strong>${student.goals.length}</strong>
                        </span>
                        <a href="https://t.me/${student.username || ''}" target="_blank" class="btn btn-primary" style="padding: 6px 16px; font-size: 0.85rem;">
                            Написать в TG
                        </a>
                    </div>
                </div>
            `;
        }).join('');
        
        Utils.initScrollReveal();
    }
});
