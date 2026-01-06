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

    /**
     * Fetch importance-filtered elements from 8-layer pipeline
     * Only returns elements that passed the importance scoring filter
     * @param {string} symbol - Trading symbol
     * @param {string} timeframe - Chart timeframe
     * @param {number} periods - Number of candles
     * @returns {Promise<Object>} Importance-filtered data with annotations
     */
    async function getImportant(symbol, timeframe, periods = 100) {
        const url = `${API_BASE}/api/core/analyze-v2?symbol=${symbol}&timeframe=${timeframe}&periods=${periods}`;

        try {
            const response = await fetch(url);
            if (!response.ok) {
                throw new Error(`HTTP ${response.status}: ${response.statusText}`);
            }

            const result = await response.json();

            if (!result.success) {
                throw new Error(result.detail || 'Importance analysis failed');
            }

            // Transform importance data to annotations format
            return transformImportantToAnnotations(result.data);
        } catch (error) {
            console.error('PriceActionAPI.getImportant error:', error);
            throw error;
        }
    }

    /**
     * Transform importance-scored data to annotations format for rendering
     */
    function transformImportantToAnnotations(data) {
        const elements = data.important_elements || [];
        const skeleton = data.skeleton || {};
        const state = data.state || {};

        // Separate elements by type
        const swings = [];
        const structure_breaks = [];
        const protected_levels = [];
        const fvgs = [];
        const chochs = [];

        elements.forEach(e => {
            const type = e.type;
            const visual = e.visual || {};
            const score = e.importance_score;
            const explanation = e.explanation || '';
            const eData = e.data || {};  // Element position data from API

            // Determine color based on type
            const isBullish = type.includes('bullish') || type.includes('low');
            const color = isBullish ? '#22c55e' : '#ef4444';

            // Apply visual hierarchy
            const opacity = visual.opacity || 0.8;
            const thickness = visual.thickness || 2;

            if (type.includes('external_high') || type.includes('external_low')) {
                swings.push({
                    id: eData.id || e.id,
                    kind: eData.kind || (type.includes('high') ? 'high' : 'low'),
                    degree: eData.degree || 'external',
                    price: eData.price || 0,
                    timestamp: eData.timestamp,
                    index: eData.index,
                    label: eData.label,
                    importance_score: score,
                    explanation: explanation,
                    draw: {
                        shape: 'circle',
                        radius: 8,
                        fill: color,
                        stroke: '#ffffff',
                        strokeWidth: 2,
                        opacity: opacity,
                    }
                });
            } else if (type.includes('internal_high') || type.includes('internal_low')) {
                swings.push({
                    id: eData.id || e.id,
                    kind: eData.kind || (type.includes('high') ? 'high' : 'low'),
                    degree: eData.degree || 'internal',
                    price: eData.price || 0,
                    timestamp: eData.timestamp,
                    index: eData.index,
                    label: eData.label,
                    importance_score: score,
                    explanation: explanation,
                    draw: {
                        shape: 'circle',
                        radius: 5,
                        fill: color,
                        stroke: '#ffffff',
                        strokeWidth: 1,
                        opacity: opacity,
                    }
                });
            } else if (type.includes('protected')) {
                protected_levels.push({
                    id: eData.id || e.id,
                    kind: eData.kind || (type.includes('high') ? 'high' : 'low'),
                    price: eData.price || 0,
                    timestamp: eData.timestamp,
                    index: eData.index,
                    importance_score: score,
                    explanation: explanation,
                    draw: {
                        shape: 'line',
                        y: eData.price || 0,
                        color: color,
                        strokeWidth: thickness,
                        dash: visual.style === 'dashed' ? [5, 5] : null,
                        opacity: opacity,
                        label: `Protected ${type.includes('high') ? 'High' : 'Low'}`,
                    }
                });
            } else if (type.includes('structure_break')) {
                structure_breaks.push({
                    id: eData.id || e.id,
                    type: type.includes('bullish') ? 'BOS ↑' : 'BOS ↓',
                    direction: eData.direction || (type.includes('bullish') ? 'up' : 'down'),
                    break_price: eData.price || 0,
                    break_index: eData.index,
                    break_timestamp: eData.timestamp,
                    importance_score: score,
                    explanation: explanation,
                    draw: {
                        shape: 'label',
                        text: type.includes('bullish') ? '🟢 BOS' : '🔴 BOS',
                        fill: color,
                        opacity: opacity,
                    }
                });
            } else if (type.includes('choch')) {
                chochs.push({
                    id: eData.id || e.id,
                    type: type.includes('bullish') ? 'CHoCH ↑' : 'CHoCH ↓',
                    direction: eData.direction || (type.includes('bullish') ? 'up' : 'down'),
                    break_price: eData.price || 0,
                    break_index: eData.index,
                    break_timestamp: eData.timestamp,
                    importance_score: score,
                    explanation: explanation,
                    draw: {
                        shape: 'label',
                        text: type.includes('bullish') ? '🟢⚡CHoCH' : '🔴⚡CHoCH',
                        fill: color,
                        fontSize: 14,
                        fontWeight: 'bold',
                        opacity: 1.0,
                    }
                });
            } else if (type.includes('fvg')) {
                fvgs.push({
                    id: eData.id || e.id,
                    direction: type.includes('bullish') ? 'bullish' : 'bearish',
                    high: eData.high || eData.price,
                    low: eData.low || eData.price,
                    start_index: eData.start_index || eData.index,
                    end_index: eData.end_index,
                    start_timestamp: eData.start_timestamp || eData.timestamp,
                    importance_score: score,
                    explanation: explanation,
                    draw: {
                        shape: 'rect',
                        fill: color,
                        opacity: opacity * 0.3,
                        stroke: color,
                        strokeWidth: 1,
                    }
                });
            }
        });

        return {
            // Important-filtered elements
            swings,
            structure_breaks,
            protected_levels,
            fvgs,
            character_changes: chochs,

            // State info for display
            state: state,
            skeleton: skeleton,

            // Current context
            current_price: data.current_price,
            current_section: data.current_section,

            // Summary
            summary: {
                total_included: elements.length,
                total_excluded: data.summary?.excluded_elements || 0,
                market_state: state.market_state,
                market_bias: state.market_bias,
            }
        };
    }

    // Public API
    return {
        analyze,
        analyzeMTF,
        getSummary,
        getAnnotations,
        getImportant,
        transformToAnnotations,
        transformImportantToAnnotations
    };
})();

// Export for module systems
if (typeof module !== 'undefined' && module.exports) {
    module.exports = PriceActionAPI;
}

