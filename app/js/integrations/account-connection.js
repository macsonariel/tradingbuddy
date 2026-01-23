/**
 * cTrader Account Connection Module
 * 
 * Handles OAuth flow and account management for cTrader integration.
 * Provides UI components for connecting, viewing, and managing trading accounts.
 */

class CTraderConnection {
    constructor() {
        this.connected = false;
        this.accounts = [];
        this.activeAccount = null;
        this.statusPollInterval = null;

        // DOM elements (will be initialized on mount)
        this.container = null;
        this.statusIndicator = null;
        this.accountSelector = null;

        // Bind methods
        this.handleOAuthMessage = this.handleOAuthMessage.bind(this);

        // Listen for OAuth popup messages
        window.addEventListener('message', this.handleOAuthMessage);
    }

    // =========================================================================
    // Initialization
    // =========================================================================

    /**
     * Initialize the connection module and check existing status
     */
    async init() {
        // First try to load persisted accounts from Firebase
        const hasLinkedAccounts = await this.loadLinkedAccounts();

        if (hasLinkedAccounts) {
            // Update UI with persisted data
            this.updateUI();
        }

        // Then check live status (may update accounts)
        await this.checkStatus();
        this.startStatusPolling();
    }

    /**
     * Mount UI components to the dashboard
     * @param {string} containerId - ID of container element
     */
    mount(containerId) {
        const container = document.getElementById(containerId);
        if (!container) {
            console.warn('CTraderConnection: Container not found:', containerId);
            return;
        }

        this.container = container;
        this.render();
    }

    /**
     * Create and inject the connection button into the dashboard header
     */
    injectHeaderButton() {
        // Find the dashboard header
        const header = document.querySelector('.dashboard-header, .chart-header, header');
        if (!header) {
            console.warn('CTraderConnection: Could not find header element');
            return;
        }

        // Create connection button container
        const buttonContainer = document.createElement('div');
        buttonContainer.id = 'ctrader-connection-container';
        buttonContainer.innerHTML = this.getHeaderButtonHTML();

        // Insert into header
        header.appendChild(buttonContainer);
        this.container = buttonContainer;

        // Bind events
        this.bindEvents();
    }

    // =========================================================================
    // API Methods
    // =========================================================================

    /**
     * Check current connection status
     */
    async checkStatus() {
        try {
            const response = await fetch('/api/ctrader/status');
            const status = await response.json();

            this.connected = status.connected && status.authenticated;

            if (this.connected && status.account_count > 0) {
                await this.fetchAccounts();
            }

            this.updateUI();
        } catch (error) {
            console.error('Failed to check cTrader status:', error);
            this.connected = false;
            this.updateUI();
        }
    }

    /**
     * Fetch connected accounts
     */
    async fetchAccounts() {
        try {
            const response = await fetch('/api/ctrader/accounts');
            if (response.ok) {
                this.accounts = await response.json();
                if (this.accounts.length > 0 && !this.activeAccount) {
                    this.activeAccount = this.accounts[0];
                }
            }
        } catch (error) {
            console.error('Failed to fetch accounts:', error);
        }
    }

    /**
     * Load linked accounts from Firebase (persisted data)
     * This allows account data to persist after page refresh
     */
    async loadLinkedAccounts() {
        try {
            const response = await fetch('/api/ctrader/accounts/linked');
            if (response.ok) {
                const data = await response.json();

                if (data.success && data.accounts && data.accounts.length > 0) {
                    // Map Firebase account format to expected format
                    this.accounts = data.accounts.map(acc => ({
                        ctid_trader_account_id: acc.ctidTraderAccountId,
                        broker_title: acc.brokerTitle,
                        broker_name: acc.brokerName,
                        is_live: acc.isLive,
                        deposit_currency: acc.depositCurrency,
                        balance: acc.balance,
                        equity: acc.equity,
                        linked_at: acc.linkedAt,
                    }));

                    // Set active account if not already set
                    if (this.accounts.length > 0 && !this.activeAccount) {
                        this.activeAccount = this.accounts[0];
                    }

                    this.connected = data.connected || data.hasTokens;

                    console.log(`✅ Loaded ${this.accounts.length} linked account(s) from Firebase`);
                    return true;
                }
            }
        } catch (error) {
            console.error('Failed to load linked accounts:', error);
        }
        return false;
    }

