/**
 * SMC Engine - API Client
 * Fetches SMC analysis data from the backend
 */

const SMCAPI = (function () {
    'use strict';

    const API_BASE = (typeof window !== 'undefined' && window.BACKEND_API_BASE)
        ? window.BACKEND_API_BASE
        : 'http://127.0.0.1:8000';

    /**
     * Fetch SMC analysis
     */
    async function analyze(symbol, timeframe, periods = 200) {
        const url = `${API_BASE}/api/smc?symbol=${symbol}&timeframe=${timeframe}&periods=${periods}`;

        try {
            const response = await fetch(url);
            if (!response.ok) throw new Error(`HTTP ${response.status}`);
            const result = await response.json();
            if (!result.success) throw new Error(result.detail || 'Analysis failed');
            return result.data;
        } catch (error) {
            console.error('SMCAPI.analyze error:', error);
            throw error;
        }
    }

    /**
     * Fetch D3-ready annotations
     */
    async function getAnnotations(symbol, timeframe, periods = 200) {
        const url = `${API_BASE}/api/smc/annotations?symbol=${symbol}&timeframe=${timeframe}&periods=${periods}`;

        try {
            const response = await fetch(url);
            if (!response.ok) throw new Error(`HTTP ${response.status}`);
            const result = await response.json();
            return result.data;
        } catch (error) {
            console.error('SMCAPI.getAnnotations error:', error);
            throw error;
        }
    }

    return { analyze, getAnnotations };
})();

if (typeof module !== 'undefined' && module.exports) {
    module.exports = SMCAPI;
}
