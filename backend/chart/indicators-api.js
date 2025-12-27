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
async function evaluateSwingsWithQuality(chartData, timeframe, isHigherTF = false, sensitivityFactor = 1.0) {
    try {
        const response = await fetch(`${INDICATORS_API_BASE}/swing-evaluation`, {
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
                sensitivityFactor: sensitivityFactor,
                detectMicro: false
            })
        });

        if (!response.ok) {
            const error = await response.json();
            throw new Error(`Swing evaluation failed: ${error.detail || response.statusText}`);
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
        console.error('❌ Error evaluating swings:', error);
        if (error.message && error.message.includes('Failed to fetch')) {
            throw new Error('Cannot connect to backend server. Please make sure the backend server is running on http://localhost:8000.');
        }
        throw error;
    }
}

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
        if (error.message && error.message.includes('Failed to fetch')) {
            throw new Error('Cannot connect to backend server. Please make sure the backend server is running on http://localhost:8000.');
        }
        throw error;
    }
}

/**
 * LEGACY: Detect macro swing structure from chart data using Python backend
 * 
 * ⚠️ DEPRECATED: Use detectSwingStructure() with universal structure pipeline instead.
 * This function uses the old macro_swing_scanner which is being phased out.
 * 
 * @param {Object} chartData - Chart data with x, open, high, low, close, volume arrays
 * @param {string} timeframe - Current timeframe (1m, 5m, 1h, etc.)
 * @param {boolean} isHigherTF - Whether this is a higher timeframe (for uppercase labels)
 * @param {number} sensitivityFactor - Optional sensitivity multiplier (default: 1.0)
 * @returns {Promise<Array>} Array of macro swing objects with structure, BOS, CHOCH markers
 * @deprecated Use detectSwingStructure() instead
 */
