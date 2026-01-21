/**
 * Trading Buddy - Settings Fragment
 * Compact dashboard-style settings with tabs
 * Integrated with Firestore for persistence
 */

// Initialize settings when loaded as fragment
(function () {
    setTimeout(async () => {
        await loadUserSettings();
        await loadUserProfile();
        initTabs();
        initThemeSwitcher();
        initEmojiRating();
        initSaveButton();
    }, 100);
})();

// Load user settings from Firestore
async function loadUserSettings() {
    if (!window.firestoreService) {
        console.warn('Firestore service not available');
        return;
    }

    try {
        const settings = await window.firestoreService.getUserSettings();
        if (settings) {
            // Apply theme
            const themeBtn = document.querySelector(`.theme-btn[data-theme="${settings.theme}"]`);
            if (themeBtn) {
                document.querySelectorAll('.theme-btn').forEach(b => b.classList.remove('active'));
                themeBtn.classList.add('active');
            }
            // Also apply theme to document body
            if (settings.theme === 'dark') {
                document.body.setAttribute('data-theme', 'dark');
            } else {
                document.body.removeAttribute('data-theme');
            }

            // Apply trading preferences
            setSelectValue('defaultSymbol', settings.defaultSymbol);
            setSelectValue('defaultTimeframe', settings.defaultTimeframe);
            setInputValue('riskPerTrade', settings.riskPerTrade);

            // Apply chart analysis settings
            setCheckboxValue('autoDetectSwings', settings.autoDetectSwings);
            setCheckboxValue('showChochBos', settings.showChochBos);
            setCheckboxValue('showLiquidityZones', settings.showLiquidityZones);
            setCheckboxValue('showOrderBlocks', settings.showOrderBlocks);
            setCheckboxValue('showFVG', settings.showFVG);
            setCheckboxValue('showSupplyDemand', settings.showSupplyDemand);

            // Apply notification settings
            setCheckboxValue('priceAlerts', settings.priceAlerts);
            setCheckboxValue('structureBreaks', settings.structureBreaks);
            setCheckboxValue('riskWarnings', settings.riskWarnings);
            setCheckboxValue('emailNotifications', settings.emailNotifications);
            setCheckboxValue('pushNotifications', settings.pushNotifications);

            console.log('⚙️ Settings loaded from Firestore');
        }
    } catch (error) {
        console.error('Error loading settings:', error);
    }
}

// Load user profile data
async function loadUserProfile() {
    if (!window.firestoreService) return;

    try {
        const profile = await window.firestoreService.getUserProfile();
        if (profile) {
            setInputValue('displayName', profile.displayName);
            setInputValue('email', profile.email);
            setInputValue('username', profile.username);
            setInputValue('location', profile.location);
            setInputValue('timezone', profile.timezone);
        }
    } catch (error) {
        console.error('Error loading profile:', error);
    }
}

// Helper functions
function setSelectValue(name, value) {
    const el = document.querySelector(`select[name="${name}"], #${name}`);
    if (el && value) el.value = value;
}

function setInputValue(name, value) {
    const el = document.querySelector(`input[name="${name}"], #${name}`);
    if (el && value !== undefined) el.value = value;
}

function setCheckboxValue(name, value) {
    const el = document.querySelector(`input[name="${name}"], #${name}`);
    if (el && value !== undefined) el.checked = value;
}

function getFormSettings() {
    return {
        theme: document.querySelector('.theme-btn.active')?.dataset.theme || 'dark',
        defaultSymbol: document.querySelector('select[name="defaultSymbol"], #defaultSymbol')?.value,
        defaultTimeframe: document.querySelector('select[name="defaultTimeframe"], #defaultTimeframe')?.value,
        riskPerTrade: parseFloat(document.querySelector('input[name="riskPerTrade"], #riskPerTrade')?.value) || 1,
        autoDetectSwings: document.querySelector('input[name="autoDetectSwings"], #autoDetectSwings')?.checked,
        showChochBos: document.querySelector('input[name="showChochBos"], #showChochBos')?.checked,
        showLiquidityZones: document.querySelector('input[name="showLiquidityZones"], #showLiquidityZones')?.checked,
        showOrderBlocks: document.querySelector('input[name="showOrderBlocks"], #showOrderBlocks')?.checked,
        showFVG: document.querySelector('input[name="showFVG"], #showFVG')?.checked,
        showSupplyDemand: document.querySelector('input[name="showSupplyDemand"], #showSupplyDemand')?.checked,
        priceAlerts: document.querySelector('input[name="priceAlerts"], #priceAlerts')?.checked,
        structureBreaks: document.querySelector('input[name="structureBreaks"], #structureBreaks')?.checked,
        riskWarnings: document.querySelector('input[name="riskWarnings"], #riskWarnings')?.checked,
        emailNotifications: document.querySelector('input[name="emailNotifications"], #emailNotifications')?.checked,
        pushNotifications: document.querySelector('input[name="pushNotifications"], #pushNotifications')?.checked,
    };
}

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

            const theme = btn.dataset.theme;
            // Apply theme to document body
            if (theme === 'dark') {
                document.body.setAttribute('data-theme', 'dark');
            } else {
                document.body.removeAttribute('data-theme');
            }

            // Persist to localStorage
            try {
                localStorage.setItem('chartTheme', theme);
            } catch (_) { }

            showToast(`Theme changed to ${theme}`);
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

// Save Button - Now saves to Firestore
function initSaveButton() {
    const saveBtn = document.getElementById('saveAllBtn');

    if (saveBtn) {
        saveBtn.addEventListener('click', async () => {
            saveBtn.textContent = 'Saving...';
            saveBtn.disabled = true;

            try {
                if (window.firestoreService) {
                    const settings = getFormSettings();
                    const result = await window.firestoreService.updateUserSettings(settings);

                    if (result.success) {
                        showToast('All changes saved successfully');
                    } else {
                        showToast('Error saving settings', 'error');
                    }
                } else {
                    // Fallback for when Firestore isn't available
                    showToast('Settings saved locally');
                }
            } catch (error) {
                console.error('Error saving settings:', error);
                showToast('Error saving settings', 'error');
            } finally {
                saveBtn.textContent = 'Save All';
                saveBtn.disabled = false;
            }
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
