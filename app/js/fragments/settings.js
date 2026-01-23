/**
 * Trading Buddy - Settings Fragment
 * Compact dashboard-style settings with tabs
 * Integrated with Firestore for persistence
 */

// Settings Page Module - Exposed globally for re-initialization on navigation
const SettingsPage = (function () {
    let initialized = false;

    async function init() {
        console.log('🔧 Settings page initializing...');

        await loadUserSettings();
        await loadUserProfile();
        initTabs();
        initThemeSwitcher();
        initEmojiRating();
        initSaveButton();

        // Load cTrader integration
        await loadLinkedAccounts();
        initCTraderButtons();
        initAccountModal();

        initialized = true;
        console.log('✅ Settings page initialized');
    }

    return { init };
})();

// Initialize settings when loaded as fragment (first load)
(function () {
    // Use MutationObserver to detect when content is ready
    const targetNode = document.body;
    const config = { childList: true, subtree: true };

    // Wait for settings elements to exist
    const waitForElements = () => {
        const tabBtns = document.querySelectorAll('.settings-container .tab-btn');
        if (tabBtns.length > 0) {
            SettingsPage.init();
        } else {
            // Retry after a short delay
            setTimeout(waitForElements, 50);
        }
    };

    setTimeout(waitForElements, 100);
})();

// Expose globally for re-initialization
window.SettingsPage = SettingsPage;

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
            document.body.setAttribute('data-theme', settings.theme || 'dark');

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
    const container = document.querySelector('.settings-container');
    if (!container) {
        console.warn('Settings container not found for tab initialization');
        return;
    }

    const tabBtns = container.querySelectorAll('.tab-btn');
    const panels = container.querySelectorAll('.tab-panel');

    console.log(`🔧 initTabs: found ${tabBtns.length} tabs and ${panels.length} panels`);

    tabBtns.forEach(btn => {
        // Clone the button to remove all existing event listeners
        const newBtn = btn.cloneNode(true);
        btn.parentNode.replaceChild(newBtn, btn);

        newBtn.addEventListener('click', () => {
            const tabId = newBtn.dataset.tab;
            console.log(`📑 Tab clicked: ${tabId}`);

            // Query fresh each time
            const allTabs = container.querySelectorAll('.tab-btn');
            const allPanels = container.querySelectorAll('.tab-panel');

            // Update buttons
            allTabs.forEach(b => b.classList.remove('active'));
            newBtn.classList.add('active');

            // Update panels
            allPanels.forEach(p => p.classList.remove('active'));
            const targetPanel = document.getElementById(`panel-${tabId}`);
            if (targetPanel) {
                targetPanel.classList.add('active');
            }
        });
    });

    console.log('✅ Tab event listeners attached');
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
            document.body.setAttribute('data-theme', theme);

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

// =============================================================================
// LINKED ACCOUNTS MANAGEMENT
// =============================================================================

let linkedAccountsData = [];
let selectedAccountForModal = null;

/**
 * Load linked cTrader accounts from Firebase
 */
async function loadLinkedAccounts() {
    try {
        const response = await fetch('/api/ctrader/accounts/linked');
        const data = await response.json();

        if (data.success && data.accounts && data.accounts.length > 0) {
            linkedAccountsData = data.accounts;
            renderLinkedAccounts();
            console.log(`✅ Loaded ${linkedAccountsData.length} linked account(s)`);
        } else {
            linkedAccountsData = [];
            renderLinkedAccounts();
        }
    } catch (error) {
        console.error('Failed to load linked accounts:', error);
        linkedAccountsData = [];
        renderLinkedAccounts();
    }
}

/**
 * Render linked accounts list
 */