async function detectMacroSwingStructure(chartData, timeframe, isHigherTF = false, sensitivityFactor = 1.0) {
    try {
        const response = await fetch(`${INDICATORS_API_BASE}/macro-swing-detection`, {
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
            throw new Error(`Macro swing detection failed: ${error.detail || response.statusText}`);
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
        console.error('❌ Error detecting macro swings:', error);
        // Provide more helpful error message for connection issues
        if (error.message && error.message.includes('Failed to fetch')) {
            throw new Error('Cannot connect to backend server. Please make sure the backend server is running on http://localhost:8000. Start it with: .\\start_backend.ps1');
        }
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
async function detectMarketPhases(chartData, emaData = null, consolidationZones = null, options = {}) {
    try {
        // Prepare chart data (required)
        const chartDataForAPI = {
            x: chartData.x || [],
            open: chartData.open || [],
            high: chartData.high || [],
            low: chartData.low || [],
            close: chartData.close || [],
            volume: chartData.volume || []
        };

        // Prepare EMA data if provided
        const emaDataForAPI = emaData || null;

        // Prepare consolidation zones if provided
        const consolidationZonesForAPI = consolidationZones || null;

        const response = await fetch(`${INDICATORS_API_BASE}/phase-detection`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify({
                chartData: chartDataForAPI,
                emaData: emaDataForAPI,
                consolidationZones: consolidationZonesForAPI,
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
        // Provide more helpful error message for connection issues
        if (error.message && error.message.includes('Failed to fetch')) {
            throw new Error('Cannot connect to backend server. Please make sure the backend server is running on http://localhost:8000. Start it with: .\\start_backend.ps1');
        }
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
                timeframe: options.timeframe || '1h',
                lookback: options.lookback || null,  // null = use adaptive
                min_score: options.min_score || 0.3,
                detect_divergences: options.detect_divergences || false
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
        // Provide more helpful error message for connection issues
        if (error.message && error.message.includes('Failed to fetch')) {
            throw new Error('Cannot connect to backend server. Please make sure the backend server is running on http://localhost:8000. Start it with: .\\start_backend.ps1');
        }
        throw error;
    }
}

/**
 * Calculate momentum (alias for detectMomentum for backward compatibility)
 * @param {Object} chartData - Chart data with x, open, high, low, close, volume arrays
 * @param {Object} options - Optional configuration
 * @param {string} options.timeframe - Timeframe (default: '1h')
 * @param {number} options.lookback - Lookback period (default: null = adaptive)
 * @param {number} options.smoothing_period - Smoothing period (ignored, kept for compatibility)
 * @param {number} options.min_score - Minimum score to highlight (default: 0.3)
 * @returns {Promise<Array>} Array of momentum objects with index, direction, score, etc.
 */
async function calculateMomentum(chartData, options = {}) {
    // Map old API to new API
    const newOptions = {
        timeframe: options.timeframe || '1h',
        lookback: options.lookback || null,  // null = use adaptive
        min_score: options.min_score || 0.3,
        detect_divergences: options.detect_divergences || false
    };
    
    // Call detectMomentum with mapped options
    return await detectMomentum(chartData, newOptions);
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
        // Provide more helpful error message for connection issues
        if (error.message && error.message.includes('Failed to fetch')) {
            throw new Error('Cannot connect to backend server. Please make sure the backend server is running on http://localhost:8000. Start it with: .\\start_backend.ps1');
        }
        throw error;
    }
}

/**
 * Calculate EMA indicator from chart data using Python backend
 * @param {Object} chartData - Chart data with x, open, high, low, close, volume arrays
 * @param {Object} options - EMA configuration options
 * @param {number} options.length1 - First EMA length (default: 25)
 * @param {number} options.length2 - Second EMA length (default: 30)
 * @param {string} options.source - Source for first EMA: "close", "open", "high", "low" (default: "close")
 * @param {number} options.offset1 - Offset for first EMA (default: 0)
 * @param {number} options.offset2 - Offset for second EMA (default: 0)
 * @returns {Promise<Object>} Object with ema1, ema2 arrays and config
 */
async function calculateEMA(chartData, options = {}) {
    try {
        const response = await fetch(`${INDICATORS_API_BASE}/ema`, {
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
                length1: options.length1 || 25,
                length2: options.length2 || 30,
                source: options.source || "close",
                offset1: options.offset1 || 0,
                offset2: options.offset2 || 0
            })
        });

        if (!response.ok) {
            if (response.status === 404) {
                throw new Error(`EMA endpoint not found. Please restart the backend server to register the new endpoint.`);
            }
            const error = await response.json();
            throw new Error(`EMA calculation failed: ${error.detail || response.statusText}`);
        }

        const emaData = await response.json();
        return emaData;
    } catch (error) {
        console.error('❌ Error calculating EMA:', error);
        // Provide more helpful error message for connection issues
        if (error.message && error.message.includes('Failed to fetch')) {
            throw new Error('Cannot connect to backend server. Please make sure the backend server is running on http://localhost:8000. Start it with: .\\start_backend.ps1');
        }
        throw error;
    }
}

/**
 * Calculate consolidation zones from chart data using Python backend
 * @param {Object} chartData - Chart data with x, open, high, low, close, volume arrays
 * @param {Object} options - Consolidation zones configuration options
 * @param {number} options.loopback_period - Period to look back for highest/lowest bars (default: 10)
 * @param {number} options.min_consolidation_length - Minimum bars for a consolidation zone (default: 5)
 * @param {number} options.max_bars_back - Maximum bars to look back (default: 1100)
 * @returns {Promise<Object>} Object with zones array and config
 */
async function calculateConsolidationZones(chartData, options = {}) {
    try {
        const response = await fetch(`${INDICATORS_API_BASE}/consolidation-zones`, {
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
                loopback_period: options.loopback_period || 10,
                min_consolidation_length: options.min_consolidation_length || 5,
                max_bars_back: options.max_bars_back || 1100
            })
        });

        if (!response.ok) {
            if (response.status === 404) {
                throw new Error(`Consolidation zones endpoint not found. Please restart the backend server to register the new endpoint.`);
            }
            const error = await response.json();
            throw new Error(`Consolidation zones calculation failed: ${error.detail || response.statusText}`);
        }

        const zonesData = await response.json();
        return zonesData;
    } catch (error) {
        console.error('❌ Error calculating consolidation zones:', error);
        // Provide more helpful error message for connection issues
        if (error.message && error.message.includes('Failed to fetch')) {
            throw new Error('Cannot connect to backend server. Please make sure the backend server is running on http://localhost:8000. Start it with: .\\start_backend.ps1');
        }
        throw error;
    }
}

/**
 * Run the Universal Structure Pipeline (swing_scanner → event_scanner → phase_analyzer)
 * @param {Object} options
 * @param {string} options.symbol - Trading symbol (e.g. BTCUSDT)
 * @param {string} options.current_timeframe - Current trading timeframe (e.g. '1h')
 * @param {number} options.periods - Number of candles per timeframe (default: 500)
 * @param {string|null} options.source - Optional data source override (binance, yahoo, dummy)
 * @returns {Promise<Object>} Pipeline results with swings, events, and phases
 */
async function runUniversalStructurePipeline(options = {}) {
    const payload = {
        symbol: options.symbol || 'BTCUSDT',
        current_timeframe: options.current_timeframe || '1h',
        periods: options.periods || 500,
        source: options.source || null,
    };

    try {
        const response = await fetch(`${INDICATORS_API_BASE}/universal-structure-pipeline`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify(payload),
        });

        if (!response.ok) {
            if (response.status === 404) {
                throw new Error(
                    'Universal structure pipeline endpoint not found. Please restart the backend server.'
                );
            }
            const error = await response.json();
            throw new Error(`Pipeline failed: ${error.detail || response.statusText}`);
        }

        const result = await response.json();
        return result;
    } catch (error) {
        console.error('❌ Error running universal structure pipeline:', error);
        if (error.message && error.message.includes('Failed to fetch')) {
            throw new Error(
                'Cannot connect to backend server. Please make sure the backend server is running on http://localhost:8000. Start it with: .\\start_backend.ps1'
            );
        }
        throw error;
    }
}

/**
 * Run Universal Market Analyzer (multi-timeframe) via backend.
 * The backend will fetch all relevant timeframes itself based on current timeframe.
 * @param {Object} options
 * @param {string} options.symbol - Trading symbol (e.g. BTCUSDT)
 * @param {string} options.current_timeframe - Current trading timeframe (e.g. '1h')
 * @param {number} options.periods - Number of candles per timeframe (default: 500)
 * @param {string|null} options.source - Optional data source override (binance, yahoo, dummy)
 * @returns {Promise<Object>} MarketAnalysis object from UniversalMarketAnalyzer
 */
async function runUniversalMarketAnalysis(options = {}) {
    const payload = {
        symbol: options.symbol || 'BTCUSDT',
        current_timeframe: options.current_timeframe || '1h',
        periods: options.periods || 500,
        source: options.source || null,
    };

    try {
        const response = await fetch(`${INDICATORS_API_BASE}/universal-market-analysis`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify(payload),
        });

        if (!response.ok) {
            if (response.status === 404) {
                throw new Error(
                    'Universal market analysis endpoint not found. Please restart the backend server to register the new endpoint.'
                );
            }
            const error = await response.json();
            throw new Error(`Universal market analysis failed: ${error.detail || response.statusText}`);
        }

        const analysis = await response.json();
        return analysis;
    } catch (error) {
        console.error('❌ Error running universal market analysis:', error);
        if (error.message && error.message.includes('Failed to fetch')) {
            throw new Error(
                'Cannot connect to backend server. Please make sure the backend server is running on http://localhost:8000. Start it with: .\\start_backend.ps1'
            );
        }
        throw error;
    }
}