    /**
     * Get detailed account info including balance
     * @param {number} accountId 
     */
    async getAccountDetails(accountId) {
        try {
            const response = await fetch(`/api/ctrader/accounts/${accountId}`);
            if (response.ok) {
                return await response.json();
            }
        } catch (error) {
            console.error('Failed to get account details:', error);
        }
        return null;
    }

    /**
     * Initiate OAuth connection flow (with privacy consent)
     * @param {string} hostType - 'demo' or 'live'
     */
    async connect(hostType = 'demo') {
        // Check if consent was already given in this session
        const consentGiven = sessionStorage.getItem('ctrader_consent_given');

        if (!consentGiven) {
            // Show privacy consent modal first
            const consented = await this.showPrivacyConsent();
            if (!consented) {
                return; // User declined
            }
            sessionStorage.setItem('ctrader_consent_given', 'true');
        }

        // Proceed with OAuth
        await this.startOAuthFlow(hostType);
    }

    /**
     * Show privacy consent modal
     * @returns {Promise<boolean>} Whether user consented
     */
    showPrivacyConsent() {
        return new Promise((resolve) => {
            // Create modal overlay
            const overlay = document.createElement('div');
            overlay.className = 'privacy-consent-overlay';
            overlay.innerHTML = `
                <div class="privacy-consent-modal">
                    <div class="consent-header">
                        <span class="consent-icon">🔒</span>
                        <h2>Connect Your Trading Account</h2>
                    </div>
                    
                    <div class="consent-body">
                        <p class="consent-intro">
                            By connecting your cTrader account, you authorize TradingBuddy to access your trading data.
                        </p>
                        
                        <div class="consent-section">
                            <h3>📊 Data We Access</h3>
                            <ul>
                                <li>Account balance and equity</li>
                                <li>Historical trades and positions</li>
                                <li>Trading performance metrics</li>
                            </ul>
                        </div>
                        
                        <div class="consent-section">
                            <h3>🎯 How We Use Your Data</h3>
                            <ul>
                                <li>Analyze your trading patterns and behavior</li>
                                <li>Identify areas for improvement</li>
                                <li>Recommend personalized learning content</li>
                                <li>Track your progress over time</li>
                            </ul>
                        </div>
                        
                        <div class="consent-section privacy">
                            <h3>🛡️ Your Privacy</h3>
                            <ul>
                                <li>Your data is stored securely and encrypted</li>
                                <li>We never share your data with third parties</li>
                                <li>You can disconnect and delete your data anytime</li>
                                <li>We only access read-only data (no trading actions)</li>
                            </ul>
                        </div>
                    </div>
                    
                    <div class="consent-footer">
                        <button class="consent-btn decline" id="consent-decline">
                            Cancel
                        </button>
                        <button class="consent-btn accept" id="consent-accept">
                            I Understand & Consent
                        </button>
                    </div>
                </div>
            `;

            document.body.appendChild(overlay);

            // Add animation
            requestAnimationFrame(() => {
                overlay.classList.add('visible');
            });

            // Handle buttons
            const acceptBtn = overlay.querySelector('#consent-accept');
            const declineBtn = overlay.querySelector('#consent-decline');

            const cleanup = (result) => {
                overlay.classList.remove('visible');
                setTimeout(() => overlay.remove(), 300);
                resolve(result);
            };

            acceptBtn.addEventListener('click', () => cleanup(true));
            declineBtn.addEventListener('click', () => cleanup(false));

            // Close on overlay click
            overlay.addEventListener('click', (e) => {
                if (e.target === overlay) cleanup(false);
            });

            // Close on Escape key
            const handleEscape = (e) => {
                if (e.key === 'Escape') {
                    cleanup(false);
                    document.removeEventListener('keydown', handleEscape);
                }
            };
            document.addEventListener('keydown', handleEscape);
        });
    }