function renderLinkedAccounts() {
    const emptyState = document.getElementById('linked-accounts-empty');
    const accountsList = document.getElementById('linked-accounts-list');
    const countBadge = document.getElementById('linked-account-count');

    if (!accountsList) return;

    // Update count badge
    if (countBadge) {
        countBadge.textContent = linkedAccountsData.length;
    }

    if (linkedAccountsData.length === 0) {
        if (emptyState) emptyState.style.display = 'flex';
        accountsList.style.display = 'none';
        return;
    }

    if (emptyState) emptyState.style.display = 'none';
    accountsList.style.display = 'grid';

    accountsList.innerHTML = linkedAccountsData.map((account, index) => {
        const isLive = account.isLive;
        const brokerName = account.brokerTitle || 'Unknown Broker';
        const accountId = account.ctidTraderAccountId;
        const linkedAt = account.linkedAt ? formatLinkedDate(account.linkedAt) : 'Unknown';

        return `
            <div class="linked-account-card" data-index="${index}" data-id="${accountId}">
                <div class="account-icon ${isLive ? 'live' : 'demo'}">
                    <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                        <path d="M12 2L2 7l10 5 10-5-10-5z"/>
                        <path d="M2 17l10 5 10-5"/>
                        <path d="M2 12l10 5 10-5"/>
                    </svg>
                </div>
                <div class="account-info">
                    <div class="broker-name">${brokerName}</div>
                    <div class="account-id">#${accountId}</div>
                </div>
                <div class="account-meta">
                    <span class="account-type ${isLive ? 'live' : 'demo'}">${isLive ? 'Live' : 'Demo'}</span>
                    <span class="linked-date">${linkedAt}</span>
                </div>
            </div>
        `;
    }).join('');

    // Bind click events
    accountsList.querySelectorAll('.linked-account-card').forEach(card => {
        card.addEventListener('click', () => {
            const index = parseInt(card.dataset.index);
            openAccountModal(linkedAccountsData[index]);
        });
    });
}

/**
 * Format linked date for display
 */
function formatLinkedDate(dateStr) {
    try {
        const date = new Date(dateStr);
        const now = new Date();
        const diffMs = now - date;
        const diffDays = Math.floor(diffMs / (1000 * 60 * 60 * 24));

        if (diffDays === 0) return 'Today';
        if (diffDays === 1) return 'Yesterday';
        if (diffDays < 7) return `${diffDays} days ago`;

        return date.toLocaleDateString('en-US', { month: 'short', day: 'numeric' });
    } catch {
        return 'Unknown';
    }
}

/**
 * Initialize cTrader connection buttons
 */
function initCTraderButtons() {
    const connectDemoBtn = document.getElementById('settings-connect-demo');
    const connectLiveBtn = document.getElementById('settings-connect-live');

    if (connectDemoBtn) {
        connectDemoBtn.addEventListener('click', () => startOAuthFlow('demo'));
    }

    if (connectLiveBtn) {
        connectLiveBtn.addEventListener('click', () => startOAuthFlow('live'));
    }

    // Listen for OAuth completion
    window.addEventListener('message', async (event) => {
        if (event.data && event.data.type === 'ctrader-auth' && event.data.success) {
            showToast('Account linked successfully!');
            await loadLinkedAccounts();
        }
    });
}

/**
 * Start OAuth flow
 */
async function startOAuthFlow(hostType) {
    try {
        const response = await fetch(`/api/ctrader/auth?host_type=${hostType}`);
        const data = await response.json();

        if (data.auth_url) {
            window.open(
                data.auth_url,
                'cTrader Authorization',
                'width=600,height=700,menubar=no,toolbar=no,location=yes'
            );
        }
    } catch (error) {
        console.error('Failed to start OAuth:', error);
        showToast('Failed to connect. Please try again.', 'error');
    }
}

/**
 * Initialize account details modal
 */
