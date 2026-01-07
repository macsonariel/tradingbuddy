/**
 * Panel Controller
 * 
 * Main coordinator for the analysis panel.
 * Manages data flow between Core and Engine panels.
 */

const PanelController = {
    // State
    currentEngine: 'pa',  // 'pa' | 'smc' | 'ict'
    symbol: 'BTCUSDT',
    timeframe: '1h',
    periods: 300,

    // Chart reference (set by chart component)
    _chart: null,
    _refreshInterval: null,

    /**
     * Initialize the panel controller
     */
    init() {
        this._bindDropdown();
        this._bindChartEvents();

        // Load data immediately on init
        this.refresh();

        // Auto-refresh every 30 seconds
        this._refreshInterval = setInterval(() => this.refresh(), 30000);

        console.log('📊 PanelController initialized');
    },

    /**
     * Set chart parameters from the main chart component
     */
    setParams(symbol, timeframe, periods = 100) {
        this.symbol = symbol;
        this.timeframe = timeframe;
        this.periods = periods;
        this.refresh();
    },

    /**
     * Bind engine dropdown events
     */
    _bindDropdown() {
        const trigger = document.getElementById('engineDropdownTrigger');
        const menu = document.getElementById('engineDropdownMenu');
        const searchInput = document.getElementById('engineSearchInput');
        const engineList = document.getElementById('engineList');

        if (!trigger || !menu) return;

        // Toggle dropdown on trigger click
        trigger.addEventListener('click', (e) => {
            e.stopPropagation();
            const isOpen = menu.classList.contains('open');

            if (isOpen) {
                this._closeDropdown();
            } else {
                this._openDropdown();
            }
        });

        // Close dropdown when clicking outside
        document.addEventListener('click', (e) => {
            if (!e.target.closest('.engine-dropdown')) {
                this._closeDropdown();
            }
        });

        // Search functionality
        if (searchInput) {
            searchInput.addEventListener('input', (e) => {
                const query = e.target.value.toLowerCase();
                document.querySelectorAll('.engine-option').forEach(option => {
                    const name = option.dataset.name?.toLowerCase() || '';
                    const engine = option.dataset.engine?.toLowerCase() || '';
                    const matches = name.includes(query) || engine.includes(query);
                    option.classList.toggle('hidden', !matches);
                });
            });

            // Prevent dropdown close when clicking search
            searchInput.addEventListener('click', (e) => e.stopPropagation());
        }

        // Engine option selection
        if (engineList) {
            engineList.addEventListener('click', (e) => {
                const option = e.target.closest('.engine-option');
                if (!option) return;

                const engine = option.dataset.engine;
                const name = option.querySelector('.engine-name')?.textContent || engine;
                const icon = option.querySelector('.engine-icon')?.textContent || '📊';

                // Update selected state
                document.querySelectorAll('.engine-option').forEach(o => o.classList.remove('selected'));
                option.classList.add('selected');

                // Update trigger display
                const triggerEl = document.getElementById('engineDropdownTrigger');
                const selectedEl = triggerEl?.querySelector('.selected-engine');
                if (selectedEl) {
                    selectedEl.querySelector('.engine-icon').textContent = icon;
                    selectedEl.querySelector('.engine-name').textContent = name;
                }

                // Update engine panel header
                const engineHeaderIcon = document.getElementById('engineHeaderIcon');
                const engineHeaderTitle = document.getElementById('engineHeaderTitle');
                if (engineHeaderIcon) engineHeaderIcon.textContent = icon;
                if (engineHeaderTitle) engineHeaderTitle.textContent = `${name} Analysis`;

                // Close dropdown and switch engine
                this._closeDropdown();
                this.switchEngine(engine);
            });
        }
    },

    /**
     * Open dropdown
     */
    _openDropdown() {
        const trigger = document.getElementById('engineDropdownTrigger');
        const menu = document.getElementById('engineDropdownMenu');
        const searchInput = document.getElementById('engineSearchInput');

        trigger?.classList.add('open');
        menu?.classList.add('open');

        // Focus search input
        setTimeout(() => searchInput?.focus(), 50);
    },

    /**
     * Close dropdown
     */
    _closeDropdown() {
        const trigger = document.getElementById('engineDropdownTrigger');
        const menu = document.getElementById('engineDropdownMenu');
        const searchInput = document.getElementById('engineSearchInput');

        trigger?.classList.remove('open');
        menu?.classList.remove('open');

        // Clear search
        if (searchInput) searchInput.value = '';
        document.querySelectorAll('.engine-option').forEach(o => o.classList.remove('hidden'));
    },

    /**
     * Listen for chart updates - both custom events and direct DOM changes
     * Uses event delegation since selects are loaded dynamically in fragment
     */
    _bindChartEvents() {
        // Listen for custom chart events
        window.addEventListener('chartUpdated', (e) => {
            if (e.detail) {
                this.symbol = e.detail.symbol || this.symbol;
                this.timeframe = e.detail.timeframe || this.timeframe;
                this.refresh();
            }
        });

        // Event delegation on document body for dynamically loaded selects
        document.body.addEventListener('change', (e) => {
            if (e.target.id === 'symbolSelect') {
                this.symbol = e.target.value;
                console.log('📊 Symbol changed:', this.symbol);
                this.refresh();
            } else if (e.target.id === 'timeframeSelect') {
                this.timeframe = e.target.value;
                console.log('📊 Timeframe changed:', this.timeframe);
                this.refresh();
            }
        });
    },

    /**
     * Switch active engine tab
     */
    switchEngine(engine) {
        this.currentEngine = engine;
        EnginePanel.switchTo(engine);
        this._fetchAndUpdateEngine();
    },

    /**
     * Full refresh - fetch all data and update panels
     */
    async refresh() {
        try {
            const [coreData, engineData] = await Promise.all([
                this._fetchCore(),
                this._fetchEngine(this.currentEngine)
            ]);

            CorePanel.update(coreData);
            EnginePanel.update(this.currentEngine, engineData);

        } catch (error) {
            console.error('❌ Panel refresh failed:', error);
        }
    },

    /**
     * Fetch only engine data (used when switching tabs)
     */
    async _fetchAndUpdateEngine() {
        try {
            const engineData = await this._fetchEngine(this.currentEngine);
            EnginePanel.update(this.currentEngine, engineData);
        } catch (error) {
            console.error('❌ Engine data fetch failed:', error);
        }
    },

    /**
     * Fetch core analysis data
     */
    async _fetchCore() {
        const url = `/api/core/summary?symbol=${this.symbol}&timeframe=${this.timeframe}&periods=${this.periods}`;
        const resp = await fetch(url);
        if (!resp.ok) throw new Error(`Core API error: ${resp.status}`);
        return resp.json();
    },

    /**
     * Fetch engine-specific interpretation data
     * NOTE: Interpretation endpoints not yet implemented - returning empty
     */
    async _fetchEngine(engine) {
        // Interpretation endpoints not yet implemented - skip API call
        // These would be: /api/price-action/interpretation, /api/smc/interpretation
        return {};
    },

    /**
     * Cleanup
     */
    destroy() {
        if (this._refreshInterval) {
            clearInterval(this._refreshInterval);
        }
    }
};

// Initialize on DOM ready
document.addEventListener('DOMContentLoaded', () => {
    PanelController.init();
});

// Export for global access
if (typeof window !== 'undefined') {
    window.PanelController = PanelController;
}
