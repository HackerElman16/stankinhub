/* ==========================================================================
   StankinHub Personal Profile Dashboard
   ========================================================================== */

document.addEventListener('DOMContentLoaded', () => {
    // 1. Initial State Loading & Rendering
    Store.subscribe((state) => {
        if (state.currentUser) {
            renderProfileDetails(state.currentUser);
        }
        if (state.notifications) {
            renderNotificationsCenter(state.notifications);
        }
    });

    // Fetch fresh stats from server
    Store.fetchCurrentUser();
    Store.fetchNotifications();

    // 2. Tab switching logic
    const tabTriggers = document.querySelectorAll('.dashboard-tab');
    const tabPanes = document.querySelectorAll('.dashboard-pane');

    tabTriggers.forEach(trigger => {
        trigger.addEventListener('click', () => {
            const targetTab = trigger.dataset.tab;
            
            // Toggle active classes in menu buttons
            tabTriggers.forEach(t => t.classList.remove('active'));
            trigger.classList.add('active');

            // Show active pane
            tabPanes.forEach(pane => {
                if (pane.id === `pane-${targetTab}`) {
                    pane.classList.add('active');
                } else {
                    pane.classList.remove('active');
                }
            });

            // Dispatch dynamic trigger loader for other tabs
            if (targetTab === 'matches') {
                if (typeof MatchesView !== 'undefined') MatchesView.loadMatches();
            } else if (targetTab === 'saved') {
                if (typeof MatchesView !== 'undefined') MatchesView.loadSavedMatches();
            }
        });
    });

    // 3. Render Profile details
    function renderProfileDetails(user) {
        // Text details
        document.getElementById('profile-full-name').textContent = `${user.first_name} ${user.last_name || ''}`;
        document.getElementById('profile-group-code').textContent = user.group_prefix || 'Не заполнено';
        document.getElementById('profile-bio-text').textContent = user.bio || 'Расскажите немного о себе, чтобы повысить точность ИИ-подбора.';

        // Category adjustments
        const color = Utils.getDirectionColor(user.group_prefix);
        const codeEl = document.getElementById('profile-group-code');
        codeEl.style.color = color;
        codeEl.style.borderColor = color;

        // Custom initial avatar
        const avatarHolder = document.getElementById('profile-avatar-holder');
        if (avatarHolder) {
            avatarHolder.innerHTML = Utils.createAvatarHTML(user.first_name, user.last_name, user.group_prefix, 'avatar-large');
        }

        // Skills tags render
        const skillsContainer = document.getElementById('profile-skills-tags');
        if (skillsContainer) {
            skillsContainer.innerHTML = user.skills.map(s => `<span class="tag tag-accent">${s}</span>`).join('');
        }

        // Goals tags render
        const goalsContainer = document.getElementById('profile-goals-tags');
        if (goalsContainer) {
            goalsContainer.innerHTML = user.goals.map(g => `<span class="tag">${g}</span>`).join('');
        }

        // Map inputs in the Edit Form modal
        document.getElementById('edit-firstname').value = user.first_name || '';
        document.getElementById('edit-lastname').value = user.last_name || '';
        document.getElementById('edit-group').value = user.group_prefix || '';
        document.getElementById('edit-bio').value = user.bio || '';
    }

    // 4. Notifications center render
    function renderNotificationsCenter(notifications) {
        const notifCenter = document.getElementById('notifications-holder');
        if (!notifCenter) return;

        if (notifications.length === 0) {
            notifCenter.innerHTML = '<p class="empty-state">У вас нет новых уведомлений.</p>';
            return;
        }

        notifCenter.innerHTML = notifications.map(n => `
            <div class="notification-item ${n.is_read ? 'read' : 'unread'}" data-notif-id="${n.id}">
                <div class="notif-header">
                    <span class="notif-title">${n.title}</span>
                    <span class="notif-date">${Utils.formatDate(n.created_at)}</span>
                </div>
                <p class="notif-message">${n.message}</p>
                ${!n.is_read ? `<button class="btn btn-secondary btn-read-mark" onclick="markNotificationRead(${n.id})">Отметить прочитанным</button>` : ''}
            </div>
        `).join('');
    }

    // 5. Edit profile modal controls
    const editBtn = document.getElementById('edit-profile-btn');
    const modalOverlay = document.getElementById('profile-edit-modal');
    const cancelModalBtn = document.getElementById('cancel-modal-btn');
    const saveProfileForm = document.getElementById('edit-profile-form');

    if (editBtn) {
        editBtn.addEventListener('click', () => modalOverlay.classList.add('active'));
    }

    if (cancelModalBtn) {
        cancelModalBtn.addEventListener('click', () => modalOverlay.classList.remove('active'));
    }

    if (saveProfileForm) {
        saveProfileForm.addEventListener('submit', async (e) => {
            e.preventDefault();

            // Assemble update payload
            const payload = {
                first_name: document.getElementById('edit-firstname').value.trim(),
                last_name: document.getElementById('edit-lastname').value.trim(),
                group_prefix: document.getElementById('edit-group').value.trim().toUpperCase(),
                skills: Store.state.currentUser.skills, // keep skills as is for this quick form modal
                goals: Store.state.currentUser.goals,
                bio: document.getElementById('edit-bio').value.trim()
            };

            // Basic regex group check
            const regex = /^[ИМАКЭ]ДБ-\d{2}-\d{2}$/;
            if (!regex.test(payload.group_prefix)) {
                Utils.toast('Неверный формат группы. Должно быть ХДБ-ГГ-НН', 'error');
                return;
            }

            const { error } = await API.post('/users/profile', payload);
            if (error) {
                Utils.toast(error, 'error');
                return;
            }

            Utils.toast('Профиль успешно обновлен!', 'success');
            modalOverlay.classList.remove('active');
            
            // Reload user state
            Store.fetchCurrentUser();
        });
    }
});

/**
 * Global click mark for notifications read
 */
async function markNotificationRead(notifId) {
    const { data } = await API.post(`/notifications/${notifId}/read`);
    if (data) {
        Store.fetchNotifications();
        Utils.toast('Уведомление прочитано', 'success');
    }
}
