/**
 * Core Panel
 * 
 * Displays universal market facts (same for all trading concepts).
 * Data comes from Core engine analysis.
 */

const CorePanel = {

    // Store current levels for alerts
    _currentLevels: { high: null, low: null },

    /**
     * Update all core panel sections
     */
    update(data) {
        if (!data) return;

        this._updateStructure(data.structure);
        this._updateLevels(data.levels);
        this._updateLiquidity(data.liquidity);
        this._updateInvalidation(data.invalidation);
        this._updateSummary(data);
        this._addAlertButtons();
    },

    /**
     * Structure section - HTF direction and market state
     */
    _updateStructure(structure) {
        if (!structure) return;

        const directionEl = document.getElementById('coreDirection');
        const stateEl = document.getElementById('coreState');

        if (directionEl) {
            const direction = structure.direction || 'neutral';
            directionEl.textContent = direction.toUpperCase();
            directionEl.className = 'value badge ' + this._getDirectionClass(direction);
        }

        if (stateEl) {
            stateEl.textContent = structure.state || 'unknown';
        }
    },

    /**
     * Key Levels section - protected highs and lows
     */
    _updateLevels(levels) {
        if (!levels) return;

        // Store for alert buttons
        this._currentLevels.high = levels.high;
        this._currentLevels.low = levels.low;

        const highEl = document.getElementById('protectedHigh');
        const lowEl = document.getElementById('protectedLow');

        if (highEl && levels.high) {
            highEl.textContent = this._formatPrice(levels.high);
        }

        if (lowEl && levels.low) {
            lowEl.textContent = this._formatPrice(levels.low);
        }
    },

    /**
     * Liquidity section - buy-side and sell-side pools
     */
    _updateLiquidity(liquidity) {
        if (!liquidity) return;

        const buyEl = document.getElementById('buyLiquidity');
        const sellEl = document.getElementById('sellLiquidity');

        if (buyEl && liquidity.above) {
            const prices = liquidity.above.slice(0, 3).map(p => this._formatPrice(p));
            buyEl.textContent = prices.length > 0 ? prices.join(', ') : 'None';
        }

        if (sellEl && liquidity.below) {
            const prices = liquidity.below.slice(0, 3).map(p => this._formatPrice(p));
            sellEl.textContent = prices.length > 0 ? prices.join(', ') : 'None';
        }
    },

    /**
     * Invalidation section - what breaks the thesis
     */
    _updateInvalidation(invalidation) {
        if (!invalidation) return;

        const priceEl = document.getElementById('invalidationPrice');
        const signalEl = document.getElementById('invalidationSignal');

        if (priceEl && invalidation.price) {
            priceEl.textContent = this._formatPrice(invalidation.price);
        }

        if (signalEl) {
            signalEl.textContent = invalidation.signal || 'Break of structure';
        }
    },

    /**
     * Quick summary bar at bottom
     */
    _updateSummary(data) {
        const summaryEl = document.getElementById('quickSummary');
        if (!summaryEl || !data) return;

        const direction = data.structure?.direction?.toUpperCase() || '--';
        const target = data.levels?.high ? this._formatPrice(data.levels.high) : '--';
        const invalid = data.invalidation?.price ? this._formatPrice(data.invalidation.price) : '--';

        summaryEl.textContent = `📊 ${direction} | 🎯 ${target} | ⚠️ ${invalid}`;
    },

    /**
     * Add one-click alert buttons to key levels
     */
    _addAlertButtons() {
        const keyLevelsSection = document.querySelector('#corePanel .panel-section:nth-child(3)');
        if (!keyLevelsSection) return;

        // Check if buttons already exist
        if (keyLevelsSection.querySelector('.alert-btn')) return;

        // Add alert button to high level row
        const highRow = keyLevelsSection.querySelector('.level-row.resistance');
        if (highRow && this._currentLevels.high) {
            this._appendAlertButton(highRow, this._currentLevels.high, 'high');
        }

        // Add alert button to low level row
        const lowRow = keyLevelsSection.querySelector('.level-row.support');
        if (lowRow && this._currentLevels.low) {
            this._appendAlertButton(lowRow, this._currentLevels.low, 'low');
        }
    },

    /**
     * Append alert button to a level row
     */
    _appendAlertButton(row, price, type) {
        // Remove existing button if any
        const existing = row.querySelector('.alert-btn');
        if (existing) existing.remove();

        const btn = document.createElement('button');
        btn.className = 'alert-btn';
        btn.innerHTML = '🔔';
        btn.title = `Set alert at ${this._formatPrice(price)}`;
        btn.onclick = (e) => {
            e.stopPropagation();
            this._setAlert(price, type);
        };
        row.appendChild(btn);
    },

    /**
     * Set a price alert
     */
    _setAlert(price, type) {
        const symbol = window.PanelController?.symbol || 'BTCUSDT';
        const message = type === 'high'
            ? `Price approaching protected high @ ${this._formatPrice(price)}`
            : `Price approaching protected low @ ${this._formatPrice(price)}`;

        // If AlertSystem exists, use it
        if (typeof AlertSystem !== 'undefined' && AlertSystem.addAlert) {
            AlertSystem.addAlert({
                symbol: symbol,
                price: price,
                condition: type === 'high' ? 'above' : 'below',
                message: message
            });
            this._showToast(`🔔 Alert set at ${this._formatPrice(price)}`, 'success');
        } else {
            // Fallback: Show notification
            this._showToast(`🔔 Alert: ${message}`, 'info');
            console.log('Alert would be set:', { symbol, price, type, message });
        }
    },

    /**
     * Show toast notification
     */
    _showToast(message, type = 'info') {
        // Use global toast if available
        if (typeof showToast === 'function') {
            showToast(message, type);
        } else {
            // Simple fallback
            const toast = document.createElement('div');
            toast.style.cssText = `
                position: fixed;
                bottom: 20px;
                right: 20px;
                background: ${type === 'success' ? '#16a34a' : '#3b82f6'};
                color: white;
                padding: 12px 20px;
                border-radius: 8px;
                font-size: 13px;
                z-index: 10000;
                box-shadow: 0 4px 12px rgba(0,0,0,0.15);
            `;
            toast.textContent = message;
            document.body.appendChild(toast);
            setTimeout(() => toast.remove(), 3000);
        }
    },

    /**
     * Format price for display
     */
    _formatPrice(price) {
        if (typeof price !== 'number') return '--';
        return price.toLocaleString(undefined, {
            minimumFractionDigits: 2,
            maximumFractionDigits: 2
        });
    },

    /**
     * Get CSS class for direction badge
     */
    _getDirectionClass(direction) {
        switch (direction?.toLowerCase()) {
            case 'bullish': return 'bullish';
            case 'bearish': return 'bearish';
            default: return 'neutral';
        }
    }
};

// Export for global access
if (typeof window !== 'undefined') {
    window.CorePanel = CorePanel;
}