/**
 * Calculate volatility analysis from chart data using Python backend
 * @param {Object} chartData - Chart data with x, open, high, low, close, volume arrays
 * @param {Object} options - Volatility detection configuration options
 * @param {number} options.vol_window - Window for realized volatility calculation (default: 20)
 * @param {number} options.atr_window - Window for ATR calculation (default: 14)
 * @param {number} options.regime_window - Window for baseline volatility calculation (default: 100)
 * @param {number} options.compression_threshold - Threshold for compression detection (default: 0.6)
 * @param {number} options.expansion_threshold - Threshold for expansion detection (default: 1.4)
 * @param {number} options.annualization_factor - Trading days per year (default: 252.0)
 * @returns {Promise<Array>} Array of volatility result objects
 */
/**
 * Detect key price levels (immediate support/resistance and structural highs/lows) using Python backend
 * @param {Object} chartData - Chart data with x, open, high, low, close, volume arrays
 * @param {Object} options - Key levels configuration options
 * @param {string} options.timeframe - Timeframe (default: "1h")
 * @param {number} options.lookback_period - Lookback period (default: 50)
 * @param {number} options.consolidation_lookback - Consolidation lookback (default: 20)
 * @param {number} options.min_touches - Minimum touches (default: 2)
 * @param {number} options.price_tolerance - Price tolerance (default: 0.002)
 * @param {number} options.structural_swing_sensitivity - Structural swing sensitivity (default: 1.0)
 * @returns {Promise<Object>} Object with keyLevels containing immediateResistance, immediateSupport, structuralHigh, structuralLow
 */
