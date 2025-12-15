/**
 * Indicators API Client
 * JavaScript client for calling Python backend indicators API
 * Replaces local JS modules with backend API calls
 */

const INDICATORS_API_BASE = 'http://localhost:8000/api/indicators';

/**
 * Detect swing structure from chart data using Python backend
 * @param {Object} chartData - Chart data with x, open, high, low, close, volume arrays
 * @param {string} timeframe - Current timeframe (1m, 5m, 1h, etc.)
 * @param {boolean} isHigherTF - Whether this is a higher timeframe (for uppercase labels)
 * @param {number} sensitivityFactor - Optional sensitivity multiplier (default: 1.0)
 * @returns {Promise<Array>} Array of swing objects with structure, BOS, CHOCH markers
 */
async function detectSwingStructure(chartData, timeframe, isHigherTF = false, sensitivityFactor = 1.0) {
    try {
        const response = await fetch(`${INDICATORS_API_BASE}/swing-detection`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify({
                chartData: {
                    x: chartData.x,
                    open: chartData.open,
                    high: chartData.high,
                    low: chartData.low,
                    close: chartData.close,
                    volume: chartData.volume || []
                },
                timeframe: timeframe,
                isHigherTF: isHigherTF,
                sensitivityFactor: sensitivityFactor
            })
        });

        if (!response.ok) {
            const error = await response.json();
            throw new Error(`Swing detection failed: ${error.detail || response.statusText}`);
        }

        const swings = await response.json();
        
        // Convert ISO timestamp strings back to Date objects if needed
        return swings.map(swing => {
            if (typeof swing.timestamp === 'string') {
                swing.timestamp = new Date(swing.timestamp);
            }
            return swing;
        });
    } catch (error) {
        console.error('❌ Error detecting swings:', error);
        throw error;
    }
}

/**
 * Detect market phases from swing points using Python backend
 * @param {Array} swings - Array of swing objects with type, price, timestamp, and optional BOS
 * @param {Object} options - Optional configuration object
 * @param {number} options.rangeThresholdPercent - Base threshold percentage for sideways detection (default: 5.0)
 * @param {number} options.windowSize - Sliding window size for phase detection (default: 7)
 * @returns {Promise<Array>} Array of phase objects with type, startIndex, endIndex, confidence
 */
async function detectMarketPhases(swings, chartData = null, options = {}) {
    try {
        // Prepare swings for API (ensure timestamps are strings if they're Date objects)
        const swingsForAPI = swings.map((swing, idx) => {
            const swingCopy = {
                index: swing.index !== undefined ? swing.index : idx,
                type: swing.type,
                price: swing.price,
                timestamp: swing.timestamp instanceof Date 
                    ? swing.timestamp.toISOString() 
                    : swing.timestamp,
                volume: swing.volume || 0,
                bos: swing.bos || swing.BOS || false,
                BOS: swing.bos || swing.BOS || false,
                choch: swing.choch || false,
                structure: swing.structure || null
            };
            return swingCopy;
        });

        // Prepare chart data if provided
        let chartDataForAPI = null;
        if (chartData) {
            chartDataForAPI = {
                x: chartData.x || [],
                open: chartData.open || [],
                high: chartData.high || [],
                low: chartData.low || [],
                close: chartData.close || [],
                volume: chartData.volume || []
            };
        }

        const response = await fetch(`${INDICATORS_API_BASE}/phase-detection`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify({
                swings: swingsForAPI,
                chartData: chartDataForAPI,
                options: options
            })
        });

        if (!response.ok) {
            const error = await response.json();
            throw new Error(`Phase detection failed: ${error.detail || response.statusText}`);
        }

        const phases = await response.json();
        return phases;
    } catch (error) {
        console.error('❌ Error detecting phases:', error);
        throw error;
    }
}

/**
 * Detect momentum from candlestick data using Python backend
 * @param {Object} chartData - Chart data with x, open, high, low, close, volume arrays
 * @param {Object} options - Optional configuration
 * @param {number} options.lookback - Lookback period (default: 5)
 * @param {number} options.momentum_threshold - Momentum threshold (optional)
 * @param {number} options.neutral_threshold - Neutral threshold (optional)
 * @param {boolean} options.use_adaptive_thresholds - Use adaptive thresholds (default: true)
 * @param {number} options.min_score - Minimum score to highlight (default: 0.3)
 * @returns {Promise<Array>} Array of momentum objects with index, direction, score, etc.
 */
