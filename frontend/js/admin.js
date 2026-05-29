/* ==========================================================================
   StankinHub Administrator Command Panel
   ========================================================================== */

document.addEventListener('DOMContentLoaded', () => {
    // 1. Initial statistics loading
    loadAdminDashboard();

    // 2. Fetch stats and inject into UI and charts
    async function loadAdminDashboard() {
        const { data, error } = await API.get('/admin/stats');
        if (error) {
            Utils.toast(error, 'error');
            return;
        }

        // Fill numeric tiles
        document.getElementById('stat-total-users').textContent = data.total_users;
        document.getElementById('stat-total-matches').textContent = data.total_matches;
        document.getElementById('stat-total-reports').textContent = data.total_reports;

        // Render Canvas charts
        if (window.AdminCharts && data.directions_distribution) {
            AdminCharts.renderDirectionDistribution(data.directions_distribution);
        }

        // Fetch users lists
        loadUsersTable();
    }

    // 3. Fetch all system users
    async function loadUsersTable() {
        const tableBody = document.getElementById('admin-users-table-body');
        if (!tableBody) return;

        const { data, error } = await API.get('/admin/users');
        if (error) {
            tableBody.innerHTML = `<tr><td colspan="5" class="error">${error}</td></tr>`;
            return;
        }

        tableBody.innerHTML = data.map((u, idx) => `
            <tr>
                <td>${idx + 1}</td>
                <td><strong>${u.first_name} ${u.last_name || ''}</strong><br><span style="color: var(--color-text-muted); font-size: 0.8rem;">@${u.username || 'без никнейма'}</span></td>
                <td><code class="code-group" style="color: ${Utils.getDirectionColor(u.group_prefix)}; font-weight: 700;">${u.group_prefix || 'Не заполнена'}</code></td>
                <td>
                    <div style="max-width: 250px; overflow: hidden; text-overflow: ellipsis; white-space: nowrap;" title="${u.skills.join(', ')}">
                        ${u.skills.slice(0, 3).map(s => `<span class="tag" style="padding: 2px 6px; font-size: 0.75rem;">${s}</span>`).join(' ')}
                        ${u.skills.length > 3 ? `+${u.skills.length - 3}` : ''}
                    </div>
                </td>
                <td>
                    <button class="btn btn-secondary" style="padding: 4px 10px; font-size: 0.8rem;" onclick="viewUserCard(${u.id})">Смотреть</button>
                    ${u.is_admin ? '<span class="tag tag-accent">Админ</span>' : ''}
                </td>
            </tr>
        `).join('');
    }

    // 4. Global Broadcast messaging submit
    const broadcastForm = document.getElementById('broadcast-message-form');
    if (broadcastForm) {
        broadcastForm.addEventListener('submit', async (e) => {
            e.preventDefault();

            const title = document.getElementById('broadcast-title').value.trim();
            const message = document.getElementById('broadcast-text').value.trim();

            if (!message) {
                Utils.toast('Текст сообщения пуст!', 'error');
                return;
            }

            const submitBtn = broadcastForm.querySelector('button[type="submit"]');
            submitBtn.disabled = true;
            submitBtn.textContent = 'Отправка...';

            const { data, error } = await API.post('/admin/broadcast', { title, message });

            submitBtn.disabled = false;
            submitBtn.textContent = 'Разослать объявление 📢';

            if (error) {
                Utils.toast(error, 'error');
                return;
            }

            Utils.toast('Рассылка успешно выполнена!', 'success');
            broadcastForm.reset();
        });
    }
});

/**
 * Quick User Detail Modal
 */
async function viewUserCard(userId) {
    const { data, error } = await API.get(`/users/${userId}`);
    if (error) {
        Utils.toast(error, 'error');
        return;
    }

    const modalOverlay = document.getElementById('admin-user-modal');
    if (!modalOverlay) return;

    document.getElementById('modal-user-name').textContent = `${data.first_name} ${data.last_name || ''}`;
    document.getElementById('modal-user-group').textContent = data.group_prefix || 'Без группы';
    document.getElementById('modal-user-group').style.color = Utils.getDirectionColor(data.group_prefix);
    
    document.getElementById('modal-user-bio').textContent = data.bio || 'Описание отсутствует';
    document.getElementById('modal-user-skills').innerHTML = data.skills.map(s => `<span class="tag">${s}</span>`).join('');
    document.getElementById('modal-user-goals').innerHTML = data.goals.map(g => `<span class="tag tag-accent">${g}</span>`).join('');
    
    document.getElementById('modal-user-tg-link').href = `https://t.me/${data.username || ''}`;
    document.getElementById('modal-user-tg-link').textContent = `@${data.username || 'без никнейма'}`;

    modalOverlay.classList.add('active');

    // Close button callback
    const closeBtn = document.getElementById('close-user-modal-btn');
    if (closeBtn) {
        closeBtn.onclick = () => modalOverlay.classList.remove('active');
    }
}