async function detectKeyLevels(chartData, options = {}) {
    try {
        const response = await fetch(`${INDICATORS_API_BASE}/key-levels-detection`, {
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
                timeframe: options.timeframe || "1h",
                lookback_period: options.lookback_period || 50,
                consolidation_lookback: options.consolidation_lookback || 20,
                min_touches: options.min_touches || 2,
                price_tolerance: options.price_tolerance || 0.002,
                structural_swing_sensitivity: options.structural_swing_sensitivity || 1.0,
                consolidation_distance_pct: options.consolidation_distance_pct || 0.005
            })
        });

        if (!response.ok) {
            if (response.status === 404) {
                throw new Error(`Key levels detection endpoint not found. Please restart the backend server to register the new endpoint.`);
            }
            const error = await response.json();
            throw new Error(`Key levels detection failed: ${error.detail || response.statusText}`);
        }

        const keyLevels = await response.json();
        return keyLevels;
    } catch (error) {
        console.error('❌ Error detecting key levels:', error);
        // Provide more helpful error message for connection issues
        if (error.message && error.message.includes('Failed to fetch')) {
            throw new Error('Cannot connect to backend server. Please make sure the backend server is running on http://localhost:8000. Start it with: .\\start_backend.ps1');
        }
        throw error;
    }
}

/**
 * Detect trading events (structure breaks, range break attempts, momentum shifts) using Python backend
 * @param {Object} chartData - Chart data with x, open, high, low, close, volume arrays
 * @param {Object} options - Events detection configuration options
 * @param {string} options.timeframe - Timeframe (default: "1h")
 * @param {number} options.swing_sensitivity - Swing sensitivity (default: 1.0)
 * @param {number} options.structure_break_lookback - Structure break lookback (default: 10)
 * @param {number} options.range_break_attempt_lookback - Range break lookback (default: 5)
 * @param {number} options.momentum_shift_lookback - Momentum shift lookback (default: 5)
 * @param {number} options.momentum_threshold - Momentum threshold (default: 0.02)
 * @param {number} options.consolidation_lookback - Consolidation lookback (default: 20)
 * @param {number} options.min_consolidation_length - Min consolidation length (default: 5)
 * @param {number} options.price_tolerance - Price tolerance (default: 0.002)
 * @param {boolean} options.detect_multiple_range_attempts - Detect multiple attempts (default: false)
 * @param {number} options.recent_threshold - Recent threshold (default: 3)
 * @param {boolean} options.use_volume_for_range_confidence - Use volume for confidence (default: false)
 * @returns {Promise<Object>} Object with events and eventDetails
 */
async function detectEvents(chartData, options = {}) {
    try {
        const response = await fetch(`${INDICATORS_API_BASE}/events-detection`, {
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
                timeframe: options.timeframe || "1h",
                swing_sensitivity: options.swing_sensitivity || 1.0,
                structure_break_lookback: options.structure_break_lookback || 10,
                range_break_attempt_lookback: options.range_break_attempt_lookback || 5,
                momentum_shift_lookback: options.momentum_shift_lookback || 5,
                momentum_threshold: options.momentum_threshold || 0.02,
                consolidation_lookback: options.consolidation_lookback || 20,
                min_consolidation_length: options.min_consolidation_length || 5,
                price_tolerance: options.price_tolerance || 0.002,
                detect_multiple_range_attempts: options.detect_multiple_range_attempts || false,
                recent_threshold: options.recent_threshold || 3,
                use_volume_for_range_confidence: options.use_volume_for_range_confidence || false
            })
        });

        if (!response.ok) {
            if (response.status === 404) {
                throw new Error(`Events detection endpoint not found. Please restart the backend server to register the new endpoint.`);
            }
            const error = await response.json();
            throw new Error(`Events detection failed: ${error.detail || response.statusText}`);
        }

        const events = await response.json();
        return events;
    } catch (error) {
        console.error('❌ Error detecting events:', error);
        // Provide more helpful error message for connection issues
        if (error.message && error.message.includes('Failed to fetch')) {
            throw new Error('Cannot connect to backend server. Please make sure the backend server is running on http://localhost:8000. Start it with: .\\start_backend.ps1');
        }
        throw error;
    }
}

