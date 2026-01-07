/**
 * Price Action Engine - API Client
 * Fetches price action analysis data from the backend
 */

const PriceActionAPI = (function () {
    'use strict';

    // API base URL
    const API_BASE = (typeof window !== 'undefined' && window.BACKEND_API_BASE)
        ? window.BACKEND_API_BASE
        : 'http://127.0.0.1:8000';

    /**
     * Fetch single timeframe analysis
     * @param {string} symbol - Trading symbol (e.g., 'BTCUSDT')
     * @param {string} timeframe - Chart timeframe (e.g., '1h', '4h')
     * @param {number} periods - Number of candles to analyze
     * @returns {Promise<Object>} Analysis result with annotations
     */
    async function analyze(symbol, timeframe, periods = 100) {
        const url = `${API_BASE}/api/price-action?symbol=${symbol}&timeframe=${timeframe}&periods=${periods}`;

        try {
            const response = await fetch(url);
            if (!response.ok) {
                throw new Error(`HTTP ${response.status}: ${response.statusText}`);
            }

            const result = await response.json();

            if (!result.success) {
                throw new Error(result.detail || 'Analysis failed');
            }

            return result.data;
        } catch (error) {
            console.error('PriceActionAPI.analyze error:', error);
            throw error;
        }
    }

    /**
     * Fetch multi-timeframe analysis
     * @param {string} symbol - Trading symbol
     * @param {string} htf - Higher timeframe
     * @param {string} ltf - Lower timeframe
     * @param {number} htfPeriods - HTF candle count
     * @param {number} ltfPeriods - LTF candle count
     * @returns {Promise<Object>} MTF analysis result
     */
    async function analyzeMTF(symbol, htf, ltf, htfPeriods = 100, ltfPeriods = 200) {
        const url = `${API_BASE}/api/price-action/mtf?symbol=${symbol}&htf=${htf}&ltf=${ltf}&htf_periods=${htfPeriods}&ltf_periods=${ltfPeriods}`;

        try {
            const response = await fetch(url);
            if (!response.ok) {
                throw new Error(`HTTP ${response.status}: ${response.statusText}`);
            }

            const result = await response.json();

            if (!result.success) {
                throw new Error(result.detail || 'MTF Analysis failed');
            }

            return result.data;
        } catch (error) {
            console.error('PriceActionAPI.analyzeMTF error:', error);
            throw error;
        }
    }

    /**
     * Fetch simplified summary
     * @param {string} symbol - Trading symbol
     * @param {string} timeframe - Chart timeframe
     * @param {number} periods - Number of candles
     * @returns {Promise<Object>} Summary with key metrics
     */
    async function getSummary(symbol, timeframe, periods = 100) {
        const url = `${API_BASE}/api/price-action/summary?symbol=${symbol}&timeframe=${timeframe}&periods=${periods}`;

        try {
            const response = await fetch(url);
            if (!response.ok) {
                throw new Error(`HTTP ${response.status}: ${response.statusText}`);
            }

            const result = await response.json();

            if (!result.success) {
                throw new Error(result.detail || 'Summary failed');
            }

            return result.data;
        } catch (error) {
            console.error('PriceActionAPI.getSummary error:', error);
            throw error;
        }
    }

    /**
     * Fetch annotations for rendering
     * @param {string} symbol - Trading symbol
     * @param {string} timeframe - Chart timeframe
     * @param {number} periods - Number of candles
     * @returns {Promise<Object>} Annotations ready for D3 rendering
     */
    async function getAnnotations(symbol, timeframe, periods = 100) {
        const url = `${API_BASE}/api/price-action/annotations?symbol=${symbol}&timeframe=${timeframe}&periods=${periods}`;

        try {
            const response = await fetch(url);
            if (!response.ok) {
                // Fallback to regular analyze and transform
                const data = await analyze(symbol, timeframe, periods);
                return transformToAnnotations(data);
            }

            const result = await response.json();
            return result.data;
        } catch (error) {
            // Fallback: fetch regular data and use it directly
            const data = await analyze(symbol, timeframe, periods);
            return transformToAnnotations(data);
        }
    }

    /**
     * Transform raw analysis data to annotations format
     * (Used when annotations endpoint is not available)
     */
    function transformToAnnotations(data) {
        return {
            swings: (data.swings || []).map(s => ({
                ...s,
                draw: {
                    shape: 'circle',
                    radius: s.degree === 'internal' ? 4 : 6,
                    fill: s.kind === 'high' ? '#ef4444' : '#22c55e',
                    stroke: '#ffffff',
                    strokeWidth: 1,
                }
            })),
            structure_breaks: (data.structure_breaks || []).map(b => ({
                ...b,
                draw: {
                    shape: 'label',
                    text: b.type,
                    fontSize: 10,
                    fill: b.type === 'BOS'
                        ? (b.direction === 'up' ? '#22c55e' : '#ef4444')
                        : (b.direction === 'up' ? '#3b82f6' : '#f97316'),
                    background: 'rgba(0,0,0,0.7)',
                }
            })),
            protected_levels: (data.protected_levels || []).map(l => ({
                ...l,
                color: l.kind === 'high' ? '#fbbf24' : '#a855f7',
            })),
            ranges: (data.ranges || []).map(r => ({
                ...r,
                draw: {
                    shape: 'rectangle',
                    fill: 'rgba(107, 114, 128, 0.1)',
                    stroke: '#6b7280',
                    strokeWidth: 1,
                    extendRight: r.active,
                }
            })),
            liquidity_pools: (data.liquidity_pools || []).map(p => ({
                ...p,
                color: p.type === 'equal_highs' ? '#ef4444' : '#22c55e',
                draw: {
                    label: p.type === 'equal_highs'
                        ? `EQH ×${p.touch_count}`
                        : `EQL ×${p.touch_count}`,
                }
            })),
            sweeps: data.recent_sweeps || [],
            fvgs: (data.fair_value_gaps || []).map(f => ({
                ...f,
                draw: {
                    shape: 'rectangle',
                    fill: f.direction === 'bullish'
                        ? 'rgba(34, 197, 94, 0.15)'
                        : 'rgba(239, 68, 68, 0.15)',
                    stroke: f.direction === 'bullish' ? '#22c55e' : '#ef4444',
                    strokeWidth: 1,
                    extendRight: !f.filled,
                }
            })),
        };
    }

    // Public API
    return {
        analyze,
        analyzeMTF,
        getSummary,
        getAnnotations,
        transformToAnnotations
    };
})();

// Export for module systems
if (typeof module !== 'undefined' && module.exports) {
    module.exports = PriceActionAPI;
}
