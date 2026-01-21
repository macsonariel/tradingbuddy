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
    periods: 400,

    // Chart reference (set by chart component)
    _chart: null,
    _refreshInterval: null,

    /**
     * Initialize the panel controller
     */
    init() {
        this._bindDropdown();
        this._bindChartEvents();

        // Initialize Market Context Card
        if (typeof MarketContextCard !== 'undefined') {
            MarketContextCard.init();
        }

        // Initialize Trade Checklist
        if (typeof TradeChecklist !== 'undefined') {
            TradeChecklist.init();
        }

        // Initialize MTF Confluence
        if (typeof MTFConfluence !== 'undefined') {
            MTFConfluence.init();
        }

        // Initialize Risk Calculator
        if (typeof RiskCalculator !== 'undefined') {
            RiskCalculator.init();
        }

        // Initialize Session Context
        if (typeof SessionContext !== 'undefined') {
            SessionContext.init();
        }

        // Initialize Companion Features (DISABLED - recurring popups)
        // if (typeof NudgeManager !== 'undefined') {
        //     NudgeManager.init();
        // }
        // if (typeof InsightsFeed !== 'undefined') {
        //     InsightsFeed.init();
        // }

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
            // Fetch core summary (used by both Core and Engine panels)
            const coreData = await this._fetchCore();

            // Update Core Panel with structure data
            CorePanel.update(coreData);

            // Update Market Context Card with enriched data
            if (typeof MarketContextCard !== 'undefined') {
                MarketContextCard.update(this._buildContextData(coreData));
            }

            // Update MTF Confluence (fetches its own data)
            if (typeof MTFConfluence !== 'undefined') {
                MTFConfluence.setParams(this.symbol, this.timeframe);
                MTFConfluence.update(coreData);
            }

            // Update Risk Calculator with invalidation data
            if (typeof RiskCalculator !== 'undefined') {
                RiskCalculator.update(coreData);
            }

            // Update Engine Panel with same data (PA uses core data)
            // Future engines may have separate API endpoints
            EnginePanel.update(this.currentEngine, coreData);

            // Update Quick Overview Bento Cards with core data
            if (typeof updateBentoCardsFromCoreData === 'function') {
                updateBentoCardsFromCoreData(coreData);
            }

            // Update Compact Panel with visual zones
            if (typeof CompactPanel !== 'undefined' && CompactPanel.update) {
                CompactPanel.update(coreData);
            }

            // Update Analysis Panel V2 (new redesigned panel + quick strip)
            if (typeof AnalysisPanelV2 !== 'undefined' && AnalysisPanelV2.update) {
                AnalysisPanelV2.update(coreData);
            }

        } catch (error) {
            console.error('❌ Panel refresh failed:', error);
        }
    },

    /**
     * Build context data for Market Context Card from core data
     */
    _buildContextData(coreData) {
        return {
            currentPrice: coreData.current_price,
            structure: coreData.structure,
            levels: coreData.levels,
            rangePosition: {
                percentage: coreData.range_position?.percentage || 50
            },
            lastEvent: coreData.last_event || null,
            fvgs: coreData.fvgs || [],
            liquidity: coreData.liquidity
        };
    },

    /**
     * Fetch only engine data (used when switching tabs)
     */
    async _fetchAndUpdateEngine() {
        try {
            // PA uses core data - just refetch core summary
            const coreData = await this._fetchCore();
            EnginePanel.update(this.currentEngine, coreData);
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
        const data = await resp.json();

        // Log core data summary
        console.log('📊 Core summary loaded:', {
            current_price: data.current_price?.toFixed(2) || 0,
            direction: data.structure?.direction || 'unknown',
            state: data.structure?.state || 'unknown',
            bias: data.structure?.bias || 'neutral',
            bos_count: data.structure_events?.bos_count || 0,
            choch_count: data.structure_events?.choch_count || 0,
            total_swings: data.structure_events?.total_swings || 0,
            moves: data.structure_events?.moves || 0,
            protected_high: data.levels?.high?.toFixed(2) || 0,
            protected_low: data.levels?.low?.toFixed(2) || 0,
            sr_zones: (data.sr_zones?.support?.length || 0) + (data.sr_zones?.resistance?.length || 0),
            fvgs: data.fvgs?.length || 0,
            liquidity_above: data.liquidity?.above?.length || 0,
            liquidity_below: data.liquidity?.below?.length || 0
        });

        return data;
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