async function calculateVolatility(chartData, options = {}) {
    try {
        const response = await fetch(`${INDICATORS_API_BASE}/volatility-detection`, {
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
                vol_window: options.vol_window || 20,
                atr_window: options.atr_window || 14,
                regime_window: options.regime_window || 100,
                compression_threshold: options.compression_threshold || 0.6,
                expansion_threshold: options.expansion_threshold || 1.4,
                annualization_factor: options.annualization_factor || 252.0
            })
        });

        if (!response.ok) {
            if (response.status === 404) {
                throw new Error(`Volatility detection endpoint not found. Please restart the backend server to register the new endpoint.`);
            }
            const error = await response.json();
            throw new Error(`Volatility detection failed: ${error.detail || response.statusText}`);
        }

        const volatilityData = await response.json();
        return volatilityData;
    } catch (error) {
        console.error('❌ Error calculating volatility:', error);
        // Provide more helpful error message for connection issues
        if (error.message && error.message.includes('Failed to fetch')) {
            throw new Error('Cannot connect to backend server. Please make sure the backend server is running on http://localhost:8000. Start it with: .\\start_backend.ps1');
        }
        throw error;
    }
}

/**
 * Detect SMC structures (swing structure + BOS/CHOCH + FVG zones)
 * using the Python backend SMC scanner.
 *
 * @param {Object} chartData - Chart data with x, open, high, low, close, volume arrays
 * @param {Object} options - Optional configuration
 * @param {string} options.timeframe - Timeframe (default: "1h")
 * @param {number} options.sensitivityFactor - Swing sensitivity factor (default: 1.0)
 * @param {number} options.fvgHistoryNbr - Max number of FVGs to show (default: 5)
 * @param {boolean} options.reduceMitigated - Whether to shrink mitigated FVGs (default: false)
 * @returns {Promise<Object>} Object with { swings: [...], fvgZones: [...] }
 */
async function detectSMCStructures(chartData, options = {}) {
    try {
        const response = await fetch(`${INDICATORS_API_BASE}/smc-structures`, {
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
                timeframe: options.timeframe || '1h',
                sensitivityFactor: options.sensitivityFactor || 1.0,
                fvgHistoryNbr: options.fvgHistoryNbr || 5,
                reduceMitigated: options.reduceMitigated || false
            })
        });

        if (!response.ok) {
            if (response.status === 404) {
                throw new Error(`SMC structures endpoint not found. Please restart the backend server to register the new endpoint.`);
            }
            const error = await response.json();
            throw new Error(`SMC structures detection failed: ${error.detail || response.statusText}`);
        }

        const smc = await response.json();

        const swings = (smc.swings || []).map(swing => {
            if (typeof swing.timestamp === 'string') {
                swing.timestamp = new Date(swing.timestamp);
            }
            return swing;
        });

        const fvgZones = smc.fvgZones || [];

        return { swings, fvgZones };
    } catch (error) {
        console.error('❌ Error detecting SMC structures:', error);
        if (error.message && error.message.includes('Failed to fetch')) {
            throw new Error('Cannot connect to backend server. Please make sure the backend server is running on http://localhost:8000. Start it with: .\\start_backend.ps1');
        }
        throw error;
    }
}