    /**
     * Start the actual OAuth flow
     * @param {string} hostType - 'demo' or 'live'
     */
    async startOAuthFlow(hostType) {
        try {
            // Get auth URL from backend
            const response = await fetch(`/api/ctrader/auth?host_type=${hostType}`);
            const data = await response.json();

            if (data.auth_url) {
                // Open OAuth popup
                const popup = window.open(
                    data.auth_url,
                    'cTrader Authorization',
                    'width=600,height=700,menubar=no,toolbar=no,location=yes'
                );

                // Store popup reference for cleanup
                this._authPopup = popup;
            }
        } catch (error) {
            console.error('Failed to initiate cTrader auth:', error);
            this.showError('Failed to connect. Please try again.');
        }
    }

    /**
     * Disconnect from cTrader
     */
    async disconnect() {
        try {
            await fetch('/api/ctrader/disconnect', { method: 'POST' });
            this.connected = false;
            this.accounts = [];
            this.activeAccount = null;
            this.updateUI();
        } catch (error) {
            console.error('Failed to disconnect:', error);
        }
    }

    /**
     * Activate demo mode with sample data (no OAuth required)
     */
    async activateDemoMode() {
        try {
            const response = await fetch('/api/ctrader/demo/activate', { method: 'POST' });
            const data = await response.json();

            if (data.success) {
                this.connected = true;
                this.accounts = [data.account];
                this.activeAccount = data.account;
                this.updateUI();
                this.showSuccess('Demo mode activated! Using sample trading data.');
            } else {
                this.showError('Failed to activate demo mode.');
            }
        } catch (error) {
            console.error('Failed to activate demo mode:', error);
            this.showError('Failed to activate demo mode.');
        }
    }

    // =========================================================================
    // Event Handlers
    // =========================================================================

    /**
     * Handle OAuth popup message
     */
    async handleOAuthMessage(event) {
        if (event.data && event.data.type === 'ctrader-auth') {
            if (event.data.success) {
                // Reload accounts from Firebase to get persisted data
                const loaded = await this.loadLinkedAccounts();

                if (!loaded) {
                    // Fallback to accounts from event if Firebase load failed
                    this.connected = true;
                    this.accounts = event.data.accounts || [];
                    if (this.accounts.length > 0) {
                        this.activeAccount = this.accounts[0];
                    }
                }

                this.updateUI();
                this.showSuccess('Successfully connected to cTrader!');

                // Dispatch event to notify dashboard to reload
                window.dispatchEvent(new CustomEvent('ctrader-accounts-updated', {
                    detail: {
                        accounts: this.accounts,
                        activeAccount: this.activeAccount
                    }
                }));
            } else {
                this.showError(event.data.error || 'Connection failed');
            }

            // Close popup if still open
            if (this._authPopup && !this._authPopup.closed) {
                this._authPopup.close();
            }
        }
    }

    /**
     * Handle account selection change
     */
    async handleAccountChange(accountId) {
        const account = this.accounts.find(a => a.ctid_trader_account_id === accountId);
        if (account) {
            this.activeAccount = account;

            // Fetch detailed info
            const details = await this.getAccountDetails(accountId);
            if (details) {
                this.activeAccount = details;
            }

            this.updateUI();

            // Dispatch event for other components
            window.dispatchEvent(new CustomEvent('ctrader-account-changed', {
                detail: { account: this.activeAccount }
            }));
        }
    }

    // =========================================================================
    // UI Rendering
    // =========================================================================

    /**
     * Render the connection UI
     */
    render() {
        if (!this.container) return;

        this.container.innerHTML = this.connected
            ? this.getConnectedHTML()
            : this.getDisconnectedHTML();

        this.bindEvents();
    }

    /**
     * Update UI based on current state
     */
    updateUI() {
        this.render();
    }