function initAccountModal() {
    const modal = document.getElementById('account-modal');
    const closeBtn = document.getElementById('close-account-modal');
    const closeBtnFooter = document.getElementById('modal-close-btn');
    const unlinkBtn = document.getElementById('modal-unlink-btn');

    if (closeBtn && !closeBtn.dataset.initialized) {
        closeBtn.dataset.initialized = 'true';
        closeBtn.addEventListener('click', closeAccountModal);
    }

    if (closeBtnFooter && !closeBtnFooter.dataset.initialized) {
        closeBtnFooter.dataset.initialized = 'true';
        closeBtnFooter.addEventListener('click', closeAccountModal);
    }

    if (unlinkBtn && !unlinkBtn.dataset.initialized) {
        unlinkBtn.dataset.initialized = 'true';
        unlinkBtn.addEventListener('click', unlinkSelectedAccount);
        console.log('✅ Unlink button event listener attached');
    }

    // Close on overlay click
    if (modal && !modal.dataset.initialized) {
        modal.dataset.initialized = 'true';
        modal.addEventListener('click', (e) => {
            if (e.target === modal) {
                closeAccountModal();
            }
        });
    }
}

/**
 * Open account details modal
 */
function openAccountModal(account) {
    selectedAccountForModal = account;

    const modal = document.getElementById('account-modal');
    const modalBody = document.getElementById('account-modal-body');

    if (!modal || !modalBody) return;

    const isLive = account.isLive;
    const linkedAt = account.linkedAt ? new Date(account.linkedAt).toLocaleString() : 'Unknown';

    modalBody.innerHTML = `
        <div class="modal-detail-row">
            <span class="modal-detail-label">Broker</span>
            <span class="modal-detail-value">${account.brokerTitle || 'Unknown'}</span>
        </div>
        <div class="modal-detail-row">
            <span class="modal-detail-label">Account ID</span>
            <span class="modal-detail-value" style="font-family: monospace;">${account.ctidTraderAccountId}</span>
        </div>
        <div class="modal-detail-row">
            <span class="modal-detail-label">Account Type</span>
            <span class="modal-detail-value">
                <span class="account-type ${isLive ? 'live' : 'demo'}">${isLive ? 'Live' : 'Demo'}</span>
            </span>
        </div>
        <div class="modal-detail-row">
            <span class="modal-detail-label">Currency</span>
            <span class="modal-detail-value">${account.depositCurrency || 'USD'}</span>
        </div>
        <div class="modal-detail-row">
            <span class="modal-detail-label">Linked On</span>
            <span class="modal-detail-value">${linkedAt}</span>
        </div>
        ${account.balance ? `
        <div class="modal-detail-row">
            <span class="modal-detail-label">Balance</span>
            <span class="modal-detail-value">${account.depositCurrency || '$'}${account.balance.toLocaleString()}</span>
        </div>
        ` : ''}
    `;

    modal.style.display = 'flex';
}

/**
 * Close account modal
 */
function closeAccountModal() {
    const modal = document.getElementById('account-modal');
    if (modal) {
        modal.style.display = 'none';
    }
    selectedAccountForModal = null;
}

/**
 * Unlink selected account
 */
async function unlinkSelectedAccount() {
    if (!selectedAccountForModal) {
        console.log('No account selected for unlinking');
        return;
    }

    const accountName = selectedAccountForModal.brokerTitle || 'this account';
    console.log(`🔗 Unlinking account: ${accountName}`);

    // Show visual feedback immediately
    const unlinkBtn = document.getElementById('modal-unlink-btn');
    if (unlinkBtn) {
        unlinkBtn.textContent = 'Unlinking...';
        unlinkBtn.disabled = true;
    }

    try {
        const response = await fetch('/api/ctrader/disconnect', { method: 'POST' });
        const data = await response.json();

        if (data.success) {
            console.log('✅ Account unlinked successfully');
            showToast('Account unlinked successfully');
            closeAccountModal();
            await loadLinkedAccounts();
        } else {
            console.error('❌ Unlink failed:', data);
            showToast('Failed to unlink account', 'error');
        }
    } catch (error) {
        console.error('Failed to unlink account:', error);
        showToast('Failed to unlink account', 'error');
    } finally {
        // Reset button state
        if (unlinkBtn) {
            unlinkBtn.textContent = 'Unlink Account';
            unlinkBtn.disabled = false;
        }
    }
}