/**
 * Detect Supply/Demand (Order Block) zones using Python backend concept scanner.
 *
 * @param {Object} chartData - Chart data with x, open, high, low, close, volume arrays
 * @param {Object} options - Optional configuration
 * @param {string} options.timeframe - Timeframe (default: "1h")
 * @param {number} options.swingLength - Swing length for OB detection (default: 10)
 * @param {number} options.maxAtrMult - Max ATR multiple for zone height (default: 3.5)
 * @param {number} options.maxZones - Max number of zones to keep (default: 30)
 * @param {string} options.endMethod - "Wick" or "Close" for invalidation method (default: "Wick")
 * @returns {Promise<Object>} Object with { timeframe, zones: [...] }
 */
async function detectSupplyDemandConcept(chartData, options = {}) {
    try {
        const response = await fetch(`${INDICATORS_API_BASE}/supply-demand-concept`, {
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
                timeframe: options.timeframe || '1h',
                swingLength: options.swingLength || 10,
                maxAtrMult: options.maxAtrMult || 3.5,
                maxZones: options.maxZones || 30,
                endMethod: options.endMethod || 'Wick'
            })
        });

        if (!response.ok) {
            if (response.status === 404) {
                throw new Error(`Supply/Demand concept endpoint not found. Please restart the backend server to register the new endpoint.`);
            }
            const error = await response.json();
            throw new Error(`Supply/Demand concept detection failed: ${error.detail || response.statusText}`);
        }

        const result = await response.json();
        // Result is already JSON-serializable and uses indices, so we can return as-is.
        return result;
    } catch (error) {
        console.error('❌ Error detecting Supply/Demand concept:', error);
        if (error.message && error.message.includes('Failed to fetch')) {
            throw new Error('Cannot connect to backend server. Please make sure the backend server is running on http://localhost:8000. Start it with: .\\start_backend.ps1');
        }
        throw error;
    }
}

/**
 * LEGACY: Detect micro swing structure from chart data using Python backend
 * 
 * ⚠️ DEPRECATED: Use detectSwingStructure() with universal structure pipeline instead.
 * This function uses the old micro_swing_scanner which is being phased out.
 * 
 * @param {Object} chartData - Chart data with x, open, high, low, close, volume arrays
 * @param {string} timeframe - Current timeframe (1m, 5m, 1h, etc.)
 * @param {boolean} isHigherTF - Whether this is a higher timeframe (for uppercase labels)
 * @param {number} sensitivityFactor - Optional sensitivity multiplier (default: 1.0)
 * @returns {Promise<Array>} Array of micro swing objects with structure, BOS, CHOCH markers
 * @deprecated Use detectSwingStructure() instead
 */
async function detectMicroSwingStructure(chartData, timeframe, isHigherTF = false, sensitivityFactor = 1.0) {
    try {
        const response = await fetch(`${INDICATORS_API_BASE}/micro-swing-detection`, {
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
            throw new Error(`Micro swing detection failed: ${error.detail || response.statusText}`);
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
        console.error('❌ Error detecting micro swings:', error);
        // Provide more helpful error message for connection issues
        if (error.message && error.message.includes('Failed to fetch')) {
            throw new Error('Cannot connect to backend server. Please make sure the backend server is running on http://localhost:8000. Start it with: .\\start_backend.ps1');
        }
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

// Export functions to window for global access
if (typeof window !== 'undefined') {
    window.evaluateSwingsWithQuality = evaluateSwingsWithQuality;
    window.detectSwingStructure = detectSwingStructure;
    window.detectMacroSwingStructure = detectMacroSwingStructure;
    window.detectMicroSwingStructure = detectMicroSwingStructure;
    window.detectMarketPhases = detectMarketPhases;
    window.detectMomentum = detectMomentum;
    window.calculateMomentum = calculateMomentum;
    window.detectVolume = detectVolume;
    window.calculateEMA = calculateEMA;
    window.calculateVolatility = calculateVolatility;
    window.detectKeyLevels = detectKeyLevels;
    window.detectEvents = detectEvents;
    window.calculateConsolidationZones = calculateConsolidationZones;
    window.runUniversalMarketAnalysis = runUniversalMarketAnalysis;
    window.detectSMCStructures = detectSMCStructures;
    window.detectSupplyDemandConcept = detectSupplyDemandConcept;
    window.checkIndicatorsAPI = checkIndicatorsAPI;
}

