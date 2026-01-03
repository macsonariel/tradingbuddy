/**
 * Trading Buddy - Settings Fragment
 * Compact dashboard-style settings with tabs
 */

// Initialize settings when loaded as fragment
(function() {
    setTimeout(() => {
        initTabs();
        initThemeSwitcher();
        initEmojiRating();
        initSaveButton();
    }, 100);
})();

// Tab Navigation
function initTabs() {
    const tabBtns = document.querySelectorAll('.tab-btn');
    const panels = document.querySelectorAll('.tab-panel');

    tabBtns.forEach(btn => {
        btn.addEventListener('click', () => {
            const tabId = btn.dataset.tab;

            // Update buttons
            tabBtns.forEach(b => b.classList.remove('active'));
            btn.classList.add('active');

            // Update panels
            panels.forEach(p => p.classList.remove('active'));
            const targetPanel = document.getElementById(`panel-${tabId}`);
            if (targetPanel) {
                targetPanel.classList.add('active');
            }
        });
    });
}

// Theme Switcher
function initThemeSwitcher() {
    const themeBtns = document.querySelectorAll('.theme-btn');

    themeBtns.forEach(btn => {
        btn.addEventListener('click', () => {
            themeBtns.forEach(b => b.classList.remove('active'));
            btn.classList.add('active');
            showToast(`Theme changed to ${btn.dataset.theme}`);
        });
    });
}

// Emoji Rating
function initEmojiRating() {
    const emojiBtns = document.querySelectorAll('.emoji-btn');

    emojiBtns.forEach(btn => {
        btn.addEventListener('click', () => {
            emojiBtns.forEach(b => b.classList.remove('active'));
            btn.classList.add('active');
            showToast('Thanks for your feedback!');
        });
    });
}

// Save Button
function initSaveButton() {
    const saveBtn = document.getElementById('saveAllBtn');

    if (saveBtn) {
        saveBtn.addEventListener('click', () => {
            saveBtn.textContent = 'Saving...';
            saveBtn.disabled = true;

            setTimeout(() => {
                saveBtn.textContent = 'Save All';
                saveBtn.disabled = false;
                showToast('All changes saved successfully');
            }, 800);
        });
    }
}

// Toast Notification
function showToast(message, type = 'success') {
    const toast = document.getElementById('toast');
    if (!toast) return;

    const msgEl = toast.querySelector('.toast-message');
    const iconEl = toast.querySelector('svg');

    if (msgEl) msgEl.textContent = message;

    if (iconEl) {
        if (type === 'error') {
            iconEl.innerHTML = '<path d="M18 6L6 18M6 6l12 12"/>';
            iconEl.style.color = '#EF4444';
        } else {
            iconEl.innerHTML = '<path d="M20 6L9 17l-5-5"/>';
            iconEl.style.color = '#22c55e';
        }
    }

    toast.classList.add('show');

    setTimeout(() => {
        toast.classList.remove('show');
    }, 2500);
}
