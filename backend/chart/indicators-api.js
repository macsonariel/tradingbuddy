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

// Cache for pipeline results
const pipelineCache = new Map();
const CACHE_TTL = 30000; // 30 seconds cache

async function runUniversalStructurePipeline(options = {}) {
    const payload = {
        symbol: options.symbol || 'BTCUSDT',
        current_timeframe: options.current_timeframe || '1h',
        periods: options.periods || 500,
        source: options.source || null,
    };
    
    // Include phase config if provided
    if (options.phase_config) {
        payload.phase_config = options.phase_config;
    }
    
    // Include visible range if provided (for filtering events to visible chart area)
    if (options.visible_start_timestamp) {
        payload.visible_start_timestamp = options.visible_start_timestamp;
    }
    if (options.visible_end_timestamp) {
        payload.visible_end_timestamp = options.visible_end_timestamp;
    }

    // Use fast endpoint by default, full pipeline only if explicitly requested
    const useFast = options.fast !== false;
    const endpoint = useFast ? 'fast-structure-pipeline' : 'universal-structure-pipeline';
    
    // Check cache - include phase_config and visible range in cache key to avoid stale cached results
    const phaseConfigKey = options.phase_config ? JSON.stringify(options.phase_config) : 'default';
    const visibleRangeKey = options.visible_start_timestamp ? `${options.visible_start_timestamp}_${options.visible_end_timestamp}` : 'all';
    const cacheKey = `${payload.symbol}_${payload.current_timeframe}_${endpoint}_${phaseConfigKey}_${visibleRangeKey}`;
    const cached = pipelineCache.get(cacheKey);
    if (cached && (Date.now() - cached.timestamp < CACHE_TTL)) {
        console.log(`📦 Using cached pipeline data for ${cacheKey}`);
        return cached.data;
    }

    try {
        const response = await fetch(`${INDICATORS_API_BASE}/${endpoint}`, {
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
        
        // Cache result
        pipelineCache.set(cacheKey, { data: result, timestamp: Date.now() });
        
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

/**
 * Run Deep Phase Analysis - Comprehensive hierarchical phase analysis
 * 
 * This function provides thorough analysis of market phases including:
 * - Current phase with all swings and events within it
 * - Internal structure classification (trending/consolidating/expanding/contracting)
 * - Internal vs external swing classification
 * - Event significance (phase-defining, continuation, reversal warning)
 * - LTF drill-down within each phase's time range
 * - HTF context for multi-timeframe alignment
 * 
 * @param {Object} options - Analysis options
 * @param {string} options.symbol - Trading symbol (e.g. 'BTCUSDT')
 * @param {string} options.current_timeframe - Base timeframe for analysis
 * @param {number} options.periods - Number of candles per timeframe (default: 500)
 * @param {number} options.max_drill_depth - How many timeframes to drill down (default: 2)
 * @param {boolean} options.include_history - Include previous phases (default: true)
 * @param {string|null} options.source - Data source override
 * @returns {Promise<Object>} DeepPhaseAnalysis with full hierarchical structure
 */
async function runDeepPhaseAnalysis(options = {}) {
    const payload = {
        symbol: options.symbol || 'BTCUSDT',
        current_timeframe: options.current_timeframe || '1h',
        periods: options.periods || 500,
        max_drill_depth: options.max_drill_depth || 2,
        include_history: options.include_history !== false,
        source: options.source || null,
    };

    // Cache key for deep analysis
    const cacheKey = `deep_${payload.symbol}_${payload.current_timeframe}_${payload.max_drill_depth}`;
    const cached = pipelineCache.get(cacheKey);
    if (cached && (Date.now() - cached.timestamp < CACHE_TTL)) {
        console.log(`📦 Using cached deep phase analysis for ${cacheKey}`);
        return cached.data;
    }

    try {
        console.log(`🔬 Running deep phase analysis for ${payload.symbol} @ ${payload.current_timeframe}...`);
        
        const response = await fetch(`${INDICATORS_API_BASE}/deep-phase-analysis`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify(payload),
        });

        if (!response.ok) {
            if (response.status === 404) {
                throw new Error(
                    'Deep phase analysis endpoint not found. Please restart the backend server.'
                );
            }
            const error = await response.json();
            throw new Error(`Deep phase analysis failed: ${error.detail || response.statusText}`);
        }

        const result = await response.json();
        
        // Cache result
        pipelineCache.set(cacheKey, { data: result, timestamp: Date.now() });
        
        console.log(`✅ Deep phase analysis complete:`);
        console.log(`   Current phase: ${result.current_phase?.phase_type || 'unknown'}`);
        console.log(`   Market bias: ${result.market_bias}`);
        console.log(`   HTF alignment: ${(result.alignment_score * 100).toFixed(0)}%`);
        
        return result;
    } catch (error) {
        console.error('❌ Error running deep phase analysis:', error);
        if (error.message && error.message.includes('Failed to fetch')) {
            throw new Error(
                'Cannot connect to backend server. Please make sure the backend server is running on http://localhost:8000.'
            );
        }
        throw error;
    }
}

/**
 * Log deep phase analysis in a readable format
 * @param {Object} analysis - DeepPhaseAnalysis result
 */
function logDeepPhaseAnalysis(analysis) {
    if (!analysis) {
        console.log('No deep phase analysis data');
        return;
    }
    
    console.log('\n' + '═'.repeat(80));
    console.log('🔬 DEEP PHASE ANALYSIS');
    console.log('═'.repeat(80));
    console.log(`Symbol: ${analysis.symbol}`);
    console.log(`Timeframe: ${analysis.base_timeframe}`);
    console.log(`Current Price: $${analysis.current_price?.toFixed(2)}`);
    console.log(`Market Bias: ${analysis.market_bias} (${(analysis.bias_confidence * 100).toFixed(0)}% confidence)`);
    console.log(`HTF Alignment: ${(analysis.alignment_score * 100).toFixed(0)}%`);
    
    if (analysis.current_phase) {
        const phase = analysis.current_phase;
        console.log('\n' + '─'.repeat(60));
        console.log(`📊 CURRENT PHASE: ${phase.phase_type.toUpperCase()}`);
        console.log('─'.repeat(60));
        console.log(`   Confidence: ${(phase.confidence * 100).toFixed(0)}%`);
        console.log(`   Structure: ${phase.structure_type} - ${phase.structure_description}`);
        console.log(`   Swings: ${phase.swings_in_phase?.length || 0} total (${phase.internal_swings?.length || 0} internal, ${phase.external_swings?.length || 0} external)`);
        console.log(`   Events: ${phase.events_in_phase?.length || 0} total`);
        
        if (phase.phase_defining_events?.length > 0) {
            console.log(`   - Phase-defining: ${phase.phase_defining_events.length}`);
        }
        if (phase.continuation_events?.length > 0) {
            console.log(`   - Continuation: ${phase.continuation_events.length}`);
        }
        if (phase.reversal_warning_events?.length > 0) {
            console.log(`   - ⚠️ Reversal warnings: ${phase.reversal_warning_events.length}`);
        }
        
        // Metrics
        if (phase.metrics) {
            console.log(`\n   Metrics:`);
            console.log(`   - Price range: $${phase.metrics.price_range?.toFixed(2)} (${phase.metrics.price_change_pct?.toFixed(1)}%)`);
            console.log(`   - Trend strength: ${(phase.metrics.trend_strength * 100).toFixed(0)}%`);
            console.log(`   - Structure integrity: ${(phase.metrics.structure_integrity * 100).toFixed(0)}%`);
        }
        
        // LTF phases
        if (phase.ltf_phases?.length > 0) {
            console.log(`\n   📉 LTF Analysis (${phase.ltf_timeframe}): ${phase.ltf_phases.length} phases`);
            phase.ltf_phases.slice(-3).forEach((ltf, i) => {
                console.log(`      ${i + 1}. ${ltf.phase_type} - ${ltf.summary || ''}`);
            });
        }
    }
    
    // HTF Context
    if (analysis.htf_context && Object.keys(analysis.htf_context).length > 0) {
        console.log('\n' + '─'.repeat(60));
        console.log('📈 HTF CONTEXT');
        console.log('─'.repeat(60));
        for (const [tf, htfPhase] of Object.entries(analysis.htf_context)) {
            console.log(`   ${tf}: ${htfPhase.phase_type} (${(htfPhase.confidence * 100).toFixed(0)}%)`);
        }
    }
    
    console.log('\n' + '═'.repeat(80));
    console.log('Summary: ' + (analysis.summary || 'N/A'));
    console.log('═'.repeat(80) + '\n');
}

/**
 * Market Narrator - Translates deep phase analysis into trader-friendly language
 * @param {Object} analysis - DeepPhaseAnalysis result
 * @returns {string} Narrative text for traders
 */
function narrateMarketAnalysis(analysis) {
    if (!analysis || !analysis.current_phase) {
        console.log('📝 No analysis data available for narration');
        return null;
    }

    const phase = analysis.current_phase;
    const symbol = analysis.symbol;
    const tf = analysis.base_timeframe;
    const price = analysis.current_price?.toFixed(2);
    const bias = analysis.market_bias;
    const biasConfidence = (analysis.bias_confidence * 100).toFixed(0);
    const alignment = (analysis.alignment_score * 100).toFixed(0);
    
    // Build narrative sections
    const sections = [];
    
    // === OPENING - Current State ===
    const phaseDescriptions = {
        'uptrend': 'in an active uptrend',
        'downtrend': 'in an active downtrend', 
        'ranging': 'consolidating in a range',
        'unknown': 'in an undefined market structure'
    };
    
    const phaseDesc = phaseDescriptions[phase.phase_type] || 'showing mixed signals';
    const confidence = (phase.confidence * 100).toFixed(0);
    
    sections.push(`📊 **${symbol} Market Analysis** (${tf} timeframe)`);
    sections.push(`Current Price: $${price}`);
    sections.push('');
    sections.push(`**Current Market State:** The market is ${phaseDesc} with ${confidence}% confidence.`);
    
    // === STRUCTURE ANALYSIS ===
    const swingCount = phase.swings_in_phase?.length || 0;
    const internalCount = phase.internal_swings?.length || 0;
    const externalCount = phase.external_swings?.length || 0;
    
    if (swingCount > 0) {
        let structureNarrative = '';
        
        if (phase.structure_type === 'trending_up') {
            structureNarrative = `The internal structure shows a clear upward progression with ${swingCount} swing points (${externalCount} significant, ${internalCount} minor retracements). Higher highs and higher lows are being respected.`;
        } else if (phase.structure_type === 'trending_down') {
            structureNarrative = `The internal structure shows a clear downward progression with ${swingCount} swing points (${externalCount} significant, ${internalCount} minor pullbacks). Lower lows and lower highs are being respected.`;
        } else if (phase.structure_type === 'consolidating') {
            structureNarrative = `Price is consolidating within a defined range with ${swingCount} swing points bouncing between support and resistance. Watch for a breakout in either direction.`;
        } else if (phase.structure_type === 'expanding') {
            structureNarrative = `Volatility is expanding with ${swingCount} swing points showing wider price swings. This often precedes a significant directional move.`;
        } else if (phase.structure_type === 'contracting') {
            structureNarrative = `Volatility is contracting with ${swingCount} swing points getting tighter. A breakout is likely imminent - prepare for increased volatility.`;
        } else {
            structureNarrative = `The market structure shows ${swingCount} swing points within this phase.`;
        }
        
        sections.push('');
        sections.push(`**Structure:** ${structureNarrative}`);
    }
    
    // === EVENT ANALYSIS ===
    const eventCount = phase.events_in_phase?.length || 0;
    const phaseDefining = phase.phase_defining_events?.length || 0;
    const continuation = phase.continuation_events?.length || 0;
    const reversalWarnings = phase.reversal_warning_events?.length || 0;
    
    if (eventCount > 0) {
        let eventNarrative = '';
        
        if (reversalWarnings > continuation) {
            eventNarrative = `⚠️ **Warning:** There are ${reversalWarnings} reversal warning signals compared to only ${continuation} continuation signals. The current ${phase.phase_type} may be weakening. Consider tightening stops or reducing position size.`;
        } else if (continuation > reversalWarnings * 2) {
            eventNarrative = `✅ The trend appears healthy with ${continuation} continuation signals supporting the current ${phase.phase_type}. Only ${reversalWarnings} minor reversal warnings detected.`;
        } else if (continuation > 0 && reversalWarnings > 0) {
            eventNarrative = `The market shows mixed signals: ${continuation} continuation events but also ${reversalWarnings} reversal warnings. Trade with caution and wait for confirmation.`;
        } else {
            eventNarrative = `${eventCount} market structure events detected in this phase.`;
        }
        
        if (phaseDefining > 0) {
            eventNarrative += ` ${phaseDefining} phase-defining event(s) confirm the current market state.`;
        }
        
        sections.push('');
        sections.push(`**Events:** ${eventNarrative}`);
    }
    
    // === METRICS ===
    if (phase.metrics) {
        const trendStrength = (phase.metrics.trend_strength * 100).toFixed(0);
        const integrity = (phase.metrics.structure_integrity * 100).toFixed(0);
        const priceChangePct = phase.metrics.price_change_pct?.toFixed(1) || '0';
        
        let metricsNarrative = '';
        
        if (parseInt(trendStrength) >= 70) {
            metricsNarrative = `Strong trend momentum (${trendStrength}% strength)`;
        } else if (parseInt(trendStrength) >= 40) {
            metricsNarrative = `Moderate trend momentum (${trendStrength}% strength)`;
        } else {
            metricsNarrative = `Weak trend momentum (${trendStrength}% strength)`;
        }
        
        if (parseInt(integrity) >= 70) {
            metricsNarrative += ` with high structure integrity (${integrity}%). The trend is well-defined.`;
        } else if (parseInt(integrity) >= 40) {
            metricsNarrative += ` with moderate structure integrity (${integrity}%). Some choppy price action.`;
        } else {
            metricsNarrative += ` with low structure integrity (${integrity}%). Expect whipsaws and false signals.`;
        }
        
        sections.push('');
        sections.push(`**Momentum:** ${metricsNarrative} Price has moved ${priceChangePct}% in this phase.`);
    }
    
    // === HTF CONTEXT ===
    if (analysis.htf_context && Object.keys(analysis.htf_context).length > 0) {
        const htfPhases = Object.entries(analysis.htf_context);
        const htfTrends = htfPhases.map(([tf, p]) => `${tf}: ${p.phase_type}`).join(', ');
        
        let htfNarrative = '';
        const bullishHTF = htfPhases.filter(([_, p]) => p.phase_type === 'uptrend').length;
        const bearishHTF = htfPhases.filter(([_, p]) => p.phase_type === 'downtrend').length;
        
        if (parseInt(alignment) >= 70) {
            htfNarrative = `✅ **Strong HTF Alignment (${alignment}%):** Higher timeframes confirm the current direction. This adds conviction to trades in the ${bias} direction.`;
        } else if (parseInt(alignment) >= 40) {
            htfNarrative = `⚡ **Partial HTF Alignment (${alignment}%):** Some higher timeframes align, others don't. Trade with reduced size until clearer alignment.`;
        } else {
            htfNarrative = `⚠️ **Poor HTF Alignment (${alignment}%):** Higher timeframes are conflicting with the current phase. Counter-trend risk is elevated.`;
        }
        
        htfNarrative += ` (${htfTrends})`;
        
        sections.push('');
        sections.push(`**Higher Timeframes:** ${htfNarrative}`);
    }
    
    // === BIAS AND RECOMMENDATION ===
    let biasNarrative = '';
    
    if (bias === 'bullish') {
        if (parseInt(biasConfidence) >= 70) {
            biasNarrative = `🟢 **Strong Bullish Bias (${biasConfidence}% confidence):** Look for long entries on pullbacks to support. Avoid shorts unless for scalping.`;
        } else if (parseInt(biasConfidence) >= 40) {
            biasNarrative = `🟡 **Moderate Bullish Bias (${biasConfidence}% confidence):** Favor longs but be selective. Wait for clear setups with good risk/reward.`;
        } else {
            biasNarrative = `🟠 **Weak Bullish Bias (${biasConfidence}% confidence):** Slight bullish lean but conviction is low. Small positions only, tight stops.`;
        }
    } else if (bias === 'bearish') {
        if (parseInt(biasConfidence) >= 70) {
            biasNarrative = `🔴 **Strong Bearish Bias (${biasConfidence}% confidence):** Look for short entries on rallies to resistance. Avoid longs unless for scalping.`;
        } else if (parseInt(biasConfidence) >= 40) {
            biasNarrative = `🟡 **Moderate Bearish Bias (${biasConfidence}% confidence):** Favor shorts but be selective. Wait for clear setups with good risk/reward.`;
        } else {
            biasNarrative = `🟠 **Weak Bearish Bias (${biasConfidence}% confidence):** Slight bearish lean but conviction is low. Small positions only, tight stops.`;
        }
    } else {
        biasNarrative = `⚪ **Neutral Bias:** No clear directional edge. Consider range-trading strategies or wait for a breakout.`;
    }
    
    sections.push('');
    sections.push(`**Trading Bias:** ${biasNarrative}`);
    
    // === LTF CONTEXT (what's happening inside the phase) ===
    if (phase.ltf_phases && phase.ltf_phases.length > 0) {
        const recentLTF = phase.ltf_phases.slice(-3);
        const ltfTf = phase.ltf_timeframe || 'lower timeframe';
        
        let ltfNarrative = `Looking at the ${ltfTf} structure within this ${tf} phase: `;
        
        const ltfDescriptions = recentLTF.map((p, i) => {
            const order = i === recentLTF.length - 1 ? 'Most recently' : i === recentLTF.length - 2 ? 'Before that' : 'Earlier';
            return `${order}, a ${p.phase_type} phase`;
        });
        
        ltfNarrative += ltfDescriptions.join('. ') + '.';
        
        // Check if LTF is confirming or diverging from main phase
        const lastLTF = recentLTF[recentLTF.length - 1];
        if (lastLTF) {
            if (lastLTF.phase_type === phase.phase_type) {
                ltfNarrative += ` ✅ The lower timeframe confirms the ${tf} ${phase.phase_type}.`;
            } else if ((phase.phase_type === 'uptrend' && lastLTF.phase_type === 'downtrend') ||
                       (phase.phase_type === 'downtrend' && lastLTF.phase_type === 'uptrend')) {
                ltfNarrative += ` ⚠️ The lower timeframe is showing counter-trend movement - potential pullback in progress.`;
            } else if (lastLTF.phase_type === 'ranging') {
                ltfNarrative += ` ⏸️ The lower timeframe is consolidating - wait for a breakout before entering.`;
            }
        }
        
        sections.push('');
        sections.push(`**Lower Timeframe Detail:** ${ltfNarrative}`);
    }
    
    // === WARNINGS SECTION ===
    const warningsAnalysis = analysis.warnings_analysis;
    if (warningsAnalysis && warningsAnalysis.warnings && warningsAnalysis.warnings.length > 0) {
        sections.push('');
        sections.push('─'.repeat(60));
        sections.push('⚠️ **MARKET WARNINGS & KEY LEVELS**');
        sections.push('─'.repeat(60));
        
        // Overall risk assessment
        const riskEmojis = {
            'critical': '🚨',
            'high': '🔴',
            'elevated': '🟠',
            'normal': '🟡',
            'low': '🟢'
        };
        const riskEmoji = riskEmojis[warningsAnalysis.overall_risk_level] || '⚪';
        sections.push(`${riskEmoji} **Overall Risk Level:** ${warningsAnalysis.overall_risk_level.toUpperCase()}`);
        
        if (warningsAnalysis.risk_summary) {
            sections.push(`📋 ${warningsAnalysis.risk_summary}`);
        }
        sections.push('');
        
        // Group warnings by severity
        const criticalWarnings = warningsAnalysis.warnings.filter(w => w.severity === 'critical');
        const highWarnings = warningsAnalysis.warnings.filter(w => w.severity === 'high');
        const mediumWarnings = warningsAnalysis.warnings.filter(w => w.severity === 'medium');
        const lowInfoWarnings = warningsAnalysis.warnings.filter(w => w.severity === 'low' || w.severity === 'info');
        
        // Display critical warnings (always show all)
        if (criticalWarnings.length > 0) {
            sections.push('🚨 **CRITICAL WARNINGS:**');
            criticalWarnings.forEach(w => {
                sections.push(`  • **${w.title}**`);
                sections.push(`    ${w.description}`);
                sections.push(`    💡 *Implication:* ${w.implication}`);
                sections.push(`    🎯 *Action:* ${w.action_suggested}`);
                sections.push('');
            });
        }
        
        // Display high warnings (always show all)
        if (highWarnings.length > 0) {
            sections.push('🔴 **HIGH PRIORITY:**');
            highWarnings.forEach(w => {
                sections.push(`  • **${w.title}**`);
                sections.push(`    ${w.description}`);
                sections.push(`    💡 *Implication:* ${w.implication}`);
                sections.push(`    🎯 *Action:* ${w.action_suggested}`);
                sections.push('');
            });
        }
        
        // Display medium warnings (show first 3)
        if (mediumWarnings.length > 0) {
            sections.push('🟠 **NOTABLE WARNINGS:**');
            mediumWarnings.slice(0, 3).forEach(w => {
                sections.push(`  • **${w.title}**: ${w.description}`);
                sections.push(`    🎯 ${w.action_suggested}`);
            });
            if (mediumWarnings.length > 3) {
                sections.push(`  (+ ${mediumWarnings.length - 3} more medium warnings)`);
            }
            sections.push('');
        }
        
        // Display low/info warnings (compact, first 2)
        if (lowInfoWarnings.length > 0) {
            sections.push('ℹ️ **OBSERVATIONS:**');
            lowInfoWarnings.slice(0, 2).forEach(w => {
                sections.push(`  • ${w.title}: ${w.action_suggested}`);
            });
            if (lowInfoWarnings.length > 2) {
                sections.push(`  (+ ${lowInfoWarnings.length - 2} more observations)`);
            }
            sections.push('');
        }
        
        // Key levels summary from warnings
        const levelWarnings = warningsAnalysis.level_warnings || [];
        if (levelWarnings.length > 0) {
            const keyLevels = levelWarnings
                .filter(w => w.price_level)
                .map(w => `$${w.price_level.toFixed(2)} (${w.warning_type.replace(/_/g, ' ')})`)
                .slice(0, 4);
            if (keyLevels.length > 0) {
                sections.push(`📍 **Key Levels to Watch:** ${keyLevels.join(' | ')}`);
            }
        }
    } else {
        sections.push('');
        sections.push('✅ No significant warnings detected. Market conditions appear normal.');
    }
    
    // === ACTIONABLE SUMMARY ===
    sections.push('');
    sections.push('─'.repeat(60));
    
    let actionSummary = '';
    
    // Generate action based on all factors
    const hasStrongTrend = phase.metrics && phase.metrics.trend_strength >= 0.6;
    const hasGoodIntegrity = phase.metrics && phase.metrics.structure_integrity >= 0.6;
    const moreReversals = reversalWarnings > continuation;
    const goodAlignment = parseInt(alignment) >= 50;
    
    if (phase.phase_type === 'uptrend') {
        if (hasStrongTrend && hasGoodIntegrity && !moreReversals && goodAlignment) {
            actionSummary = `🎯 **ACTION:** Strong uptrend conditions. Look for LONG entries on pullbacks to the 20/50 EMA or recent swing lows. Target: Next resistance or swing high.`;
        } else if (moreReversals) {
            actionSummary = `⏸️ **ACTION:** Uptrend showing weakness. Avoid new longs. Consider taking profits on existing positions. Watch for trend reversal confirmation.`;
        } else {
            actionSummary = `👀 **ACTION:** Uptrend present but conditions mixed. Wait for cleaner setups or trade with reduced size.`;
        }
    } else if (phase.phase_type === 'downtrend') {
        if (hasStrongTrend && hasGoodIntegrity && !moreReversals && goodAlignment) {
            actionSummary = `🎯 **ACTION:** Strong downtrend conditions. Look for SHORT entries on rallies to the 20/50 EMA or recent swing highs. Target: Next support or swing low.`;
        } else if (moreReversals) {
            actionSummary = `⏸️ **ACTION:** Downtrend showing weakness. Avoid new shorts. Consider taking profits on existing positions. Watch for trend reversal confirmation.`;
        } else {
            actionSummary = `👀 **ACTION:** Downtrend present but conditions mixed. Wait for cleaner setups or trade with reduced size.`;
        }
    } else if (phase.phase_type === 'ranging') {
        if (hasGoodIntegrity) {
            actionSummary = `🎯 **ACTION:** Well-defined range. Consider range-trading: BUY at support, SELL at resistance. Set tight stops outside the range for breakout protection.`;
        } else {
            actionSummary = `⏸️ **ACTION:** Choppy ranging conditions. Best to stay flat or trade very small until a clear direction emerges.`;
        }
    } else {
        actionSummary = `⏸️ **ACTION:** Market structure unclear. Stay flat and wait for clearer conditions.`;
    }
    
    sections.push(actionSummary);
    sections.push('─'.repeat(60));
    
    // Combine all sections
    const narrative = sections.join('\n');
    
    // Print to console with styling
    console.log('\n' + '═'.repeat(80));
    console.log('📝 MARKET NARRATOR - Trader Analysis');
    console.log('═'.repeat(80));
    console.log(narrative);
    console.log('═'.repeat(80) + '\n');
    
    // Build enhanced data structure with timestamps and priority
    const analysisTimestamp = Date.now();
    const enhancedData = {
        narrative: narrative,
        timestamp: analysisTimestamp,
        analyzed_at: analysis.analyzed_at,
        symbol: symbol,
        timeframe: tf,
        current_price: analysis.current_price,
        
        // Phase info with recency
        phase: {
            type: phase.phase_type,
            confidence: phase.confidence,
            structure_type: phase.structure_type,
            is_active: phase.is_active,
            start_timestamp: phase.start_timestamp,
            end_timestamp: phase.end_timestamp
        },
        
        // Bias info
        bias: {
            direction: bias,
            confidence: analysis.bias_confidence,
            alignment_score: analysis.alignment_score
        },
        
        // Enhanced swings with recency/priority
        swings: (phase.swings_in_phase || []).map((s, idx, arr) => ({
            ...s,
            recency_score: s.recency_score || (1 - (idx / Math.max(arr.length, 1))),
            is_current: s.is_current !== undefined ? s.is_current : (idx >= arr.length - 3),
            priority_score: s.priority_score || calculateSwingPriority(s, analysis.current_price, arr.length - idx)
        })),
        
        // Enhanced events with recency/priority
        // Include all events from analysis if available, otherwise use phase events
        events: (analysis.all_events || phase.events_in_phase || []).map((e, idx, arr) => ({
            ...e,
            recency_score: e.recency_score || (1 - (idx / Math.max(arr.length, 1))),
            is_current: e.is_current !== undefined ? e.is_current : (idx >= arr.length - 2),
            priority_score: e.priority_score || calculateEventPriority(e, analysis.current_price, arr.length - idx),
            timeframe: e.timeframe || tf  // Ensure timeframe is set
        })),
        
        // Enhanced warnings with recency/priority (already calculated in Python)
        warnings: warningsAnalysis ? {
            ...warningsAnalysis,
            warnings: (warningsAnalysis.warnings || []).map(w => ({
                ...w,
                is_current: w.is_current !== undefined ? w.is_current : (w.recency_score >= 0.7),
                // Ensure priority_score exists
                priority_score: w.priority_score || calculateWarningPriority(w)
            })),
            // Separate current vs historical warnings for UI
            current_warnings: (warningsAnalysis.warnings || []).filter(w => 
                w.is_current !== false && (w.recency_score === undefined || w.recency_score >= 0.5)
            ),
            historical_warnings: (warningsAnalysis.warnings || []).filter(w => 
                w.is_current === false || (w.recency_score !== undefined && w.recency_score < 0.5)
            )
        } : null,
        
        // Key levels with price distance
        key_levels: {
            resistance: phase.resistance_levels?.map(level => ({
                price: level,
                distance: level - analysis.current_price,
                distance_pct: ((level - analysis.current_price) / analysis.current_price) * 100,
                is_nearby: Math.abs((level - analysis.current_price) / analysis.current_price) < 0.015
            })) || [],
            support: phase.support_levels?.map(level => ({
                price: level,
                distance: analysis.current_price - level,
                distance_pct: ((analysis.current_price - level) / analysis.current_price) * 100,
                is_nearby: Math.abs((analysis.current_price - level) / analysis.current_price) < 0.015
            })) || []
        },
        
        // HTF context
        htf_context: analysis.htf_context || {},
        
        // Action recommendation
        action: {
            type: phase.phase_type === 'uptrend' ? (moreReversals ? 'wait' : 'long') :
                  phase.phase_type === 'downtrend' ? (moreReversals ? 'wait' : 'short') :
                  phase.phase_type === 'ranging' ? 'range' : 'wait',
            summary: actionSummary,
            has_strong_trend: hasStrongTrend,
            has_good_integrity: hasGoodIntegrity,
            has_reversal_pressure: moreReversals,
            has_alignment: goodAlignment
        }
    };
    
    // Store for UI use
    window.lastMarketNarrative = narrative;
    window.lastMarketWarnings = warningsAnalysis;
    window.lastMarketAnalysisData = enhancedData;  // New enhanced data structure
    
    return enhancedData;
}

// Helper function to calculate swing priority
function calculateSwingPriority(swing, currentPrice, recentIndex) {
    const recencyWeight = 0.4;
    const priceWeight = 0.4;
    const typeWeight = 0.2;
    
    const recencyScore = Math.min(1, recentIndex / 5);
    const priceDistance = swing.price ? Math.abs(swing.price - currentPrice) / currentPrice : 0.5;
    const priceScore = Math.max(0, 1 - priceDistance * 10);  // Closer = higher score
    const typeScore = (swing.swing_type === 'HH' || swing.swing_type === 'LL') ? 1.0 :
                      (swing.swing_type === 'HL' || swing.swing_type === 'LH') ? 0.8 : 0.5;
    
    return recencyWeight * recencyScore + priceWeight * priceScore + typeWeight * typeScore;
}

// Helper function to calculate event priority
function calculateEventPriority(event, currentPrice, recentIndex) {
    const recencyWeight = 0.5;
    const importanceWeight = 0.3;
    const priceWeight = 0.2;
    
    const recencyScore = Math.min(1, recentIndex / 3);
    const importanceScore = (event.event_type === 'CHoCH' || event.event_type === 'CHOCH') ? 1.0 :
                            (event.event_type === 'BOS') ? 0.7 :
                            (event.event_type === 'swing_high' || event.event_type === 'swing_low') ? 0.5 : 0.3;
    const priceDistance = event.price ? Math.abs(event.price - currentPrice) / currentPrice : 0.5;
    const priceScore = Math.max(0, 1 - priceDistance * 10);
    
    return recencyWeight * recencyScore + importanceWeight * importanceScore + priceWeight * priceScore;
}

// Helper function to calculate warning priority
function calculateWarningPriority(warning) {
    const severityScore = warning.severity === 'critical' ? 1.0 :
                          warning.severity === 'high' ? 0.8 :
                          warning.severity === 'medium' ? 0.5 :
                          warning.severity === 'low' ? 0.3 : 0.1;
    const recencyScore = warning.recency_score || 0.5;
    const confidenceScore = warning.confidence || 0.5;
    
    return (severityScore * 0.4) + (recencyScore * 0.4) + (confidenceScore * 0.2);
}

/**
 * Generate a narrative description for a structure event
 * Explains what the event means in terms of market structure, momentum, volume, and volatility
 * 
 * @param {Object} event - The structure event to narrate
 * @param {Object} marketContext - Market context with volume, momentum, volatility data
 * @param {string} mode - 'summary' for 10-15 word summary or 'full' for detailed narrative
 * @returns {string} Narrative description of the event
 */
function narrateStructureEvent(event, marketContext = {}, mode = 'full') {
    if (!event) return 'No event data available.';
    
    const type = event.type || event.event_type || 'Unknown';
    const direction = event.direction || '';
    const confidence = Math.round((event.confidence || event.priority_score || 0) * 100);
    
    // Summary mode - ultra-concise 10-15 words
    if (mode === 'summary') {
        const volume = marketContext.volume || {};
        const momentum = marketContext.momentum || {};
        
        let summary = '';
        
        // Event type + direction
        if (type.includes('BOS')) {
            summary = direction === 'bullish' ? 'Bullish BOS confirmed' : 'Bearish BOS confirmed';
        } else {
            summary = direction === 'bullish' ? 'Bullish CHoCH detected' : 'Bearish CHoCH detected';
        }
        
        // Add key factors (volume, momentum)
        const factors = [];
        if (volume.volumeRatio > 1.5) factors.push('strong volume');
        else if (volume.volumeRatio < 0.8) factors.push('weak volume');
        
        if (momentum.direction) {
            const momDirection = momentum.direction.toLowerCase();
            if (momDirection === direction) factors.push('aligned momentum');
            else if (momDirection !== 'neutral') factors.push('conflicting momentum');
        }
        
        if (confidence >= 75) factors.push('high confidence');
        else if (confidence < 50) factors.push('low confidence');
        
        if (factors.length > 0) {
            summary += '. ' + factors.slice(0, 2).join(', ').charAt(0).toUpperCase() + factors.slice(0, 2).join(', ').slice(1);
        }
        
        // Add brief implication
        if (type.includes('BOS')) {
            summary += factors.length > 0 ? '.' : '. Trend continuation likely.';
        } else {
            summary += factors.length > 0 ? '. Watch for confirmation.' : '. Early reversal signal.';
        }
        
        return summary;
    }
    
    // Full mode - detailed narrative
    const price = event.price?.toFixed(2) || event.trigger_price?.toFixed(2) || 'unknown';
    let narrative = '';
    
    // 1. Event description and what it means
    if (type.includes('BOS')) {
        if (direction === 'bullish') {
            narrative += `A **Bullish Break of Structure** occurred at $${price}, confirming that buyers have taken control. `;
            narrative += `This event signals the continuation of the uptrend as price broke above a previous swing high, `;
            narrative += `invalidating the previous bearish structure and establishing a new higher high. `;
        } else {
            narrative += `A **Bearish Break of Structure** occurred at $${price}, confirming that sellers have taken control. `;
            narrative += `This event signals the continuation of the downtrend as price broke below a previous swing low, `;
            narrative += `invalidating the previous bullish structure and establishing a new lower low. `;
        }
    } else if (type.includes('CHoCH') || type.includes('CHOCH')) {
        if (direction === 'bullish') {
            narrative += `A **Bullish Change of Character** occurred at $${price}, suggesting a potential trend reversal. `;
            narrative += `This event indicates that the previous downtrend may be ending as price broke above a key swing high, `;
            narrative += `showing early signs that buyers are stepping in. `;
        } else {
            narrative += `A **Bearish Change of Character** occurred at $${price}, suggesting a potential trend reversal. `;
            narrative += `This event indicates that the previous uptrend may be ending as price broke below a key swing low, `;
            narrative += `showing early signs that sellers are stepping in. `;
        }
    }
    
    // 2. Confidence assessment
    if (confidence >= 75) {
        narrative += `This is a **high-confidence signal (${confidence}%)**, backed by strong technical factors. `;
    } else if (confidence >= 50) {
        narrative += `This is a **moderate-confidence signal (${confidence}%)**, with reasonable technical support. `;
    } else {
        narrative += `This is a **lower-confidence signal (${confidence}%)**, requiring additional confirmation. `;
    }
    
    // 3. Volume context (if available)
    const volume = marketContext.volume || {};
    if (volume.volumeRatio !== undefined) {
        const volRatio = volume.volumeRatio.toFixed(2);
        if (volume.volumeRatio > 1.5) {
            narrative += `**Volume surged ${(volume.volumeRatio * 100 - 100).toFixed(0)}% above average** during this move, `;
            narrative += `indicating strong institutional participation and conviction behind the ${direction} move. `;
        } else if (volume.volumeRatio > 1.0) {
            narrative += `Volume was **above average** (${volRatio}x), showing healthy participation in this ${direction} break. `;
        } else {
            narrative += `Volume was **below average** (${volRatio}x), which may indicate weaker conviction. `;
            narrative += `Watch for price to retest this level with higher volume for confirmation. `;
        }
    }
    
    // 4. Momentum context (if available)
    const momentum = marketContext.momentum || {};
    if (momentum.direction) {
        const momDirection = momentum.direction.toLowerCase();
        const momScore = momentum.score ? Math.round(momentum.score * 100) : 0;
        
        if (momDirection === direction) {
            narrative += `**Momentum aligns with the break** (${momScore}% ${momDirection}), `;
            narrative += `suggesting follow-through is likely as the market has strong directional energy. `;
        } else if (momDirection === 'neutral') {
            narrative += `Momentum is currently **neutral**, which means the market may consolidate at these levels `;
            narrative += `before deciding on the next directional move. `;
        } else {
            narrative += `⚠️ **Momentum conflicts** with this break (showing ${momDirection} pressure), `;
            narrative += `which could lead to a false breakout. Wait for momentum to align before entering. `;
        }
    }
    
    // 5. Volatility context (if available)
    const volatility = marketContext.volatility || {};
    if (volatility.volRegime) {
        const regime = volatility.volRegime.toLowerCase();
        
        if (regime === 'high' || regime === 'expanding') {
            narrative += `**Volatility is elevated**, creating both opportunity and risk. `;
            narrative += `Expect larger swings and use wider stops to avoid getting shaken out. `;
        } else if (regime === 'low' || regime === 'contracting') {
            narrative += `**Volatility is low**, suggesting this break may lead to a sustained directional move. `;
            narrative += `Contracting volatility often precedes explosive breakouts. `;
        } else {
            narrative += `Volatility is in a **normal range**, providing a balanced risk/reward environment. `;
        }
    }
    
    // 6. Trading implications
    narrative += '\n\n**Trading Implications:** ';
    if (type.includes('BOS')) {
        if (direction === 'bullish') {
            narrative += `Look for pullbacks to buy near broken structure or order blocks. `;
            narrative += `Target previous highs and liquidity zones above. `;
        } else {
            narrative += `Look for rallies to sell near broken structure or order blocks. `;
            narrative += `Target previous lows and liquidity zones below. `;
        }
    } else {
        if (direction === 'bullish') {
            narrative += `Wait for a confirming BOS above this CHoCH level to enter long positions. `;
            narrative += `This is an early reversal signal - not yet confirmed trend change. `;
        } else {
            narrative += `Wait for a confirming BOS below this CHoCH level to enter short positions. `;
            narrative += `This is an early reversal signal - not yet confirmed trend change. `;
        }
    }
    
    return narrative;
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
    window.runUniversalStructurePipeline = runUniversalStructurePipeline;
    window.runDeepPhaseAnalysis = runDeepPhaseAnalysis;
    window.logDeepPhaseAnalysis = logDeepPhaseAnalysis;
    window.narrateMarketAnalysis = narrateMarketAnalysis;
    window.narrateStructureEvent = narrateStructureEvent;
    window.pipelineCache = pipelineCache;  // Expose cache for clearing when config changes
    window.detectSMCStructures = detectSMCStructures;
    window.detectSupplyDemandConcept = detectSupplyDemandConcept;
    window.checkIndicatorsAPI = checkIndicatorsAPI;
}