async function detectMomentum(chartData, options = {}) {
    try {
        const response = await fetch(`${INDICATORS_API_BASE}/momentum-detection`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify({
                chartData: {
                    x: chartData.x || [],
                    open: chartData.open || [],
                    high: chartData.high || [],
                    low: chartData.low || [],
                    close: chartData.close || [],
                    volume: chartData.volume || []
                },
                lookback: options.lookback || 5,
                momentum_threshold: options.momentum_threshold,
                neutral_threshold: options.neutral_threshold,
                use_adaptive_thresholds: options.use_adaptive_thresholds !== false,
                min_score: options.min_score || 0.3
            })
        });

        if (!response.ok) {
            if (response.status === 404) {
                throw new Error(`Momentum detection endpoint not found. Please restart the backend server to register the new endpoint.`);
            }
            const error = await response.json();
            throw new Error(`Momentum detection failed: ${error.detail || response.statusText}`);
        }

        const momentum = await response.json();
        
        // Convert ISO timestamp strings back to Date objects if needed
        return momentum.map(m => {
            if (typeof m.timestamp === 'string') {
                m.timestamp = new Date(m.timestamp);
            }
            return m;
        });
    } catch (error) {
        console.error('❌ Error detecting momentum:', error);
        throw error;
    }
}

/**
 * Detect volume patterns from candlestick data using Python backend
 * @param {Object} chartData - Chart data with x, open, high, low, close, volume arrays
 * @param {Object} options - Optional configuration
 * @param {number} options.lookback - Lookback period (default: 5)
 * @param {number} options.volume_threshold - Volume threshold (optional)
 * @param {number} options.neutral_threshold - Neutral threshold (optional)
 * @param {boolean} options.use_adaptive_thresholds - Use adaptive thresholds (default: true)
 * @param {boolean} options.use_percentile_thresholds - Use percentile thresholds (default: false)
 * @param {number} options.min_score - Minimum score to highlight (default: 0.3)
 * @param {number} options.min_volume_ratio - Minimum volume ratio to average (default: 1.2)
 * @returns {Promise<Array>} Array of volume objects with index, direction, score, volumeRatio, etc.
 */
async function detectVolume(chartData, options = {}) {
    try {
        const response = await fetch(`${INDICATORS_API_BASE}/volume-detection`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify({
                chartData: {
                    x: chartData.x || [],
                    open: chartData.open || [],
                    high: chartData.high || [],
                    low: chartData.low || [],
                    close: chartData.close || [],
                    volume: chartData.volume || []
                },
                lookback: options.lookback || 5,
                volume_threshold: options.volume_threshold,
                neutral_threshold: options.neutral_threshold,
                use_adaptive_thresholds: options.use_adaptive_thresholds !== false,
                use_percentile_thresholds: options.use_percentile_thresholds || false,
                min_score: options.min_score || 0.3,
                min_volume_ratio: options.min_volume_ratio || 1.2
            })
        });

        if (!response.ok) {
            if (response.status === 404) {
                throw new Error(`Volume detection endpoint not found. Please restart the backend server to register the new endpoint.`);
            }
            const error = await response.json();
            throw new Error(`Volume detection failed: ${error.detail || response.statusText}`);
        }

        const volume = await response.json();
        
        // Convert ISO timestamp strings back to Date objects if needed
        return volume.map(v => {
            if (typeof v.timestamp === 'string') {
                v.timestamp = new Date(v.timestamp);
            }
            return v;
        });
    } catch (error) {
        console.error('❌ Error detecting volume:', error);
        throw error;
    }
}

/**
 * Check if indicators API is available
 * @returns {Promise<boolean>} True if API is available
 */
async function checkIndicatorsAPI() {
    try {
        const response = await fetch(`${INDICATORS_API_BASE}/health`);
        return response.ok;
    } catch (error) {
        console.warn('⚠️ Indicators API not available:', error);
        return false;
    }
}