    /**
     * Get HTML for header button (compact)
     */
    getHeaderButtonHTML() {
        if (this.connected && this.activeAccount) {
            const currency = this.activeAccount.deposit_currency || 'USD';
            const balance = this.activeAccount.balance
                ? this.activeAccount.balance.toLocaleString('en-US', { minimumFractionDigits: 2 })
                : '--';

            return `
                <div class="ctrader-connected">
                    <div class="ctrader-status-dot connected"></div>
                    <div class="ctrader-account-info">
                        <span class="ctrader-balance">${currency} ${balance}</span>
                        <span class="ctrader-broker">${this.activeAccount.broker_title || 'cTrader'}</span>
                    </div>
                    <button class="ctrader-menu-btn" id="ctrader-menu-toggle">
                        <svg width="16" height="16" viewBox="0 0 16 16" fill="currentColor">
                            <circle cx="8" cy="3" r="1.5"/>
                            <circle cx="8" cy="8" r="1.5"/>
                            <circle cx="8" cy="13" r="1.5"/>
                        </svg>
                    </button>
                    <div class="ctrader-dropdown" id="ctrader-dropdown">
                        ${this.getAccountSelectorHTML()}
                        <div class="ctrader-dropdown-divider"></div>
                        <button class="ctrader-dropdown-item" id="ctrader-refresh">
                            <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                                <path d="M21 12a9 9 0 11-9-9c2.52 0 4.93 1 6.74 2.74L21 8"/>
                                <path d="M21 3v5h-5"/>
                            </svg>
                            Refresh
                        </button>
                        <button class="ctrader-dropdown-item danger" id="ctrader-disconnect">
                            <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                                <path d="M9 21H5a2 2 0 01-2-2V5a2 2 0 012-2h4"/>
                                <polyline points="16,17 21,12 16,7"/>
                                <line x1="21" y1="12" x2="9" y2="12"/>
                            </svg>
                            Disconnect
                        </button>
                    </div>
                </div>
            `;
        }

        return `
            <button class="ctrader-connect-btn" id="ctrader-connect">
                <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                    <path d="M15 3h4a2 2 0 012 2v14a2 2 0 01-2 2h-4"/>
                    <polyline points="10,17 15,12 10,7"/>
                    <line x1="15" y1="12" x2="3" y2="12"/>
                </svg>
                Connect Account
            </button>
        `;
    }

    /**
     * Get connected state HTML
     */
    getConnectedHTML() {
        return this.getHeaderButtonHTML();
    }

    /**
     * Get disconnected state HTML
     */
    getDisconnectedHTML() {
        return `
            <div class="ctrader-disconnected">
                <p class="ctrader-promo">Connect your cTrader account to access real account data</p>
                <div class="ctrader-connect-options">
                    <button class="ctrader-connect-btn primary" id="ctrader-connect-demo">
                        Connect Demo Account
                    </button>
                    <button class="ctrader-connect-btn secondary" id="ctrader-connect-live">
                        Connect Live Account
                    </button>
                </div>
                <div class="ctrader-divider">or</div>
                <button class="ctrader-sample-btn" id="ctrader-use-sample">
                    🎮 Use Sample Data (for testing)
                </button>
            </div>
        `;
    }

    /**
     * Get account selector dropdown HTML
     */
    getAccountSelectorHTML() {
        if (this.accounts.length <= 1) return '';

        return `
            <div class="ctrader-account-selector">
                <label>Switch Account:</label>
                <select id="ctrader-account-select">
                    ${this.accounts.map(acc => `
                        <option value="${acc.ctid_trader_account_id}" 
                                ${this.activeAccount?.ctid_trader_account_id === acc.ctid_trader_account_id ? 'selected' : ''}>
                            ${acc.broker_title || 'Account'} ${acc.is_live ? '(Live)' : '(Demo)'}
                        </option>
                    `).join('')}
                </select>
            </div>
        `;
    }

