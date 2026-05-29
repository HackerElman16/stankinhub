/* ==========================================================================
   StankinHub Matches Recommendation Engine View
   ========================================================================== */

const MatchesView = {
    /**
     * Fetch and render AI recommendation cards
     */
    async loadMatches() {
        const holder = document.getElementById('matches-grid-holder');
        if (!holder) return;

        // Render shimmer loaders
        holder.innerHTML = `
            <div class="card shimmer" style="height: 320px;"></div>
            <div class="card shimmer" style="height: 320px;"></div>
            <div class="card shimmer" style="height: 320px;"></div>
        `;

        const { data, error } = await API.get('/matches');
        
        if (error) {
            holder.innerHTML = `<p class="error-msg">${error}</p>`;
            return;
        }

        if (!data || data.length === 0) {
            holder.innerHTML = `
                <div class="empty-state-card reveal active">
                    <p class="empty-state">😔 Мы пока не нашли подходящих людей.</p>
                    <p class="empty-subtext">Попробуйте дополнить свои навыки или цели в профиле, чтобы ИИ лучше понял ваши интересы!</p>
                </div>
            `;
            return;
        }

        // Render recommendations
        holder.innerHTML = data.map((item, idx) => {
            const mu = item.user;
            const score = item.score;
            const expl = item.explanation;
            const directionColor = Utils.getDirectionColor(mu.group_prefix);

            return `
                <div class="card match-card reveal active" style="--direction-color: ${directionColor}; animation-delay: ${idx * 100}ms">
                    <div class="match-card-header">
                        <div style="display: flex; align-items: center; gap: 16px;">
                            ${Utils.createAvatarHTML(mu.first_name, mu.last_name, mu.group_prefix)}
                            <div>
                                <h3 style="font-size: 1.1rem; font-weight: 700;">${mu.first_name} ${mu.last_name || ''}</h3>
                                <code class="code-group" style="color: ${directionColor}; font-size: 0.85rem; font-weight: 700;">${mu.group_prefix}</code>
                            </div>
                        </div>
                        <div class="match-score" style="--direction-color: ${directionColor};">${score}%</div>
                    </div>
                    
                    <p class="bio-text" style="font-size: 0.92rem; color: var(--color-text-muted); margin-bottom: 12px;">
                        ${mu.bio || '<i>Нет описания</i>'}
                    </p>

                    <div class="ai-explanation">
                        <svg viewBox="0 0 20 20" fill="currentColor">
                            <path fill-rule="evenodd" d="M11.3 1.046A1 1 0 0112 2v5h4a1 1 0 01.82 1.573l-7 10A1 1 0 018 18v-5H4a1 1 0 01-.82-1.573l7-10a1 1 0 011.12-.38z" clip-rule="evenodd"/>
                        </svg>
                        <div>
                            <strong>ИИ-Подбор:</strong> ${expl}
                        </div>
                    </div>

                    <div style="margin-top: 16px;">
                        <span class="form-label" style="font-size: 0.75rem; text-transform: uppercase;">Навыки кандидата:</span>
                        <div class="tag-container">
                            ${mu.skills.map(s => `<span class="tag tag-accent">${s}</span>`).join('')}
                        </div>
                    </div>

                    <div style="margin-top: 12px; margin-bottom: 24px;">
                        <span class="form-label" style="font-size: 0.75rem; text-transform: uppercase;">Цели на платформе:</span>
                        <div class="tag-container">
                            ${mu.goals.map(g => `<span class="tag">${g}</span>`).join('')}
                        </div>
                    </div>

                    <div style="display: flex; gap: 12px; justify-content: flex-end; align-items: center;">
                        <button class="btn btn-secondary btn-icon" onclick="MatchesView.saveMatch(${mu.id}, this)" title="Сохранить профиль">
                            <svg width="20" height="20" viewBox="0 0 20 20" fill="currentColor">
                                <path d="M5 4a2 2 0 012-2h6a2 2 0 012 2v14l-5-2.5L5 18V4z"/>
                            </svg>
                        </button>
                        <a href="https://t.me/${mu.username || ''}" target="_blank" class="btn btn-primary">
                            <svg width="18" height="18" fill="currentColor" viewBox="0 0 24 24" style="margin-top: 2px;">
                                <path d="M12 2C6.48 2 2 6.48 2 12s4.48 10 10 10 10-4.48 10-10S17.52 2 12 2zm4.64 6.8c-.15 1.58-.8 5.42-1.13 7.19-.14.75-.42 1-.68 1.03-.58.05-1.02-.38-1.58-.75-.88-.58-1.38-.94-2.23-1.5-.99-.65-.35-1.01.22-1.59.15-.15 2.71-2.48 2.76-2.69.01-.03.01-.14-.07-.2-.08-.06-.19-.04-.27-.02-.12.02-1.96 1.25-5.54 3.69-.52.36-1 .53-1.42.52-.47-.01-1.37-.26-2.03-.48-.82-.27-1.47-.42-1.42-.88.03-.24.35-.49.97-.74 3.79-1.65 6.32-2.73 7.59-3.25 3.62-1.48 4.37-1.74 4.86-1.75.11 0 .35.03.5.16.13.1.17.25.18.36 0 .09.01.25-.01.37z"/>
                            </svg>
                            Написать в Telegram
                        </a>
                    </div>
                </div>
            `;
        }).join('');
        
        Utils.initScrollReveal();
    },

    /**
     * Fetch and render bookmarked/saved student matches
     */
    async loadSavedMatches() {
        const holder = document.getElementById('saved-grid-holder');
        if (!holder) return;

        holder.innerHTML = `
            <div class="card shimmer" style="height: 200px;"></div>
            <div class="card shimmer" style="height: 200px;"></div>
        `;

        const { data, error } = await API.get('/matches/saved');
        
        if (error) {
            holder.innerHTML = `<p class="error-msg">${error}</p>`;
            return;
        }

        if (!data || data.length === 0) {
            holder.innerHTML = `
                <div style="text-align: center; padding: 40px 20px; grid-column: 1 / -1;">
                    <p class="empty-state">⭐️ Список сохранённых контактов пуст.</p>
                    <p class="empty-subtext">Вы можете сохранять профили из раздела рекомендаций, чтобы они всегда были под рукой.</p>
                </div>
            `;
            return;
        }

        holder.innerHTML = data.map((mu, idx) => {
            const directionColor = Utils.getDirectionColor(mu.group_prefix);

            return `
                <div class="card reveal active" style="border-left: 4px solid ${directionColor}; animation-delay: ${idx * 50}ms">
                    <div style="display: flex; justify-content: space-between; align-items: flex-start; margin-bottom: 16px;">
                        <div style="display: flex; align-items: center; gap: 16px;">
                            ${Utils.createAvatarHTML(mu.first_name, mu.last_name, mu.group_prefix)}
                            <div>
                                <h3 style="font-size: 1.1rem; font-weight: 700;">${mu.first_name} ${mu.last_name || ''}</h3>
                                <code class="code-group" style="color: ${directionColor}; font-size: 0.85rem; font-weight: 700;">${mu.group_prefix}</code>
                            </div>
                        </div>
                        <button class="btn btn-secondary btn-icon" onclick="MatchesView.removeSaved(${mu.id})" title="Удалить из сохраненных" style="color: var(--color-mdb);">
                            🗑️
                        </button>
                    </div>

                    <p class="bio-text" style="font-size: 0.9rem; color: var(--color-text-muted); margin-bottom: 16px;">
                        ${mu.bio || '<i>Нет описания</i>'}
                    </p>

                    <div style="display: flex; justify-content: space-between; align-items: center;">
                        <div class="tag-container" style="margin: 0;">
                            ${mu.skills.slice(0, 3).map(s => `<span class="tag">${s}</span>`).join('')}
                            ${mu.skills.length > 3 ? `<span class="tag">+${mu.skills.length - 3}</span>` : ''}
                        </div>
                        <a href="https://t.me/${mu.username || ''}" target="_blank" class="btn btn-primary" style="padding: 6px 16px; font-size: 0.85rem;">
                            Написать
                        </a>
                    </div>
                </div>
            `;
        }).join('');
        
        Utils.initScrollReveal();
    },

    /**
     * Bookmark toggle handler
     */
    async saveMatch(matchId, button) {
        const { data, error } = await API.post('/matches/save', { match_id: matchId });
        if (error) {
            Utils.toast(error, 'error');
            return;
        }

        if (data.saved) {
            button.classList.add('tag-accent');
            Utils.toast('Контакт сохранён!', 'success');
        } else {
            button.classList.remove('tag-accent');
            Utils.toast('Контакт удалён из сохранённых.', 'success');
        }
    },

    /**
     * Remove saved item direct callback
     */
    async removeSaved(matchId) {
        const { data } = await API.post('/matches/save', { match_id: matchId });
        if (data) {
            this.loadSavedMatches();
            Utils.toast('Сохранённый контакт удалён.', 'success');
        }
    }
};
