/**
 * Price Action Engine API - Frontend API client
 * 
 * Provides methods to fetch price action analysis from the backend.
 */

const PriceActionAPI = {
    /**
     * Get full analysis
     */
    async getAnalysis(symbol, timeframe, periods = 200) {
        try {
            const response = await fetch(
                `/api/price-action/analyze?symbol=${symbol}&timeframe=${timeframe}&periods=${periods}`
            );
            if (!response.ok) {
                throw new Error(`Price Action API error: ${response.status}`);
            }
            return await response.json();
        } catch (error) {
            console.error('Price Action API fetch error:', error);
            throw error;
        }
    },

    /**
     * Get patterns only
     */
    async getPatterns(symbol, timeframe, periods = 100, patternType = 'all') {
        try {
            const response = await fetch(
                `/api/price-action/patterns?symbol=${symbol}&timeframe=${timeframe}&periods=${periods}&pattern_type=${patternType}`
            );
            if (!response.ok) {
                throw new Error(`Price Action API error: ${response.status}`);
            }
            return await response.json();
        } catch (error) {
            console.error('Price Action API patterns error:', error);
            throw error;
        }
    },

    /**
     * Get interpretation
     */
    async getInterpretation(symbol, timeframe, periods = 100) {
        try {
            const response = await fetch(
                `/api/price-action/interpretation?symbol=${symbol}&timeframe=${timeframe}&periods=${periods}`
            );
            if (!response.ok) {
                throw new Error(`Price Action API error: ${response.status}`);
            }
            return await response.json();
        } catch (error) {
            console.error('Price Action API interpretation error:', error);
            throw error;
        }
    },

    /**
     * Get summary
     */
    async getSummary(symbol, timeframe, periods = 100) {
        try {
            const response = await fetch(
                `/api/price-action/summary?symbol=${symbol}&timeframe=${timeframe}&periods=${periods}`
            );
            if (!response.ok) {
                throw new Error(`Price Action API error: ${response.status}`);
            }
            return await response.json();
        } catch (error) {
            console.error('Price Action API summary error:', error);
            throw error;
        }
    },

    /**
     * Get render data (optimized for D3.js)
     */
    async getRenderData(symbol, timeframe, periods = 200) {
        try {
            const response = await fetch(
                `/api/price-action/render?symbol=${symbol}&timeframe=${timeframe}&periods=${periods}`
            );
            if (!response.ok) {
                throw new Error(`Price Action API error: ${response.status}`);
            }
            return await response.json();
        } catch (error) {
            console.error('Price Action API render error:', error);
            throw error;
        }
    },
};

// Export for use in other modules
if (typeof window !== 'undefined') {
    window.PriceActionAPI = PriceActionAPI;
}