    /**
     * Bind event listeners
     */
    bindEvents() {
        if (!this.container) return;

        // Connect button (single)
        const connectBtn = this.container.querySelector('#ctrader-connect');
        if (connectBtn) {
            connectBtn.addEventListener('click', () => this.connect('demo'));
        }

        // Connect demo button
        const connectDemoBtn = this.container.querySelector('#ctrader-connect-demo');
        if (connectDemoBtn) {
            connectDemoBtn.addEventListener('click', () => this.connect('demo'));
        }

        // Connect live button
        const connectLiveBtn = this.container.querySelector('#ctrader-connect-live');
        if (connectLiveBtn) {
            connectLiveBtn.addEventListener('click', () => this.connect('live'));
        }

        // Use sample data button (activates demo mode)
        const useSampleBtn = this.container.querySelector('#ctrader-use-sample');
        if (useSampleBtn) {
            useSampleBtn.addEventListener('click', () => this.activateDemoMode());
        }

        // Menu toggle
        const menuToggle = this.container.querySelector('#ctrader-menu-toggle');
        const dropdown = this.container.querySelector('#ctrader-dropdown');
        if (menuToggle && dropdown) {
            menuToggle.addEventListener('click', (e) => {
                e.stopPropagation();
                dropdown.classList.toggle('visible');
            });

            // Close on outside click
            document.addEventListener('click', () => {
                dropdown.classList.remove('visible');
            });
        }

        // Refresh button
        const refreshBtn = this.container.querySelector('#ctrader-refresh');
        if (refreshBtn) {
            refreshBtn.addEventListener('click', async () => {
                await this.checkStatus();
                if (this.activeAccount) {
                    const details = await this.getAccountDetails(this.activeAccount.ctid_trader_account_id);
                    if (details) {
                        this.activeAccount = details;
                        this.updateUI();
                    }
                }
            });
        }

        // Disconnect button
        const disconnectBtn = this.container.querySelector('#ctrader-disconnect');
        if (disconnectBtn) {
            disconnectBtn.addEventListener('click', () => this.disconnect());
        }

        // Account selector
        const accountSelect = this.container.querySelector('#ctrader-account-select');
        if (accountSelect) {
            accountSelect.addEventListener('change', (e) => {
                this.handleAccountChange(parseInt(e.target.value));
            });
        }
    }

    // =========================================================================
    // Notifications
    // =========================================================================

    showSuccess(message) {
        this.showToast(message, 'success');
    }

    showError(message) {
        this.showToast(message, 'error');
    }

    showToast(message, type = 'info') {
        // Use existing toast system if available
        if (window.showToast) {
            window.showToast(message, type);
            return;
        }

        // Fallback toast
        const toast = document.createElement('div');
        toast.className = `ctrader-toast ${type}`;
        toast.textContent = message;
        document.body.appendChild(toast);

        setTimeout(() => toast.classList.add('visible'), 10);
        setTimeout(() => {
            toast.classList.remove('visible');
            setTimeout(() => toast.remove(), 300);
        }, 3000);
    }

    // =========================================================================
    // Status Polling
    // =========================================================================

    startStatusPolling() {
        // Poll every 60 seconds
        this.statusPollInterval = setInterval(() => {
            this.checkStatus();
        }, 60000);
    }

    stopStatusPolling() {
        if (this.statusPollInterval) {
            clearInterval(this.statusPollInterval);
        }
    }

    // =========================================================================
    // Cleanup
    // =========================================================================

    destroy() {
        window.removeEventListener('message', this.handleOAuthMessage);
        this.stopStatusPolling();
        if (this.container) {
            this.container.innerHTML = '';
        }
    }
}

// Create global instance
window.cTraderConnection = new CTraderConnection();

// Auto-initialize when DOM is ready
document.addEventListener('DOMContentLoaded', () => {
    // Check if we should auto-inject
    if (document.querySelector('[data-ctrader-auto-inject]')) {
        window.cTraderConnection.injectHeaderButton();
        window.cTraderConnection.init();
    }
});

// Export for module usage
if (typeof module !== 'undefined' && module.exports) {
    module.exports = CTraderConnection;
}
