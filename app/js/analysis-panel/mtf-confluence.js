/**
 * MTF Confluence Panel
 * 
 * Displays multi-timeframe alignment without providing trading signals.
 * Shows objective data about direction across timeframes.
 */

const MTFConfluence = {

    // State
    _data: null,
    _loading: false,
    _symbol: 'BTCUSDT',
    _baseTimeframe: '1h',

    /**
     * Initialize the MTF Confluence panel
     */
    init() {
        if (!document.getElementById('mtfConfluenceCard')) {
            this._createDOMStructure();
        }
    },

    /**
     * Set symbol and timeframe for fetching
     */
    setParams(symbol, timeframe) {
        this._symbol = symbol;
        this._baseTimeframe = timeframe;
    },

    /**
     * Create the DOM structure
     */
    _createDOMStructure() {
        const corePanel = document.getElementById('corePanel');
        if (!corePanel) return;

        const card = document.createElement('section');
        card.id = 'mtfConfluenceCard';
        card.className = 'panel-section mtf-confluence-card';
        card.innerHTML = `
            <div class="section-header">
                <span>🔀 MTF CONFLUENCE</span>
            </div>
            <div class="section-content">
                <!-- Timeframe Grid -->
                <div class="mtf-grid" id="mtfGrid">
                    <div class="mtf-item" data-tf="5m">
                        <span class="mtf-label">5m</span>
                        <span class="mtf-indicator loading">⏳</span>
                    </div>
                    <div class="mtf-item" data-tf="15m">
                        <span class="mtf-label">15m</span>
                        <span class="mtf-indicator loading">⏳</span>
                    </div>
                    <div class="mtf-item current" data-tf="1h">
                        <span class="mtf-label">1H</span>
                        <span class="mtf-indicator loading">⏳</span>
                    </div>
                    <div class="mtf-item" data-tf="4h">
                        <span class="mtf-label">4H</span>
                        <span class="mtf-indicator loading">⏳</span>
                    </div>
                    <div class="mtf-item" data-tf="1d">
                        <span class="mtf-label">D</span>
                        <span class="mtf-indicator loading">⏳</span>
                    </div>
                </div>
            </div>
        `;

        // Insert after Trade Checklist if it exists
        const tradeChecklist = document.getElementById('tradeChecklistCard');
        if (tradeChecklist && tradeChecklist.nextSibling) {
            tradeChecklist.parentNode.insertBefore(card, tradeChecklist.nextSibling);
        } else {
            // Insert after market context or at end of core panel
            const marketContext = document.getElementById('marketContextCard');
            if (marketContext && marketContext.nextSibling) {
                marketContext.parentNode.insertBefore(card, marketContext.nextSibling);
            } else {
                corePanel.appendChild(card);
            }
        }
    },

    /**
     * Fetch MTF data from API
     */
    async fetch() {
        if (this._loading) return;
        this._loading = true;

        try {
            const url = `/api/core/mtf-confluence?symbol=${this._symbol}&base_timeframe=${this._baseTimeframe}&periods=100`;
            const response = await fetch(url);

            if (!response.ok) {
                throw new Error(`API error: ${response.status}`);
            }

            const data = await response.json();

            if (data.success) {
                this._data = data;
                this._render(data);
            }

        } catch (error) {
            console.error('MTF Confluence fetch error:', error);
            this._renderError();
        } finally {
            this._loading = false;
        }
    },

    /**
     * Render data to the panel
     */
    _render(data) {
        const grid = document.getElementById('mtfGrid');
        if (!grid) return;

        // Update each timeframe indicator
        data.timeframes.forEach(tf => {
            const item = grid.querySelector(`[data-tf="${tf.timeframe}"]`);
            if (!item) return;

            const indicator = item.querySelector('.mtf-indicator');
            const label = item.querySelector('.mtf-label');

            // Update class for current timeframe
            item.classList.toggle('current', tf.is_current);

            // Set indicator based on direction
            let symbol, colorClass;
            switch (tf.direction) {
                case 'bullish':
                    symbol = '🟢';
                    colorClass = 'bullish';
                    break;
                case 'bearish':
                    symbol = '🔴';
                    colorClass = 'bearish';
                    break;
                case 'neutral':
                    symbol = '🟡';
                    colorClass = 'neutral';
                    break;
                default:
                    symbol = '⚪';
                    colorClass = 'unknown';
            }

            indicator.textContent = symbol;
            indicator.className = `mtf-indicator ${colorClass}`;
            indicator.title = `${tf.timeframe.toUpperCase()}: ${tf.direction} (${tf.state})`;
        });
    },

    /**
     * Render error state
     */
    _renderError() {
        const grid = document.getElementById('mtfGrid');
        if (!grid) return;

        grid.querySelectorAll('.mtf-indicator').forEach(el => {
            el.textContent = '❌';
            el.className = 'mtf-indicator error';
        });

        const alignmentEl = document.getElementById('mtfAlignmentValue');
        if (alignmentEl) {
            alignmentEl.textContent = 'Error loading data';
        }
    },

    /**
     * Update panel with external data (called by PanelController)
     */
    update(coreData) {
        // Update symbol/timeframe from panel controller if available
        if (window.PanelController) {
            this._symbol = window.PanelController.symbol || this._symbol;
            this._baseTimeframe = window.PanelController.timeframe || this._baseTimeframe;
        }

        // Fetch MTF data (this is separate from core data)
        this.fetch();
    }
};

// Export for global access
if (typeof window !== 'undefined') {
    window.MTFConfluence = MTFConfluence;
}
