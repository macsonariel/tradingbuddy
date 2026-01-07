/**
 * Core Panel
 * 
 * Displays universal market facts (same for all trading concepts).
 * Data comes from Core engine analysis.
 */

const CorePanel = {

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
