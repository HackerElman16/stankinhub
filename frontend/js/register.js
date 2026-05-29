/* ==========================================================================
   StankinHub Multistep Registration Wizard
   ========================================================================== */

document.addEventListener('DOMContentLoaded', () => {
    let currentStep = 1;
    const totalSteps = 6;

    // State of registration form
    const formData = {
        first_name: '',
        last_name: '',
        group_prefix: '',
        skills: [],
        goals: [],
        bio: ''
    };

    // DOM cache
    const steps = document.querySelectorAll('.step-pane');
    const prevBtn = document.getElementById('prev-btn');
    const nextBtn = document.getElementById('next-btn');
    const stepIndicators = document.querySelectorAll('.progress-step');
    const groupInput = document.getElementById('reg-group');
    const groupStripe = document.getElementById('group-color-stripe');
    const groupStatusText = document.getElementById('group-status-text');

    // Init UI
    updateStepUI();

    // 1. Inputs validation logic
    function validateStep(step) {
        switch(step) {
            case 1: // Name
                formData.first_name = document.getElementById('reg-firstname').value.trim();
                formData.last_name = document.getElementById('reg-lastname').value.trim();
                return formData.first_name.length >= 2;
            case 2: // Group prefix check
                const groupVal = groupInput.value.trim().toUpperCase();
                const regex = /^[ИМАКЭ]ДБ-\d{2}-\d{2}$/;
                const isValid = regex.test(groupVal);
                if (isValid) {
                    formData.group_prefix = groupVal;
                }
                return isValid;
            case 3: // Skills check
                return formData.skills.length > 0;
            case 4: // Goals check
                return formData.goals.length > 0;
            case 5: // Bio
                formData.bio = document.getElementById('reg-bio').value.trim();
                return formData.bio.length >= 10;
            case 6: // Review and submit
                return true;
            default:
                return false;
        }
    }

    // 2. Realtime dynamic Group validator indicator
    if (groupInput) {
        groupInput.addEventListener('input', () => {
            const val = groupInput.value.trim().toUpperCase();
            const regex = /^[ИМАКЭ]ДБ-\d{2}-\d{2}$/;
            const isValid = regex.test(val);

            if (isValid) {
                const color = Utils.getDirectionColor(val);
                const name = Utils.getDirectionName(val);
                groupStripe.style.backgroundColor = color;
                groupStatusText.textContent = `Направление: ${name}`;
                groupStatusText.style.color = color;
                nextBtn.disabled = false;
            } else {
                groupStripe.style.backgroundColor = 'transparent';
                groupStatusText.textContent = 'Используйте формат ХДБ-ГГ-НН (например, ИДБ-23-07)';
                groupStatusText.style.color = 'var(--color-text-muted)';
                nextBtn.disabled = true;
            }
        });
    }

    // 3. Multi-select click listeners
    // Skills Selector
    const skillBadges = document.querySelectorAll('.skill-badge-select');
    skillBadges.forEach(badge => {
        badge.addEventListener('click', () => {
            const skill = badge.dataset.skill;
            badge.classList.toggle('tag-accent');
            
            if (formData.skills.includes(skill)) {
                formData.skills = formData.skills.filter(s => s !== skill);
            } else {
                formData.skills.push(skill);
            }
            nextBtn.disabled = !validateStep(3);
        });
    });

    // Goals Selector
    const goalBadges = document.querySelectorAll('.goal-badge-select');
    goalBadges.forEach(badge => {
        badge.addEventListener('click', () => {
            const goal = badge.dataset.goal;
            badge.classList.toggle('tag-accent');
            
            if (formData.goals.includes(goal)) {
                formData.goals = formData.goals.filter(g => g !== goal);
            } else {
                formData.goals.push(goal);
            }
            nextBtn.disabled = !validateStep(4);
        });
    });

    // 4. Bio Input check
    const bioTextarea = document.getElementById('reg-bio');
    if (bioTextarea) {
        bioTextarea.addEventListener('input', () => {
            nextBtn.disabled = !validateStep(5);
        });
    }

    // Name inputs checks
    const firstNameInput = document.getElementById('reg-firstname');
    if (firstNameInput) {
        firstNameInput.addEventListener('input', () => {
            nextBtn.disabled = !validateStep(1);
        });
    }

    // 5. Steps transition rules
    if (nextBtn) {
        nextBtn.addEventListener('click', async () => {
            if (!validateStep(currentStep)) {
                Utils.toast('Заполните поле перед переходом дальше', 'error');
                return;
            }

            if (currentStep < totalSteps) {
                currentStep++;
                updateStepUI();
            } else {
                // Submit Form on final step
                nextBtn.disabled = true;
                nextBtn.textContent = 'Сохранение...';
                
                const { data, error } = await API.post('/users/profile', formData);
                
                if (error) {
                    Utils.toast(error, 'error');
                    nextBtn.disabled = false;
                    nextBtn.textContent = 'Завершить 🚀';
                    return;
                }

                Utils.toast('Регистрация успешно завершена!', 'success');
                // Fetch full user in background, then redirect
                await Store.fetchCurrentUser();
                setTimeout(() => {
                    window.location.href = '/profile';
                }, 1000);
            }
        });
    }

    if (prevBtn) {
        prevBtn.addEventListener('click', () => {
            if (currentStep > 1) {
                currentStep--;
                updateStepUI();
            }
        });
    }

    function updateStepUI() {
        // Show active pane, hide others
        steps.forEach((pane, idx) => {
            if (idx + 1 === currentStep) {
                pane.classList.add('active');
            } else {
                pane.classList.remove('active');
            }
        });

        // Update progress step dots
        stepIndicators.forEach((dot, idx) => {
            if (idx + 1 <= currentStep) {
                dot.classList.add('active');
            } else {
                dot.classList.remove('active');
            }
        });

        // Toggle buttons visibility
        prevBtn.style.visibility = currentStep === 1 ? 'hidden' : 'visible';
        
        if (currentStep === totalSteps) {
            nextBtn.textContent = 'Завершить 🚀';
            renderReviewData();
        } else {
            nextBtn.textContent = 'Дальше ➡️';
        }

        // Enable or disable next button based on step content validation
        nextBtn.disabled = !validateStep(currentStep);
    }

    function renderReviewData() {
        document.getElementById('review-name').textContent = `${formData.first_name} ${formData.last_name}`;
        document.getElementById('review-group').textContent = formData.group_prefix;
        
        const directionColor = Utils.getDirectionColor(formData.group_prefix);
        const reviewGroupElement = document.getElementById('review-group');
        reviewGroupElement.style.color = directionColor;
        reviewGroupElement.style.borderColor = directionColor;

        const skillsContainer = document.getElementById('review-skills');
        skillsContainer.innerHTML = formData.skills.map(s => `<span class="tag">${s}</span>`).join('');

        const goalsContainer = document.getElementById('review-goals');
        goalsContainer.innerHTML = formData.goals.map(g => `<span class="tag tag-accent">${g}</span>`).join('');

        document.getElementById('review-bio').textContent = formData.bio;
    }
});
