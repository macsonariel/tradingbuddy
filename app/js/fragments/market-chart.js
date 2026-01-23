/**
 * Real-time Candlestick Dashboard (D3.js Version)
 * Replicates Plotly Dash candlestick functionality using D3.js
 * Based on: https://github.com/ChadThackray/plotly-dash-candlesticks-2022
 * Uses Binance API for real-time data
 */

// Render modules were removed. Provide lightweight local stubs
// so the chart can operate without importing deleted modules.
function initializeRenderSystem() {
    return { adminOrchestrator: null, userOrchestrator: null };
}

function createChartNarrator(config = {}, opts = {}) {
    return {
        init: async () => { },
        enable: () => { },
        disable: () => { },
        isEnabled: () => false,
        loadAnalysis: async () => { },
        updateScales: () => { },
    };
}

// Configuration
let currentSymbol = 'BTCUSDT';
let currentTimeframe = localStorage.getItem('selectedTimeframe') || '1h';
let isRunning = false;
let updateInterval = null;
let websocket = null;
let reconnectTimeout = null; // Store reconnect timeout so it can be cleared in stopUpdate()
let lastSuccessfulConnectionTime = null; // Track when connection was established
let lastMessageTime = null; // Track last message received for health monitoring
let healthCheckInterval = null; // Interval for connection health checks
const WS_HEALTH_CHECK_INTERVAL = 15000; // Check health every 15 seconds
const WS_MESSAGE_TIMEOUT = 60000; // Consider dead if no message in 60 seconds

// Universal Market Analyzer (UMA) lookback configuration
// This is how many candles per timeframe the analyzer looks back.
// We'll visualize this on the chart as a shaded region.
const UMA_LOOKBACK_PERIODS = 300;

// Swing sensitivity configuration
// Lower value = more frequent swings, Higher value = less frequent swings
let swingSensitivity = 0.5;

// Chart data
let chartData = {
    x: [], // Timestamps
    open: [],
    high: [],
    low: [],
    close: [],
    volume: []
};

// Lazy loading state - viewport-based candle loading
let isLoadingMoreCandles = false; // Prevent concurrent fetches
let hasMoreHistoricalData = true; // False when we've fetched all available data
let lastLoadedCandleCount = 0; // Track how many candles we've loaded
let initialViewDomain = null; // Store initial view position for reset button
const MIN_CANDLE_WIDTH_PX = 4; // Minimum candle width in pixels
const DEFAULT_CANDLE_WIDTH_PX = 8; // Default candle width
const LAZY_LOAD_THRESHOLD = 20; // Load more when within this many candles of edge
const INITIAL_CANDLE_MULTIPLIER = 2; // Load 2x viewport capacity initially

// Store detected swings
let detectedSwings = [];

// Store detected phases
let detectedPhases = [];

// Store Universal Structure Pipeline data
let universalStructureData = null;
window.universalStructureData = null;  // Make it accessible to other modules

// Expose current symbol and timeframe for ConsolePrint and other modules
window.currentSymbol = currentSymbol;
window.currentTimeframe = currentTimeframe;


// Algorithm render toggles - track which renders are enabled
const renderStates = {
    narrator: true,   // Narrator toggle - ENABLED
    swings: true,     // ENABLED
    volatility: true,   // ENABLED
    momentum: true,     // ENABLED
    volume: true,       // ENABLED
    universalStructure: true,  // ENABLED - shows all structure analysis
    emas: true,         // ENABLED
    consolidation: true,  // ENABLED
    events: true,        // ENABLED - shows BOS/CHoCH labels
    patterns: true      // ENABLED - shows triangles/wedges/pennants
};

// Phase Analyzer Configuration - synced with toolbar inputs
let phaseAnalyzerConfig = {
    lookback_window: 15,
    swing_lookback_window: 20,
    min_events_for_primary: 3,
    uptrend_bos_ratio: 0.55,
    downtrend_bos_ratio: 0.55,
    ranging_choch_threshold: 0.45,
    pre_trend_bos_count: 3,
    pre_trend_min_ratio: 0.50,
    strong_impulse_threshold: 2.5,
    swing_uptrend_ratio: 0.60,
    swing_downtrend_ratio: 0.60,
    confidence_threshold: 0.55,
    use_volume_confirmation: true,
    use_momentum_confirmation: true,
    volume_spike_threshold: 2.0,
    enable_immediate_volume_trigger: false,
    // Recency weighting for faster transitions
    use_recency_weighting: true,
    recency_weight_factor: 2.0,
    recency_half_window: 3,
    // Fast exit from ranging
    fast_transition_from_ranging: true,
    ranging_exit_window: 4,
    ranging_exit_bos_threshold: 2,
    // NEUTRAL as transition state
    use_neutral_transition: true,
    neutral_decision_events: 3,
    neutral_confirmation_bos: 2,
    neutral_to_range_choch: 2,
    range_breakout_to_neutral: true,
    // NEUTRAL max duration (temporary state)
    neutral_max_events: 5,
    neutral_force_trend_bias: true,
    // Timeframe scaling
    use_timeframe_scaling: true,
    tf_scale_base: "1d"
};

// Load saved phase config from localStorage if available
function loadPhaseConfigFromStorage() {
    const saved = localStorage.getItem('phaseAnalyzerConfig');
    if (saved) {
        try {
            const parsed = JSON.parse(saved);
            phaseAnalyzerConfig = { ...phaseAnalyzerConfig, ...parsed };
            console.log('📦 Loaded phase config from localStorage');
        } catch (e) {
            console.warn('Failed to parse saved phase config:', e);
        }
    }
}

// Save phase config to localStorage
function savePhaseConfigToStorage() {
    localStorage.setItem('phaseAnalyzerConfig', JSON.stringify(phaseAnalyzerConfig));
    console.log('💾 Saved phase config to localStorage');
}

// Render mode: true = User (animated), false = Admin (instant)
let isUserRenderMode = true;

// Orchestrators for managing multiple renders
let adminOrchestrator = null;
let userOrchestrator = null;

// Binance API configuration
const BINANCE_API_BASE = 'https://api.binance.com/api/v3';
const BINANCE_WS_BASE = 'wss://stream.binance.com:9443/ws';

// Backend API base (use window override if set). Default to uvicorn dev server.
const BACKEND_API_BASE = (typeof window !== 'undefined' && window.BACKEND_API_BASE) ? window.BACKEND_API_BASE : 'http://127.0.0.1:8000';

// Timeframe mapping to Binance intervals
const timeframeMap = {
    '1m': '1m',
    '5m': '5m',
    '15m': '15m',
    '1h': '1h',
    '4h': '4h',
    '1d': '1d',
    '1w': '1w',
    '1M': '1M'
};

// HTF options for each timeframe - shows 3 higher timeframes
const htfOptionsMap = {
    '1m': ['5m', '15m', '1h'],
    '5m': ['15m', '1h', '4h'],
    '15m': ['1h', '4h', '1d'],
    '1h': ['4h', '1d', '1w'],
    '4h': ['1w', '1M', '3M'],
    '1d': ['1M', '3M', '3M'],  // Repeat last for consistency
    '1w': ['3M', '3M', '3M'],
    '1M': ['3M', '3M', '3M']
};

// Track current selected HTF index (0, 1, or 2)
let selectedHtfIndex = 0;

/**
 * Get available HTF options for current timeframe
 * @param {string} currentTF - Current timeframe
 * @returns {Array<string>} Array of 3 HTF options
 */
function getHTFOptions(currentTF) {
    return htfOptionsMap[currentTF] || ['4h', '1d', '1w'];
}

/**
 * Get the currently selected HTF based on index
 * @returns {string} Selected HTF
 */
function getSelectedHTF() {
    const htfOptions = getHTFOptions(currentTimeframe);
    return htfOptions[selectedHtfIndex];
}

// ============================================================================
// SPARKLINE SVG HELPERS - Update mini charts in bento cards
// ============================================================================

/**
 * Update the phase sparkline SVG to show the current trend direction
 * @param {string} direction - 'mark-up', 'mark-down', or 'range'
 */
function updatePhaseSparkline(direction) {
    const svg = document.getElementById('phaseSparkline');
    if (!svg) return;

    // Hide all patterns first
    svg.querySelectorAll('.sparkline-area, .sparkline-line').forEach(el => {
        el.style.display = 'none';
    });

    // Show the appropriate pattern (use CSS class names for SVG elements)
    if (direction === 'mark-up' || direction === 'uptrend') {
        svg.querySelectorAll('.uptrend').forEach(el => el.style.display = '');
    } else if (direction === 'mark-down' || direction === 'downtrend') {
        svg.querySelectorAll('.downtrend').forEach(el => el.style.display = '');
    } else if (direction === 'range' || direction === 'ranging') {
        svg.querySelectorAll('.ranging').forEach(el => el.style.display = '');
    } else {
        // Default to uptrend if unknown
        svg.querySelectorAll('.uptrend').forEach(el => el.style.display = '');
    }
}

/**
 * Update the event sparkline SVG to show the event type and direction
 * @param {string} eventType - 'bos' or 'choch'
 * @param {string} direction - 'bullish' or 'bearish'
 */
function updateEventSparkline(eventType, direction) {
    const svg = document.getElementById('eventSparkline');
    if (!svg) return;

    // Hide all patterns first
    svg.querySelectorAll('.sparkline-area, .sparkline-line, .sparkline-level').forEach(el => {
        el.style.display = 'none';
    });

    // Determine which pattern to show
    const patternClass = `${eventType}-${direction}`;

    // Show the appropriate pattern
    svg.querySelectorAll(`.${patternClass}`).forEach(el => {
        el.style.display = '';
    });

    // If no specific pattern found, show a default based on direction
    if (svg.querySelectorAll(`.${patternClass}`).length === 0) {
        if (direction === 'bullish') {
            svg.querySelectorAll('.bos-bullish, .choch-bullish').forEach((el, i) => {
                if (i < 3) el.style.display = ''; // Show first set
            });
        } else {
            svg.querySelectorAll('.bos-bearish, .choch-bearish').forEach((el, i) => {
                if (i < 3) el.style.display = ''; // Show first set
            });
        }
    }
}

/**
 * Update the swing sparkline SVG to show swing high or swing low
 * @param {string} swingType - 'high' or 'low'
 */
function updateSwingSparkline(swingType) {
    const svg = document.getElementById('swingSparkline');
    if (!svg) return;

    // Hide all patterns first
    svg.querySelectorAll('.sparkline-area, .sparkline-line, .sparkline-point').forEach(el => {
        el.style.display = 'none';
    });

    // Show the appropriate pattern
    const patternClass = `swing-${swingType}`;
    svg.querySelectorAll(`.${patternClass}`).forEach(el => {
        el.style.display = '';
    });
}

// ============================================================================

// D3.js chart variables
let svg, g, xScale, yScale, xAxis, yAxis, zoomBehavior;
let baseXScale, baseYScale; // Base scales that never change (used for zoom rescaling)
let chartNarrator = null; // Narrator instance for visual analysis
let margin = { top: 0, right: 80, bottom: 30, left: 0 };
let width, height;
let chartWidth, chartHeight;
let currentZoomTransform = null; // Track current zoom state (initialized after D3 loads)
let chartInitialized = false; // Track if chart has been initialized with domains
let currentPriceLine = null; // Current price line element

// Helper function to set default chart view (3x zoom, 10% right margin, 5% top/bottom padding)
/**
 * Update y-axis domain to show only visible candles (90% of chart height)
 */
function updateYAxisFromVisibleCandles(data) {
    if (!baseYScale || !baseXScale || !data || data.length === 0) return;

    // Get the visible time range from the current x-axis domain
    const visibleTimeRange = baseXScale.domain();

    // Filter data to only include candles within the visible x-axis range
    const visibleData = data.filter(d =>
        d.timestamp >= visibleTimeRange[0] && d.timestamp <= visibleTimeRange[1]
    );

    if (visibleData.length === 0) {
        // Fallback to all data if no visible candles
        const minPrice = d3.min(data, d => d.low);
        const maxPrice = d3.max(data, d => d.high);
        const priceRange = maxPrice - minPrice;
        const domainRange = priceRange / 0.9;
        const priceCenter = (maxPrice + minPrice) / 2;
        const domainMin = priceCenter - domainRange / 2;
        const domainMax = priceCenter + domainRange / 2;
        baseYScale.domain([
            Math.max(0, domainMin),
            domainMax
        ]);
    } else {
        // Calculate min/max price from only visible candles
        const minPrice = d3.min(visibleData, d => d.low);
        const maxPrice = d3.max(visibleData, d => d.high);
        const priceRange = maxPrice - minPrice;

        // Calculate domain so visible price data occupies 90% of chart height
        const domainRange = priceRange / 0.9;

        // Center the price data in the domain, leaving 5% space at top and bottom
        const priceCenter = (maxPrice + minPrice) / 2;
        const domainMin = priceCenter - domainRange / 2;
        const domainMax = priceCenter + domainRange / 2;

        baseYScale.domain([
            Math.max(0, domainMin), // Don't go below 0 for price
            domainMax
        ]);
    }

    // Update yScale reference
    yScale = baseYScale;
}

function setDefaultChartView(data) {
    // Ensure scales have ranges set before setting domains
    if (!baseXScale.range() || baseXScale.range().length === 0) {
        baseXScale.range([0, chartWidth]);
    }
    if (!baseYScale.range() || baseYScale.range().length === 0) {
        baseYScale.range([chartHeight, 0]);
    }

    // For x-axis: zoom in 3x and leave 10% space on the right
    const fullTimeExtent = d3.extent(data, d => d.timestamp);
    const fullTimeRange = fullTimeExtent[1].getTime() - fullTimeExtent[0].getTime();

    // Zoom in 3x (show 1/3 = 33.33% of full range)
    const zoomedTimeRange = fullTimeRange / 3;

    // Position so last candle has 10% space on the right
    const rightEdge = fullTimeExtent[1].getTime(); // Last candle time
    const adjustedRightEdge = rightEdge + (zoomedTimeRange * 0.1);
    const adjustedLeftEdge = adjustedRightEdge - (zoomedTimeRange * 1.1);

    baseXScale.domain([
        new Date(adjustedLeftEdge),
        new Date(adjustedRightEdge)
    ]);

    // For y-axis: zoom to show price data of VISIBLE candles using 90% of available chart height
    updateYAxisFromVisibleCandles(data);

    // Update scales
    xScale = baseXScale;
    yScale = baseYScale;
}

// Performance optimization: cache and throttling
let renderAnimationFrame = null;
let updateThrottleTimer = null;
let candlestickContainer = null; // Cache container reference
let yAxisZoomArea = null; // Cache y-axis zoom area reference
let yAxisZoomBehavior = null; // Cache y-axis zoom behavior
let xAxisZoomArea = null; // Cache x-axis zoom area reference
let xAxisZoomBehavior = null; // Cache x-axis zoom behavior

// Store drag start position for y-axis zoom
let yAxisDragStartY = null;
let yAxisDragStartDomain = null;

// Store drag start position for x-axis zoom
let xAxisDragStartX = null;
let xAxisDragStartDomain = null;

// Store drag start position for chart panel drag
let chartDragStartX = null;
let chartDragStartY = null;
let chartDragStartXDomain = null;
let chartDragStartYDomain = null;

// Zoom limits (based on full data range, independent of main chart zoom)
let yAxisMinRange = null; // Will be set based on full data range
let yAxisMaxRange = null; // Will be set based on full data range
let xAxisMinRange = null; // Will be set based on full data range (in milliseconds)
let xAxisMaxRange = null; // Will be set based on full data range (in milliseconds)
let fullDataPriceRange = null; // Store full price range for limit calculations
let fullDataTimeRange = null; // Store full time range for limit calculations

// DOM Elements
const symbolSelect = document.getElementById('symbolSelect');
const timeframeSelect = document.getElementById('timeframeSelect');
const currentPriceEl = document.getElementById('currentPrice');
const priceChangeEl = document.getElementById('priceChange');
const volumeEl = document.getElementById('volume');
const statusEl = document.getElementById('status');
const themeToggleBtn = document.getElementById('themeToggle');
const fpsCounterEl = document.getElementById('fpsCounter');

// ------------------------------------------------------------
// FRAME TIMING / FPS COUNTER (matches display refresh rate)
// ------------------------------------------------------------
let lastFrameTime = null;
let smoothedFps = null;
let lastFpsDisplayTime = 0;

function recordFrameForFps() {
    if (!fpsCounterEl || typeof performance === 'undefined') return;

    const now = performance.now();

    if (lastFrameTime != null) {
        const delta = now - lastFrameTime;
        if (delta > 0) {
            const instantFps = 1000 / delta;
            // Exponential moving average to smooth jitter
            smoothedFps = smoothedFps == null
                ? instantFps
                : smoothedFps * 0.9 + instantFps * 0.1;

            // Only update DOM a few times per second
            if (now - lastFpsDisplayTime > 250) {
                fpsCounterEl.textContent = String(Math.round(smoothedFps));
                lastFpsDisplayTime = now;
            }
        }
    }

    lastFrameTime = now;
}

// ------------------------------------------------------------
// THEME TOGGLING (LIGHT / DARK)
// ------------------------------------------------------------
function applyTheme(theme) {
    const root = document.body; // enhanced-chart.css uses [data-theme="dark"]
    if (!root) return;

    if (theme === 'dark') {
        root.setAttribute('data-theme', 'dark');
    } else {
        root.setAttribute('data-theme', 'light'); // FIXED: Set to 'light' instead of removing
        theme = 'light';
    }

    // Optionally persist in localStorage so reload keeps choice
    try {
        window.localStorage.setItem('chartTheme', theme);
    } catch (_) {
        // Ignore storage errors
    }
}

function initThemeFromStorage() {
    let stored = null;
    try {
        stored = window.localStorage.getItem('chartTheme');
    } catch (_) {
        stored = null;
    }
    const prefersDark = window.matchMedia &&
        window.matchMedia('(prefers-color-scheme: dark)').matches;

    const initialTheme = stored || (prefersDark ? 'dark' : 'light');
    applyTheme(initialTheme);
}

function toggleTheme() {
    const root = document.body;
    if (!root) return;
    const isDark = root.getAttribute('data-theme') === 'dark';
    applyTheme(isDark ? 'light' : 'dark');
}

// Loading overlay helpers (visual only)
function showLoadingOverlay() {
    const loading = document.getElementById('loadingOverlay');
    if (loading) {
        loading.classList.remove('hidden');
    }
}

function hideLoadingOverlay() {
    const loading = document.getElementById('loadingOverlay');
    if (loading) {
        loading.classList.add('hidden');
    }
}

// Bento cards and narrator panel loading state helpers
function showPanelsLoading() {
    // Add loading class to all bento cards
    document.querySelectorAll('.bento-card').forEach(card => {
        card.classList.add('loading');
    });
    // Add loading class to narrator panel
    const narratorPanel = document.getElementById('narratorPanel');
    if (narratorPanel) {
        narratorPanel.classList.add('loading');
    }
}

function hidePanelsLoading() {
    // Remove loading class from all bento cards
    document.querySelectorAll('.bento-card').forEach(card => {
        card.classList.remove('loading');
    });
    // Remove loading class from narrator panel
    const narratorPanel = document.getElementById('narratorPanel');
    if (narratorPanel) {
        narratorPanel.classList.remove('loading');
    }
}

// Direction swings container reference
let directionSwingsContainer = null;

/**
 * Draw direction swings on chart - the 4 external swings used for HTF direction
 * @param {boolean} clear - If true, only clear existing markers
 */
async function drawDirectionSwings(clear = false) {
    // Ensure we have the chart group
    if (!g || !baseXScale || !baseYScale || !chartData) {
        console.warn('drawDirectionSwings: Chart not ready');
        return;
    }

    // Create or get container
    if (!directionSwingsContainer) {
        directionSwingsContainer = g.append('g')
            .attr('class', 'direction-swings-container')
            .attr('clip-path', 'url(#chart-clip)');
    }

    // Clear existing markers
    directionSwingsContainer.selectAll('*').remove();

    if (clear) return;

    try {
        // Fetch direction swings from core API
        const response = await fetch(`/api/core/analysis?symbol=${currentSymbol}&timeframe=${currentTimeframe}&periods=300`);
        const data = await response.json();

        if (!data.success || !data.direction_swings) {
            console.warn('drawDirectionSwings: No direction swing data');
            return;
        }

        const dirSwings = data.direction_swings;
        console.log(`📍 Drawing ${dirSwings.swings.length} direction swings (${dirSwings.using_external ? 'external' : 'all'})`);

        // Draw each swing
        dirSwings.swings.forEach((swing, i) => {
            // Match by timestamp - convert swing timestamp to Date
            const swingTime = new Date(swing.timestamp);

            // Find the closest candle by timestamp
            let candleIndex = -1;
            for (let j = 0; j < chartData.x.length; j++) {
                const candleTime = chartData.x[j];
                // Allow 1 minute tolerance for matching
                if (Math.abs(candleTime.getTime() - swingTime.getTime()) < 60000) {
                    candleIndex = j;
                    break;
                }
            }

            if (candleIndex === -1) {
                console.warn(`Swing timestamp ${swing.timestamp} not found in chart data`);
                return;
            }

            const candleTime = chartData.x[candleIndex];
            const x = baseXScale(candleTime);
            const y = baseYScale(swing.price);

            // Choose colors based on label
            let color, bgColor;
            if (swing.label === 'HH' || swing.label === 'HL') {
                color = '#22c55e'; // Green for bullish structure
                bgColor = 'rgba(34, 197, 94, 0.8)';
            } else if (swing.label === 'LH' || swing.label === 'LL') {
                color = '#ef4444'; // Red for bearish structure
                bgColor = 'rgba(239, 68, 68, 0.8)';
            } else {
                color = '#60a5fa'; // Blue for first H/L
                bgColor = 'rgba(96, 165, 250, 0.8)';
            }

            // Offset label above/below the price
            const yOffset = swing.kind === 'high' ? -20 : 20;

            // Draw marker circle
            directionSwingsContainer.append('circle')
                .attr('cx', x)
                .attr('cy', y)
                .attr('r', 5)
                .attr('fill', color)
                .attr('stroke', '#fff')
                .attr('stroke-width', 1.5)
                .style('pointer-events', 'none');

            // Draw label background
            const labelWidth = swing.label.length > 1 ? 28 : 18;
            directionSwingsContainer.append('rect')
                .attr('x', x - labelWidth / 2)
                .attr('y', y + yOffset - 8)
                .attr('width', labelWidth)
                .attr('height', 16)
                .attr('rx', 3)
                .attr('fill', bgColor)
                .style('pointer-events', 'none');

            // Draw label text
            directionSwingsContainer.append('text')
                .attr('x', x)
                .attr('y', y + yOffset)
                .attr('text-anchor', 'middle')
                .attr('dominant-baseline', 'middle')
                .attr('fill', '#fff')
                .attr('font-size', '10px')
                .attr('font-weight', 'bold')
                .attr('font-family', 'monospace')
                .style('pointer-events', 'none')
                .text(swing.label);

            // Draw price tag
            const priceText = swing.price.toLocaleString(undefined, { minimumFractionDigits: 0, maximumFractionDigits: 0 });
            const priceYOffset = swing.kind === 'high' ? -38 : 38;

            directionSwingsContainer.append('text')
                .attr('x', x)
                .attr('y', y + priceYOffset)
                .attr('text-anchor', 'middle')
                .attr('dominant-baseline', 'middle')
                .attr('fill', color)
                .attr('font-size', '9px')
                .attr('font-family', 'monospace')
                .style('pointer-events', 'none')
                .text(priceText);
        });

        console.log('✅ Direction swings drawn');
    } catch (error) {
        console.error('❌ Error drawing direction swings:', error);
    }
}

// Expose to window for testing
window.drawDirectionSwings = drawDirectionSwings;

/**
 * Wait for indicators-api.js functions to be available
 * LEGACY: indicators-api.js was removed - this is now a no-op stub
 * @returns {Promise<void>}
 */
async function waitForIndicatorsAPI(timeout = 5000) {
    // Legacy indicators API was removed - no-op
    return;
}

// Initialize chart when script is loaded, but ensure D3 is available first.
let marketChartInitAttempts = 0;

async function initMarketChart() {
    try {
        // Set initial theme before drawing
        initThemeFromStorage();

        await initializeChart();
        await waitForIndicatorsAPI();
        setupEventListeners();

        // Note: MarketNarrator is initialized from dashboard level, not here
        // The chart fragment just updates the narrator when data changes

        // Collect and export swings for multiple timeframes when chart loads
        try {
            collectAndExportSwings();
        } catch (e) {
            console.warn('collectAndExportSwings failed at init:', e);
        }

        // Initialize Core Engine for raw structure visualization
        try {
            if (typeof CoreEngine !== 'undefined' && g && baseXScale && baseYScale) {
                CoreEngine.init({
                    chartGroup: g,
                    xScale: baseXScale,
                    yScale: baseYScale,
                    symbol: currentSymbol,
                    timeframe: currentTimeframe,
                    candleCount: chartData.x.length || 400
                });
                console.log(`✅ CoreEngine initialized with ${chartData.x.length} candles`);
            }
        } catch (e) {
            console.warn('CoreEngine initialization failed:', e);
        }

        // Initialize Price Action Engine for candlestick patterns
        try {
            if (typeof PriceActionEngine !== 'undefined' && svg && baseXScale && baseYScale) {
                PriceActionEngine.init(svg.node(), {
                    symbol: currentSymbol,
                    timeframe: currentTimeframe
                });
                PriceActionEngine.updateScales(baseXScale, baseYScale);
                console.log(`✅ PriceActionEngine initialized`);
            }
        } catch (e) {
            console.warn('PriceActionEngine initialization failed:', e);
        }
    } catch (error) {
        console.error('Failed to initialize market chart:', error);
        // Ensure loading overlay is not left hanging
        try {
            hideLoadingOverlay();
        } catch (_) {
            // ignore
        }

        // Show error message to user
        const loading = document.getElementById('loadingOverlay');
        if (loading) {
            loading.innerHTML = `
                <div class="error-message">
                    <p style="color: #ef4444; font-weight: bold;">Failed to load chart</p>
                    <p style="color: #666;">${error.message || 'Unknown error'}</p>
                    <button onclick="location.reload()" style="margin-top: 10px; padding: 8px 16px; background: #007bff; color: white; border: none; border-radius: 4px; cursor: pointer;">Retry</button>
                </div>
            `;
            loading.classList.remove('hidden');
        }
    }
}

(function scheduleMarketChartInit() {
    // Wait for D3 to be available before initializing
    if (typeof d3 === 'undefined') {
        if (marketChartInitAttempts < 50) { // up to ~5s with 100ms interval
            marketChartInitAttempts += 1;
            console.log(`Waiting for D3.js... attempt ${marketChartInitAttempts}/50`);
            setTimeout(scheduleMarketChartInit, 100);
        } else {
            console.error('D3 not available after multiple attempts. Chart initialization aborted.');
            console.error('Make sure D3.js CDN is accessible: https://d3js.org/d3.v7.min.js');
            try {
                hideLoadingOverlay();
                const loading = document.getElementById('loadingOverlay');
                if (loading) {
                    loading.innerHTML = `
                        <div class="error-message">
                            <p style="color: #ef4444; font-weight: bold;">D3.js library failed to load</p>
                            <p style="color: #666;">Cannot initialize chart without D3.js</p>
                            <p style="color: #666; font-size: 12px;">Check your internet connection or console for details</p>
                            <button onclick="location.reload()" style="margin-top: 10px; padding: 8px 16px; background: #007bff; color: white; border: none; border-radius: 4px; cursor: pointer;">Retry</button>
                        </div>
                    `;
                    loading.classList.remove('hidden');
                }
            } catch (_) {
                // ignore
            }
        }
        return;
    }

    // D3 is ready, initialize chart
    console.log('D3.js loaded successfully, initializing market chart...');
    initMarketChart();
})();

/**
 * Update chart dimensions when container size changes (e.g., DevTools open/close)
 * Updates SVG, zoom-panel-area, clip-path, and scales to match new container size
 */
function updateChartDimensions() {
    const container = d3.select('#candlestickChart').node();
    if (!container) return false;

    const parentContainer = container.parentElement;
    if (!parentContainer) return false;

    const newWidth = parentContainer.clientWidth;
    const newHeight = parentContainer.clientHeight;

    // Skip if dimensions haven't changed or are invalid
    if (!newWidth || !newHeight || newWidth === 0 || newHeight === 0) return false;
    if (newWidth === width && newHeight === height) return false;

    console.log(`📐 Updating chart dimensions: ${width}x${height} → ${newWidth}x${newHeight}`);

    // Update global dimensions
    width = newWidth;
    height = newHeight;
    chartWidth = width - margin.left - margin.right;
    chartHeight = height - margin.top - margin.bottom;

    // Update SVG size
    svg.attr('width', width).attr('height', height);

    // Update clip path
    svg.select('#chart-clip rect')
        .attr('width', chartWidth)
        .attr('height', chartHeight);

    // Update zoom-panel-area
    svg.select('.zoom-panel-area')
        .attr('width', chartWidth)
        .attr('height', chartHeight + 60);

    // Update y-axis zoom area position and size
    svg.select('.y-axis-zoom-area')
        .attr('x', chartWidth + margin.left)
        .attr('y', margin.top)
        .attr('height', chartHeight);

    // Update x-axis zoom area position and size
    svg.select('.x-axis-zoom-area')
        .attr('x', margin.left)
        .attr('y', chartHeight + margin.top - 10)
        .attr('width', chartWidth);

    // Update scales ranges (preserve domains for current view)
    if (baseXScale) baseXScale.range([0, chartWidth]);
    if (baseYScale) baseYScale.range([chartHeight, 0]);
    if (xScale) xScale.range([0, chartWidth]);
    if (yScale) yScale.range([chartHeight, 0]);

    // Update axis positions
    if (xAxis) xAxis.attr('transform', `translate(0,${chartHeight})`);
    if (yAxis) yAxis.attr('transform', `translate(${chartWidth + 8},0)`);

    return true;
}

/**
 * Initialize D3.js chart
 */
async function initializeChart() {
    console.log('Starting chart initialization...');

    // Initialize zoom transform now that D3 is available
    if (currentZoomTransform === null && typeof d3 !== 'undefined') {
        currentZoomTransform = d3.zoomIdentity;
    }

    // Get container dimensions
    const container = d3.select('#candlestickChart').node();
    if (!container) {
        throw new Error('Chart container #candlestickChart not found');
    }
    console.log('Chart container found:', container);

    const parentContainer = container.parentElement;
    if (!parentContainer) {
        throw new Error('Chart parent container not found');
    }
    console.log('Parent container found:', parentContainer);

    width = parentContainer.clientWidth;
    height = parentContainer.clientHeight;

    console.log(`Container dimensions: ${width}x${height}`);

    if (!width || !height || width === 0 || height === 0) {
        throw new Error(`Invalid container dimensions: ${width}x${height}. Container may not be visible or properly sized.`);
    }

    chartWidth = width - margin.left - margin.right;
    chartHeight = height - margin.top - margin.bottom;

    console.log(`Chart dimensions: ${chartWidth}x${chartHeight}`);

    // Create SVG with crisp rendering
    svg = d3.select('#candlestickChart')
        .attr('width', width)
        .attr('height', height)
        .style('shape-rendering', 'geometricPrecision') // Smooth rendering for candlesticks
        .style('text-rendering', 'optimizeLegibility') // Better text rendering
        .style('image-rendering', '-webkit-optimize-contrast') // Better image rendering
        .style('image-rendering', 'crisp-edges'); // Crisp edges for images

    // Create main group
    g = svg.append('g')
        .attr('transform', `translate(${margin.left},${margin.top})`);

    // Create base scales (these never change - used for zoom rescaling)
    baseXScale = d3.scaleTime()
        .range([0, chartWidth]);

    baseYScale = d3.scaleLinear()
        .range([chartHeight, 0]);

    // Create working scales (these are the transformed versions)
    xScale = baseXScale.copy();
    yScale = baseYScale.copy();

    // Create clipping path to prevent overflow into axes (only once)
    // Remove existing defs if any
    svg.select('defs').remove();
    const defs = svg.append('defs');
    const clipPath = defs.append('clipPath')
        .attr('id', 'chart-clip');
    clipPath.append('rect')
        .attr('x', 0)
        .attr('y', 0)
        .attr('width', chartWidth)
        .attr('height', chartHeight);

    // Create axes
    xAxis = g.append('g')
        .attr('class', 'x-axis')
        .attr('transform', `translate(0,${chartHeight})`);

    // Position y-axis on the right side
    yAxis = g.append('g')
        .attr('class', 'y-axis')
        .attr('transform', `translate(${chartWidth + 8},0)`);

    // Create zoom panel area (chart + x-axis labels) with mouse wheel zoom and drag
    // Zoom from right edge (most recent time) to left
    const zoomPanelArea = svg.append('rect')
        .attr('class', 'zoom-panel-area')
        .attr('x', margin.left)
        .attr('y', margin.top)
        .attr('width', chartWidth)
        .attr('height', chartHeight + 60) // Include x-axis label area
        .attr('fill', 'transparent')
        .style('pointer-events', 'all') // Enable interactions
        .style('cursor', 'crosshair') // Show crosshair cursor
        .on('mousedown', function (event) {
            // Store initial state when drag starts
            // Get mouse position relative to the SVG
            const svgRect = svg.node().getBoundingClientRect();
            chartDragStartX = event.clientX - svgRect.left - margin.left;
            chartDragStartY = event.clientY - svgRect.top - margin.top;
            chartDragStartXDomain = baseXScale.domain().slice(); // Copy array
            chartDragStartYDomain = baseYScale.domain().slice(); // Copy array
            zoomPanelArea.style('cursor', 'crosshair'); // Maintain crosshair while dragging
        })
        .on('mousemove', function (event) {
            // Get mouse position relative to the SVG
            const svgRect = svg.node().getBoundingClientRect();
            const currentX = event.clientX - svgRect.left - margin.left;
            const currentY = event.clientY - svgRect.top - margin.top;

            // Update crosshair position (always, even during panning)
            if (currentX >= 0 && currentX <= chartWidth && currentY >= 0 && currentY <= chartHeight) {
                // Update vertical line (follows mouse X) with half-pixel alignment for crisp rendering
                crosshairVertical
                    .attr('x1', Math.round(currentX) + 0.5) // Half-pixel alignment for crisp 1px line
                    .attr('x2', Math.round(currentX) + 0.5) // Half-pixel alignment for crisp 1px line
                    .attr('y1', 0)
                    .attr('y2', chartHeight)
                    .style('display', 'block');

                // Update horizontal line (follows mouse Y) with half-pixel alignment for crisp rendering
                crosshairHorizontal
                    .attr('x1', 0)
                    .attr('x2', chartWidth)
                    .attr('y1', Math.round(currentY) + 0.5) // Half-pixel alignment for crisp 1px line
                    .attr('y2', Math.round(currentY) + 0.5) // Half-pixel alignment for crisp 1px line
                    .style('display', 'block');

                // Update price label (Y-axis) - positioned to align with Y-axis tick labels
                if (window._crosshairPriceLabel && baseYScale) {
                    const price = baseYScale.invert(currentY);
                    const priceText = price >= 1000 ? price.toLocaleString(undefined, { minimumFractionDigits: 2, maximumFractionDigits: 2 })
                        : price >= 1 ? price.toFixed(4)
                            : price.toFixed(6);

                    const priceLabel = window._crosshairPriceLabel;
                    const labelText = priceLabel.select('text');
                    const labelBg = priceLabel.select('rect');

                    labelText.text(priceText);

                    // Get text dimensions for background
                    const textNode = labelText.node();
                    const textBBox = textNode ? textNode.getBBox() : { width: 70, height: 14 };
                    const padding = 3;

                    // Position label on Y-axis (right side, aligned with axis ticks at chartWidth + 8)
                    const labelX = margin.left + chartWidth + 12;
                    const labelY = margin.top + currentY;

                    labelBg
                        .attr('x', labelX - padding)
                        .attr('y', labelY - textBBox.height / 2 - padding)
                        .attr('width', textBBox.width + padding * 2)
                        .attr('height', textBBox.height + padding * 2);

                    labelText
                        .attr('x', labelX)
                        .attr('y', labelY);

                    priceLabel.style('display', 'block');
                }

                // Update time label (X-axis) - positioned to align with X-axis tick labels
                if (window._crosshairTimeLabel && baseXScale) {
                    const time = baseXScale.invert(currentX);
                    const timeText = d3.timeFormat('%b %d, %H:%M')(time);

                    const timeLabel = window._crosshairTimeLabel;
                    const labelText = timeLabel.select('text');
                    const labelBg = timeLabel.select('rect');

                    labelText.text(timeText);

                    // Get text dimensions for background
                    const textNode = labelText.node();
                    const textBBox = textNode ? textNode.getBBox() : { width: 90, height: 14 };
                    const padding = 3;

                    // Position label on X-axis (bottom, at chartHeight + bottom margin area)
                    const labelX = margin.left + currentX;
                    const labelY = margin.top + chartHeight + 15;

                    labelBg
                        .attr('x', labelX - textBBox.width / 2 - padding)
                        .attr('y', labelY - textBBox.height / 2 - padding)
                        .attr('width', textBBox.width + padding * 2)
                        .attr('height', textBBox.height + padding * 2);

                    labelText
                        .attr('x', labelX)
                        .attr('y', labelY);


                    timeLabel.style('display', 'block');
                }
            } else {
                // Hide if outside chart bounds
                crosshairVertical.style('display', 'none');
                crosshairHorizontal.style('display', 'none');
                if (window._crosshairPriceLabel) window._crosshairPriceLabel.style('display', 'none');
                if (window._crosshairTimeLabel) window._crosshairTimeLabel.style('display', 'none');
            }

            // Handle panning if mouse button is pressed
            if (event.buttons === 1 && chartDragStartX !== null && chartDragStartY !== null &&
                chartDragStartXDomain && chartDragStartYDomain) {
                // Prevent default to avoid text selection
                event.preventDefault();

                // Calculate drag distances in chart coordinates
                const deltaX = currentX - chartDragStartX;
                const deltaY = currentY - chartDragStartY;

                // === HORIZONTAL PANNING (X-axis) ===
                // Convert pixel movement to time movement
                // Maintain the same time range (zoom level) - only pan, don't zoom
                const startXRange = chartDragStartXDomain[1].getTime() - chartDragStartXDomain[0].getTime();
                const pixelsPerTime = chartWidth / startXRange;
                const timeDelta = -deltaX / pixelsPerTime; // Negative because drag right should move left in time

                // Calculate new domain - maintain the same range (zoom level)
                const newStartTime = chartDragStartXDomain[0].getTime() + timeDelta;
                const newEndTime = chartDragStartXDomain[1].getTime() + timeDelta;

                // Get full data range to prevent panning beyond data bounds
                let finalStartTime = newStartTime;
                let finalEndTime = newEndTime;

                if (chartData && chartData.x && chartData.x.length > 0) {
                    const fullDataStart = chartData.x[0].getTime();
                    const fullDataEnd = chartData.x[chartData.x.length - 1].getTime();

                    // Only clamp if the entire visible range is outside the data bounds
                    // Allow partial overlap for flexible panning
                    if (finalEndTime < fullDataStart) {
                        // Entire view is before data start - clamp to start
                        finalStartTime = fullDataStart;
                        finalEndTime = fullDataStart + startXRange;
                    } else if (finalStartTime > fullDataEnd) {
                        // Entire view is after data end - clamp to end
                        finalEndTime = fullDataEnd;
                        finalStartTime = fullDataEnd - startXRange;
                    }
                    // Otherwise allow partial overlap - user can pan to see edges
                }

                // === VERTICAL PANNING (Y-axis) ===
                // Convert pixel movement to price movement
                // Maintain the same price range (zoom level) - only pan, don't zoom
                const startYRange = chartDragStartYDomain[1] - chartDragStartYDomain[0];
                const pixelsPerPrice = chartHeight / startYRange;
                const priceDelta = deltaY / pixelsPerPrice; // Positive deltaY (drag down) should move price view up (show lower prices)

                // Calculate new domain - maintain the same range (zoom level)
                // Drag down = move view up = show lower prices = increase min and max by same amount
                // Drag up = move view down = show higher prices = decrease min and max by same amount
                const newMinPrice = chartDragStartYDomain[0] + priceDelta;
                const newMaxPrice = chartDragStartYDomain[1] + priceDelta;

                // Allow panning beyond data bounds for flexibility (no clamping)
                // Users can pan to see extended price ranges
                let finalMinPrice = newMinPrice;
                let finalMaxPrice = newMaxPrice;

                // Update domains if ranges are maintained (same zoom levels)
                // Check ranges separately so one axis can pan even if the other hits a boundary
                let xUpdated = false;
                let yUpdated = false;

                const newXRange = finalEndTime - finalStartTime;
                const newYRange = finalMaxPrice - finalMinPrice;

                // Update X-axis if range is maintained
                if (Math.abs(newXRange - startXRange) < 1 && finalStartTime < finalEndTime) {
                    baseXScale.domain([new Date(finalStartTime), new Date(finalEndTime)]);
                    xScale = baseXScale;
                    xUpdated = true;
                }

                // Update Y-axis if range is maintained (allow any price range, no clamping)
                if (Math.abs(newYRange - startYRange) < 0.01 && finalMinPrice < finalMaxPrice) {
                    baseYScale.domain([finalMinPrice, finalMaxPrice]);
                    yScale = baseYScale;
                    yUpdated = true;
                }

                // Don't auto-update Y-axis during horizontal pan/zoom - keep current y-axis domain
                // This prevents candlesticks from shifting when zooming horizontally
                // Y-axis should only change when user explicitly zooms vertically or resets chart

                // Update chart if either axis changed
                if (xUpdated || yUpdated) {
                    // Cancel any ongoing structure animations before updating
                    if (typeof window.cancelStructureAnimations === 'function') {
                        window.cancelStructureAnimations();
                    }

                    // Update chart
                    if (renderAnimationFrame) {
                        cancelAnimationFrame(renderAnimationFrame);
                    }
                    renderAnimationFrame = requestAnimationFrame(() => {
                        updateAxesAndGrid();
                        updateCandlesticks();
                        updateStructureRenders(); // Update structure positions after pan
                        if (updateThrottleTimer) {
                            clearTimeout(updateThrottleTimer);
                            updateThrottleTimer = null;
                        }
                        updateChartDisplayImmediate();
                        recordFrameForFps();

                        // Update narrator scales after pan
                        if (chartNarrator && xUpdated) {
                            chartNarrator.updateScales(xScale, yScale);
                        }

                        // Update Core Engine annotations after pan
                        if (typeof CoreEngine !== 'undefined' && CoreEngine.updateScales) {
                            CoreEngine.updateScales(xScale, yScale);
                        }
                        // Update Price Action Engine annotations after pan
                        if (typeof PriceActionEngine !== 'undefined' && PriceActionEngine.updateScales) {
                            PriceActionEngine.updateScales(xScale, yScale);
                        }
                        // Update Two-Candle Patterns after pan
                        if (typeof TwoCandlePatterns !== 'undefined' && TwoCandlePatterns.updateScales) {
                            TwoCandlePatterns.updateScales(xScale, yScale);
                        }
                        // Update Single-Candle Patterns after pan
                        if (typeof SingleCandlePatterns !== 'undefined' && SingleCandlePatterns.updateScales) {
                            SingleCandlePatterns.updateScales(xScale, yScale);
                        }
                        // Update Three-Candle Patterns after pan
                        if (typeof ThreeCandlePatterns !== 'undefined' && ThreeCandlePatterns.updateScales) {
                            ThreeCandlePatterns.updateScales(xScale, yScale);
                        }
                        // Update Trendlines after pan
                        if (typeof Trendlines !== 'undefined' && Trendlines.updateScales) {
                            Trendlines.updateScales(xScale, yScale);
                        }
                        // Update Chart Patterns after pan
                        if (typeof ChartPatterns !== 'undefined' && ChartPatterns.updateScales) {
                            ChartPatterns.updateScales(xScale, yScale);
                        }
                        // Update Indicators after pan
                        if (typeof IndicatorEngine !== 'undefined' && IndicatorEngine.refresh) {
                            IndicatorEngine.refresh();
                        }
                    });
                }
            }
            // Crosshair is updated at the beginning of this handler, so it moves with the chart during panning
        })
        .on('mouseup', function (event) {
            // Reset drag state
            chartDragStartX = null;
            chartDragStartY = null;
            chartDragStartXDomain = null;
            chartDragStartYDomain = null;
            zoomPanelArea.style('cursor', 'grab'); // Reset cursor
        })
        .on('mouseleave', function (event) {
            // Reset drag state if mouse leaves area
            chartDragStartX = null;
            chartDragStartY = null;
            chartDragStartXDomain = null;
            chartDragStartYDomain = null;
            zoomPanelArea.style('cursor', 'grab'); // Reset cursor
        })
        .on('wheel', function (event) {
            // Prevent default scrolling
            event.preventDefault();
            event.stopPropagation();

            // Calculate zoom factor from wheel delta
            const deltaY = event.deltaY;
            const baseZoomSpeed = 0.05; // Base sensitivity
            let zoomFactor = 1;

            if (deltaY > 0) {
                // Wheel down = zoom in (smaller time range) - INVERTED
                zoomFactor = 1 - baseZoomSpeed;
            } else if (deltaY < 0) {
                // Wheel up = zoom out (larger time range) - INVERTED
                zoomFactor = 1 + baseZoomSpeed;
            } else {
                return; // No change
            }

            // Apply zoom to x-domain - always zoom from the right edge (most recent time)
            const baseXDomain = baseXScale.domain();
            const xDomainRange = baseXDomain[1].getTime() - baseXDomain[0].getTime();
            // Keep the right edge (end time) fixed, adjust only the left edge
            const rightEdge = baseXDomain[1].getTime(); // Most recent time - keep this fixed
            let newXDomainRange = xDomainRange / zoomFactor;

            // Apply zoom limits
            if (xAxisMinRange !== null && newXDomainRange < xAxisMinRange) {
                newXDomainRange = xAxisMinRange;
            }
            if (xAxisMaxRange !== null && newXDomainRange > xAxisMaxRange) {
                newXDomainRange = xAxisMaxRange;
            }

            const newXDomain = [
                new Date(rightEdge - newXDomainRange), // Adjust left edge
                new Date(rightEdge) // Keep right edge fixed
            ];

            if (newXDomainRange > 0 && newXDomain[0].getTime() < newXDomain[1].getTime()) {
                baseXScale.domain(newXDomain);

                // Update scales
                xScale = baseXScale;

                // Don't update Y-axis during horizontal zoom - keep current y-axis domain

                // Cancel any ongoing structure animations before updating
                if (typeof window.cancelStructureAnimations === 'function') {
                    window.cancelStructureAnimations();
                }

                // Update chart
                if (renderAnimationFrame) {
                    cancelAnimationFrame(renderAnimationFrame);
                }
                renderAnimationFrame = requestAnimationFrame(() => {
                    updateAxesAndGrid();
                    updateCandlesticks();
                    updateStructureRenders(); // Update structure positions after zoom
                    if (updateThrottleTimer) {
                        clearTimeout(updateThrottleTimer);
                        updateThrottleTimer = null;
                    }
                    updateChartDisplayImmediate();
                    recordFrameForFps();

                    // Update narrator scales after zoom
                    if (chartNarrator) {
                        chartNarrator.updateScales(xScale, yScale);
                    }

                    // Update Core Engine annotations after zoom
                    if (typeof CoreEngine !== 'undefined' && CoreEngine.updateScales) {
                        CoreEngine.updateScales(xScale, yScale);
                    }
                    // Update Price Action Engine annotations after zoom
                    if (typeof PriceActionEngine !== 'undefined' && PriceActionEngine.updateScales) {
                        PriceActionEngine.updateScales(xScale, yScale);
                    }
                    // Update Two-Candle Patterns after zoom
                    if (typeof TwoCandlePatterns !== 'undefined' && TwoCandlePatterns.updateScales) {
                        TwoCandlePatterns.updateScales(xScale, yScale);
                    }
                    // Update Single-Candle Patterns after zoom
                    if (typeof SingleCandlePatterns !== 'undefined' && SingleCandlePatterns.updateScales) {
                        SingleCandlePatterns.updateScales(xScale, yScale);
                    }
                    // Update Three-Candle Patterns after zoom
                    if (typeof ThreeCandlePatterns !== 'undefined' && ThreeCandlePatterns.updateScales) {
                        ThreeCandlePatterns.updateScales(xScale, yScale);
                    }
                    // Update Trendlines after zoom
                    if (typeof Trendlines !== 'undefined' && Trendlines.updateScales) {
                        Trendlines.updateScales(xScale, yScale);
                    }
                    // Update Chart Patterns after zoom
                    if (typeof ChartPatterns !== 'undefined' && ChartPatterns.updateScales) {
                        ChartPatterns.updateScales(xScale, yScale);
                    }
                    // Update Indicators after zoom
                    if (typeof IndicatorEngine !== 'undefined' && IndicatorEngine.refresh) {
                        IndicatorEngine.refresh();
                    }
                });
            }
        });

    // Create separate zoom behavior for y-axis (vertical zoom only)
    yAxisZoomBehavior = d3.zoom()
        .scaleExtent([0.5, 20])
        .filter((event) => {
            // Allow all mouse and touch events on y-axis
            return event.type === 'wheel' || event.type === 'mousedown' || event.type === 'mousemove' || event.type === 'mouseup' || event.type.startsWith('touch');
        })
        .on('zoom', handleYAxisZoom);

    // Apply zoom to y-axis area (right side of chart) - only the y-axis label area
    yAxisZoomArea = svg.append('rect')
        .attr('class', 'y-axis-zoom-area')
        .attr('x', chartWidth + margin.left)
        .attr('y', margin.top)
        .attr('width', 80)
        .attr('height', chartHeight)
        .attr('fill', 'transparent')
        .attr('cursor', 'ns-resize')
        .style('pointer-events', 'all')
        .on('wheel', function (event) {
            // Prevent default behavior and handle wheel zoom
            event.preventDefault();
            event.stopPropagation();

            // Calculate vertical position in y-axis label area (0 = bottom, 1 = top)
            const rect = this.getBoundingClientRect();
            const mouseY = event.clientY - rect.top;
            const positionFromBottom = 1 - (mouseY / rect.height); // 0 at top, 1 at bottom

            // Calculate sensitivity multiplier based on vertical position
            // At bottom (positionFromBottom = 1): multiplier = 1.0 (100% sensitivity)
            // At top (positionFromBottom = 0): multiplier = 0.35 (35% sensitivity)
            const sensitivityMultiplier = 0.35 + (positionFromBottom * 0.65);

            // Calculate zoom factor from wheel delta
            const deltaY = event.deltaY;
            const baseZoomSpeed = 0.05; // Base sensitivity
            const zoomSpeed = baseZoomSpeed * sensitivityMultiplier;
            let zoomFactor = 1;

            if (deltaY > 0) {
                // Scroll down = zoom in (smaller range) - INVERTED
                zoomFactor = 1 - zoomSpeed;
            } else if (deltaY < 0) {
                // Scroll up = zoom out (larger range) - INVERTED
                zoomFactor = 1 + zoomSpeed;
            } else {
                return; // No change
            }

            // Apply zoom to y-domain - always zoom from vertical center
            const baseYDomain = baseYScale.domain();
            const yDomainRange = baseYDomain[1] - baseYDomain[0];
            // Always use the center of the current price domain as zoom center
            const priceCenterY = (baseYDomain[0] + baseYDomain[1]) / 2;
            let newYDomainRange = yDomainRange / zoomFactor;

            // Apply zoom limits
            if (yAxisMinRange !== null && newYDomainRange < yAxisMinRange) {
                newYDomainRange = yAxisMinRange;
            }
            if (yAxisMaxRange !== null && newYDomainRange > yAxisMaxRange) {
                newYDomainRange = yAxisMaxRange;
            }

            const newYDomain = [
                priceCenterY - newYDomainRange / 2,
                priceCenterY + newYDomainRange / 2
            ];

            if (newYDomainRange > 0 && newYDomain[0] < newYDomain[1]) {
                baseYScale.domain(newYDomain);

                // Update working scale (no transform needed - we use baseYScale directly)
                yScale = baseYScale;

                // Update chart
                if (renderAnimationFrame) {
                    cancelAnimationFrame(renderAnimationFrame);
                }
                renderAnimationFrame = requestAnimationFrame(() => {
                    updateAxesAndGrid();
                    updateCandlesticks();
                    updateStructureRenders(); // Update structure positions after zoom
                    if (updateThrottleTimer) {
                        clearTimeout(updateThrottleTimer);
                        updateThrottleTimer = null;
                    }
                    updateChartDisplayImmediate();
                    recordFrameForFps();
                });
            }
        })
        .call(yAxisZoomBehavior);

    // Create separate zoom behavior for x-axis (horizontal zoom only)
    xAxisZoomBehavior = d3.zoom()
        .scaleExtent([0.5, 20])
        .filter((event) => {
            // Allow all mouse and touch events on x-axis
            return event.type === 'wheel' || event.type === 'mousedown' || event.type === 'mousemove' || event.type === 'mouseup' || event.type.startsWith('touch');
        })
        .on('zoom', handleXAxisZoom);

    // Apply zoom to x-axis area (bottom of chart) - only the x-axis label area
    xAxisZoomArea = svg.append('rect')
        .attr('class', 'x-axis-zoom-area')
        .attr('x', margin.left)
        .attr('y', chartHeight + margin.top - 10) // Move up 10px so it's fully visible
        .attr('width', chartWidth)
        .attr('height', 40) // Reduced height
        .attr('fill', 'transparent')
        .attr('cursor', 'ew-resize')
        .style('pointer-events', 'all')
        .on('wheel', function (event) {
            // Prevent default behavior and handle wheel zoom
            event.preventDefault();
            event.stopPropagation();

            // Calculate zoom factor from wheel delta (same as zoom-panel-area)
            const deltaY = event.deltaY;
            const baseZoomSpeed = 0.05; // Base sensitivity
            let zoomFactor = 1;

            if (deltaY > 0) {
                // Wheel down = zoom in (smaller time range) - INVERTED
                zoomFactor = 1 - baseZoomSpeed;
            } else if (deltaY < 0) {
                // Wheel up = zoom out (larger time range) - INVERTED
                zoomFactor = 1 + baseZoomSpeed;
            } else {
                return; // No change
            }

            // Apply zoom to x-domain - always zoom from the right edge (most recent time)
            const baseXDomain = baseXScale.domain();
            const xDomainRange = baseXDomain[1].getTime() - baseXDomain[0].getTime();
            // Keep the right edge (end time) fixed, adjust only the left edge
            const rightEdge = baseXDomain[1].getTime(); // Most recent time - keep this fixed
            let newXDomainRange = xDomainRange / zoomFactor;

            // Apply zoom limits
            if (xAxisMinRange !== null && newXDomainRange < xAxisMinRange) {
                newXDomainRange = xAxisMinRange;
            }
            if (xAxisMaxRange !== null && newXDomainRange > xAxisMaxRange) {
                newXDomainRange = xAxisMaxRange;
            }

            const newXDomain = [
                new Date(rightEdge - newXDomainRange), // Adjust left edge
                new Date(rightEdge) // Keep right edge fixed
            ];

            if (newXDomainRange > 0 && newXDomain[0].getTime() < newXDomain[1].getTime()) {
                baseXScale.domain(newXDomain);

                // Update scales
                xScale = baseXScale;

                // Don't update Y-axis during horizontal zoom - keep current y-axis domain

                // Cancel any ongoing structure animations before updating
                if (typeof window.cancelStructureAnimations === 'function') {
                    window.cancelStructureAnimations();
                }

                // Update chart
                if (renderAnimationFrame) {
                    cancelAnimationFrame(renderAnimationFrame);
                }
                renderAnimationFrame = requestAnimationFrame(() => {
                    updateAxesAndGrid();
                    updateCandlesticks();
                    updateStructureRenders(); // Update structure positions after zoom
                    if (updateThrottleTimer) {
                        clearTimeout(updateThrottleTimer);
                        updateThrottleTimer = null;
                    }
                    updateChartDisplayImmediate();
                    recordFrameForFps();

                    // Update narrator scales after zoom
                    if (chartNarrator) {
                        chartNarrator.updateScales(xScale, yScale);
                    }
                });
            }
        })
        .call(xAxisZoomBehavior);

    // Create chart title as overlay on top-left of zoom-panel-area with glass effect background
    const titleMargin = { top: 15, left: 15 }; // Margin from top and left edges
    const titlePadding = { top: 6, right: 12, bottom: 6, left: 12 }; // Padding around text

    // Create drop shadow filter for the title (reuse existing defs)
    const existingDefs = svg.select('defs');
    const filter = existingDefs.append('filter')
        .attr('id', 'chart-title-shadow')
        .attr('x', '-50%')
        .attr('y', '-50%')
        .attr('width', '200%')
        .attr('height', '200%');

    filter.append('feGaussianBlur')
        .attr('in', 'SourceAlpha')
        .attr('stdDeviation', 3)
        .attr('result', 'blur');

    filter.append('feOffset')
        .attr('in', 'blur')
        .attr('dx', 0)
        .attr('dy', 3)
        .attr('result', 'offsetBlur');

    const feComponentTransfer = filter.append('feComponentTransfer')
        .attr('in', 'offsetBlur');

    feComponentTransfer.append('feFuncA')
        .attr('type', 'linear')
        .attr('slope', 0.6); // Increased shadow opacity

    filter.append('feMerge')
        .append('feMergeNode')
        .attr('in', 'ComponentTransfer');

    filter.append('feMerge')
        .append('feMergeNode')
        .attr('in', 'SourceGraphic');

    // Create a group for the title (background + text)
    const chartTitleGroup = svg.append('g')
        .attr('class', 'chart-title-group')
        .attr('transform', `translate(${titleMargin.left},${titleMargin.top})`)
        .style('pointer-events', 'none'); // Don't interfere with zoom/pan interactions

    // Create glass effect background rectangle
    const titleText = `${currentSymbol} - ${currentTimeframe}`;
    const titleTextNode = svg.append('text')
        .attr('class', 'chart-title-temp')
        .attr('x', 0)
        .attr('y', 0)
        .style('font-size', '14px')
        .style('font-weight', '600')
        .style('visibility', 'hidden')
        .text(titleText);

    const textBBox = titleTextNode.node().getBBox();
    titleTextNode.remove();

    // Calculate background dimensions
    const bgWidth = textBBox.width + titlePadding.left + titlePadding.right;
    const bgHeight = textBBox.height + titlePadding.top + titlePadding.bottom;

    // Glass effect background with shadow applied to border
    chartTitleGroup.append('rect')
        .attr('class', 'chart-title-bg')
        .attr('x', 0)
        .attr('y', 0)
        .attr('width', bgWidth)
        .attr('height', bgHeight)
        .attr('rx', 8) // Rounded corners
        .attr('ry', 8)
        .style('fill', 'rgba(255, 255, 255, 0.85)') // Semi-transparent white
        .style('backdrop-filter', 'blur(10px)') // Glass blur effect
        .style('-webkit-backdrop-filter', 'blur(10px)') // Safari support
        .style('stroke', 'rgba(0, 0, 0, 0.1)') // Subtle border
        .style('stroke-width', '1px')
        .style('filter', 'url(#chart-title-shadow)'); // Drop shadow applied to border

    // Title text - center vertically within the background
    const chartTitle = chartTitleGroup.append('text')
        .attr('class', 'chart-title')
        .attr('x', titlePadding.left)
        .attr('y', bgHeight / 2) // Center vertically in the background
        .attr('text-anchor', 'start')
        .attr('dominant-baseline', 'middle') // Center text vertically
        .style('font-size', '14px')
        .style('font-weight', '600')
        .style('fill', '#1a1a1a')
        .text(titleText);

    // Update title when symbol/timeframe changes
    const updateTitle = () => {
        const newText = `${currentSymbol} - ${currentTimeframe}`;
        chartTitleGroup.select('.chart-title').text(newText);

        // Update background size to match new text
        const tempText = svg.append('text')
            .attr('class', 'chart-title-temp')
            .attr('x', 0)
            .attr('y', 0)
            .style('font-size', '14px')
            .style('font-weight', '600')
            .style('visibility', 'hidden')
            .text(newText);

        const newBBox = tempText.node().getBBox();
        tempText.remove();

        const newBgWidth = newBBox.width + titlePadding.left + titlePadding.right;
        const newBgHeight = newBBox.height + titlePadding.top + titlePadding.bottom;

        chartTitleGroup.select('.chart-title-bg')
            .attr('width', newBgWidth)
            .attr('height', newBgHeight);

        // Update text position to stay centered
        chartTitleGroup.select('.chart-title')
            .attr('y', newBgHeight / 2);
    };

    // Store update function for later use
    window.updateChartTitle = updateTitle;

    // Create candlestick container (only once, reused for performance)
    candlestickContainer = g.append('g')
        .attr('class', 'candlestick-container')
        .attr('clip-path', 'url(#chart-clip)');

    // Create crosshair container for cursor tracking
    const crosshairContainer = g.append('g')
        .attr('class', 'crosshair-container')
        .attr('clip-path', 'url(#chart-clip)')
        .style('pointer-events', 'none'); // Don't interfere with interactions

    // Create crosshair lines (initially hidden)
    const crosshairVertical = crosshairContainer.append('line')
        .attr('class', 'crosshair-vertical')
        .style('stroke', 'rgba(0, 0, 0, 0.17)') // 17% opacity
        .style('stroke-width', '1px')
        .style('stroke-dasharray', '4,4') // Dotted line
        .style('shape-rendering', 'crispEdges') // Crisp lines
        .style('display', 'none');

    const crosshairHorizontal = crosshairContainer.append('line')
        .attr('class', 'crosshair-horizontal')
        .style('stroke', 'rgba(0, 0, 0, 0.17)') // 17% opacity
        .style('stroke-width', '1px')
        .style('stroke-dasharray', '4,4') // Dotted line
        .style('shape-rendering', 'crispEdges') // Crisp lines
        .style('display', 'none');

    // Create crosshair price label (Y-axis) - positioned on right side
    const crosshairPriceLabel = svg.append('g')
        .attr('class', 'crosshair-price-label')
        .style('display', 'none')
        .style('pointer-events', 'none');

    crosshairPriceLabel.append('rect')
        .attr('class', 'crosshair-label-bg')
        .attr('fill', '#1a1a2e')
        .attr('rx', 3)
        .attr('ry', 3);

    crosshairPriceLabel.append('text')
        .attr('class', 'crosshair-label-text')
        .attr('fill', '#e0e0e0')
        .attr('font-size', '11px')
        .attr('font-family', 'monospace')
        .attr('text-anchor', 'start')
        .attr('dominant-baseline', 'middle');

    // Create crosshair time label (X-axis) - positioned at bottom
    const crosshairTimeLabel = svg.append('g')
        .attr('class', 'crosshair-time-label')
        .style('display', 'none')
        .style('pointer-events', 'none');

    crosshairTimeLabel.append('rect')
        .attr('class', 'crosshair-label-bg')
        .attr('fill', '#1a1a2e')
        .attr('rx', 3)
        .attr('ry', 3);

    crosshairTimeLabel.append('text')
        .attr('class', 'crosshair-label-text')
        .attr('fill', '#e0e0e0')
        .attr('font-size', '11px')
        .attr('font-family', 'monospace')
        .attr('text-anchor', 'middle')
        .attr('dominant-baseline', 'middle');

    // Store label references globally for mousemove handler
    window._crosshairPriceLabel = crosshairPriceLabel;
    window._crosshairTimeLabel = crosshairTimeLabel;

    // Crosshair is handled within the main mousemove handler (see zoomPanelArea.on('mousemove'))

    // Create current price line container
    const currentPriceLineContainer = g.append('g')
        .attr('class', 'current-price-line-container')
        .attr('clip-path', 'url(#chart-clip)')
        .style('pointer-events', 'none'); // Don't interfere with interactions

    // Create current price line (initially hidden) - now uses candle colors
    currentPriceLine = currentPriceLineContainer.append('line')
        .attr('class', 'current-price-line')
        .style('stroke', 'var(--candle-up, #089981)') // Default to bullish green
        .style('stroke-width', '1px')
        .style('stroke-dasharray', '4,4') // Dashed line
        .style('shape-rendering', 'crispEdges') // Crisp lines
        .style('display', 'none');

    // Create current price badge container (positioned on Y-axis)
    const currentPriceBadgeContainer = svg.append('g')
        .attr('class', 'current-price-badge-container')
        .style('pointer-events', 'none')
        .style('display', 'none');

    // Badge background (pill shape)
    currentPriceBadgeContainer.append('rect')
        .attr('class', 'current-price-badge-bg')
        .attr('height', 22)
        .attr('rx', 3)
        .attr('ry', 3);

    // Arrow pointer
    currentPriceBadgeContainer.append('path')
        .attr('class', 'current-price-badge-arrow');

    // Badge text
    currentPriceBadgeContainer.append('text')
        .attr('class', 'current-price-badge-text')
        .attr('dominant-baseline', 'middle')
        .attr('text-anchor', 'start')
        .style('fill', '#ffffff')
        .style('font-size', '11px')
        .style('font-weight', '600')
        .style('font-family', '-apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif');

    // Store reference for updates
    window._currentPriceBadge = currentPriceBadgeContainer;

    // Create grid lines (will be updated in renderChart)
    // Grid lines are created dynamically in renderChart() to match current scale domains

    // Initialize narrator system for visual analysis
    try {
        console.log('🎬 Initializing narrator system...');
        const chartConfig = {
            svg: svg.node(),
            g: g.node(),
            xScale,
            yScale,
            chartData
        };
        console.log('📋 Chart config:', chartConfig);
        chartNarrator = createChartNarrator(chartConfig, {
            showToggleButton: false,  // We use our own button in the toolbar
            initiallyVisible: false,
            apiBaseUrl: 'http://localhost:8000'
        });
        console.log('🔧 chartNarrator created:', chartNarrator);

        // Initialize narrator with D3 elements
        await chartNarrator.init(g, xScale, yScale, chartData);
        console.log('✅ Chart narrator initialized and ready');
    } catch (error) {
        console.error('❌ Failed to initialize narrator:', error);
        console.error('Error stack:', error.stack);
    }

    // Load initial data
    await loadHistoricalData();

    // Automatically start real-time updates after chart is initialized
    await startUpdate();
}

// ============================================================================
// VIEWPORT-BASED CANDLE LOADING
// ============================================================================

/**
 * Get how many candles can fit in the current viewport.
 * Based on current chart width and candle rendering width
 */
function getViewportCandleCapacity() {
    const viewportWidth = chartWidth || 800; // Fallback if not initialized
    const candleWidth = DEFAULT_CANDLE_WIDTH_PX; // ~8px per candle at default zoom
    return Math.ceil(viewportWidth / candleWidth) + LAZY_LOAD_THRESHOLD;
}
// Expose for other modules (e.g., ConsolePrint analysis)
window.getViewportCandleCapacity = getViewportCandleCapacity;

/**
 * Get initial load count based on viewport capacity
 */
function getInitialLoadCount() {
    const capacity = getViewportCandleCapacity();
    return Math.max(200, capacity * INITIAL_CANDLE_MULTIPLIER); // At least 200, or 2x viewport
}

/**
 * Check if we need to load more historical candles
 * Called when panning left or zooming out
 */
function checkNeedMoreCandles() {
    if (isLoadingMoreCandles || !hasMoreHistoricalData || !xScale) return false;

    const visibleDomain = xScale.domain();
    if (!visibleDomain || !chartData.x || chartData.x.length === 0) return false;

    const oldestVisibleTime = visibleDomain[0];
    const oldestLoadedTime = chartData.x[0];

    // Calculate how many candles are buffered on the left
    const bufferCandlesLeft = chartData.x.findIndex(t => t >= oldestVisibleTime);

    // Need more if we're within threshold of the oldest loaded data
    return bufferCandlesLeft >= 0 && bufferCandlesLeft < LAZY_LOAD_THRESHOLD;
}

/**
 * Update analysis engines with new candle count and reload their data
 * Called when more historical candles are loaded via pan/zoom
 */
function updateEnginesWithCandleCount(newCandleCount) {
    console.log(`🔄 Updating engines with ${newCandleCount} candles...`);

    try {
        // Update CoreEngine
        if (typeof CoreEngine !== 'undefined' && CoreEngine.setCandleCount) {
            CoreEngine.setCandleCount(newCandleCount);
            CoreEngine.loadAnalysis(newCandleCount);
            console.log(`✅ CoreEngine updated with ${newCandleCount} candles`);
        }
    } catch (e) {
        console.warn('Failed to update CoreEngine:', e);
    }
}

/**
 * Load more historical candles (for lazy loading)
 * Fetches older candles and prepends to existing data
 */
async function loadMoreHistoricalCandles() {
    if (isLoadingMoreCandles || !hasMoreHistoricalData) return;

    isLoadingMoreCandles = true;
    console.log('📥 Loading more historical candles...');

    try {
        const interval = timeframeMap[currentTimeframe] || '1h';
        const oldestTimestamp = chartData.x[0];
        const loadCount = getViewportCandleCapacity();

        // Fetch candles BEFORE the oldest one we have
        const moreCandles = await fetchHistoricalData(
            currentSymbol,
            interval,
            loadCount,
            null, // startTime
            oldestTimestamp // endTime - fetch before this
        );

        if (!moreCandles || moreCandles.length === 0) {
            hasMoreHistoricalData = false;
            console.log('📭 No more historical data available');
            return;
        }

        // Filter out any duplicates (candles we already have)
        const existingTimestamps = new Set(chartData.x.map(t => t.getTime()));
        const newCandles = moreCandles.filter(c => !existingTimestamps.has(c.timestamp.getTime()));

        if (newCandles.length === 0) {
            hasMoreHistoricalData = false;
            console.log('📭 No new candles (all duplicates)');
            return;
        }

        console.log(`📥 Prepending ${newCandles.length} new candles`);

        // PRESERVE current visible range before updating data
        const currentVisibleDomain = xScale ? xScale.domain().map(d => d.getTime ? d.getTime() : d) : null;

        // Prepend new candles to existing data
        chartData.x.unshift(...newCandles.map(c => c.timestamp));
        chartData.open.unshift(...newCandles.map(c => c.open));
        chartData.high.unshift(...newCandles.map(c => c.high));
        chartData.low.unshift(...newCandles.map(c => c.low));
        chartData.close.unshift(...newCandles.map(c => c.close));
        chartData.volume.unshift(...newCandles.map(c => c.volume));

        lastLoadedCandleCount = chartData.x.length;

        // Update baseXScale domain to include ALL data (new + old)
        if (baseXScale && chartData.x.length > 0) {
            baseXScale.domain([chartData.x[0], chartData.x[chartData.x.length - 1]]);
        }

        // RESTORE the visible range - keep showing same candles as before
        if (currentVisibleDomain && xScale) {
            xScale.domain([new Date(currentVisibleDomain[0]), new Date(currentVisibleDomain[1])]);
        }

        // Re-render with new data (but same visible position)
        renderChart();

        // Update engines with new candle count and reload analysis
        updateEnginesWithCandleCount(chartData.x.length);

        console.log(`📊 Total candles now: ${chartData.x.length}`);

    } catch (error) {
        console.error('Error loading more candles:', error);
    } finally {
        isLoadingMoreCandles = false;
    }
}

/**
 * Load historical data and render chart
 */
async function loadHistoricalData() {
    // Show visual loading overlay while historical data is fetched
    showLoadingOverlay();

    // Add safety timeout - if loading takes more than 30 seconds, show error
    const timeoutId = setTimeout(() => {
        hideLoadingOverlay();
        const loading = document.getElementById('loadingOverlay');
        if (loading) {
            loading.innerHTML = `
                <div class="error-message">
                    <p style="color: #ef4444; font-weight: bold;">Chart loading timeout</p>
                    <p style="color: #666;">Unable to fetch market data. Please check your connection.</p>
                    <button onclick="location.reload()" style="margin-top: 10px; padding: 8px 16px; background: #007bff; color: white; border: none; border-radius: 4px; cursor: pointer;">Retry</button>
                </div>
            `;
            loading.classList.remove('hidden');
        }
    }, 30000);

    try {
        const interval = timeframeMap[currentTimeframe] || '1h';

        // Reset lazy loading state for new data load
        hasMoreHistoricalData = true;
        isLoadingMoreCandles = false;

        // Use viewport-based initial load (2x viewport capacity)
        const initialLoadCount = getInitialLoadCount();
        console.log(`Fetching ${initialLoadCount} candles for ${currentSymbol} (${interval}) [viewport-based]`);
        const candles = await fetchHistoricalData(currentSymbol, interval, initialLoadCount);

        clearTimeout(timeoutId); // Clear timeout on success

        if (!candles || candles.length === 0) {
            throw new Error('No candle data received from API');
        }

        console.log(`Received ${candles.length} candles`);

        // Convert to chart data format
        chartData = {
            x: candles.map(c => c.timestamp),
            open: candles.map(c => c.open),
            high: candles.map(c => c.high),
            low: candles.map(c => c.low),
            close: candles.map(c => c.close),
            volume: candles.map(c => c.volume)
        };

        // Calculate and store full data ranges for zoom limits (independent of main chart zoom)
        if (chartData.x.length > 0 && chartData.high.length > 0 && chartData.low.length > 0) {
            const minPrice = Math.min(...chartData.low);
            const maxPrice = Math.max(...chartData.high);
            fullDataPriceRange = maxPrice - minPrice;

            const firstTime = chartData.x[0].getTime();
            const lastTime = chartData.x[chartData.x.length - 1].getTime();
            fullDataTimeRange = lastTime - firstTime;

            // Set zoom limits using same rules for both axes: 0.1% min, 3x max
            yAxisMinRange = fullDataPriceRange * 0.001; // 0.1% of full price range
            yAxisMaxRange = fullDataPriceRange * 3; // 3x full price range

            xAxisMinRange = fullDataTimeRange * 0.001; // 0.1% of full time range
            xAxisMaxRange = fullDataTimeRange * 3; // 3x full time range
        }

        // Update price display
        if (chartData.close.length > 0) {
            const lastPrice = chartData.close[chartData.close.length - 1];
            if (currentPriceEl) {
                currentPriceEl.textContent = `$${lastPrice.toFixed(2)}`;
            }

            if (chartData.close.length > 1) {
                const prevPrice = chartData.close[chartData.close.length - 2];
                const change = ((lastPrice - prevPrice) / prevPrice) * 100;
                if (priceChangeEl) {
                    priceChangeEl.textContent = `${change >= 0 ? '+' : ''}${change.toFixed(2)}%`;
                    priceChangeEl.className = change >= 0 ? 'change positive' : 'change negative';
                }
            }

            const lastVolume = chartData.volume[chartData.volume.length - 1];
            if (volumeEl) {
                volumeEl.textContent = lastVolume.toFixed(2);
            }

            // Update current price line
            updateCurrentPriceLine();
        }

        // Reset initialization flag before rendering to ensure default view is applied
        chartInitialized = false;

        // Render chart (will apply default view on first render)
        renderChart();

        // Hide loading overlay as soon as chart is rendered
        hideLoadingOverlay();

        // Expose chart references for indicator engine and other modules
        window.chartData = chartData;
        window.chartGroup = g;
        window.baseXScale = baseXScale;
        window.baseYScale = baseYScale;
        window.xScale = xScale;
        window.yScale = yScale;

        // Expose chart control functions for interval bar and other modules
        window.updateCandlesticks = updateCandlesticks;
        window.updateAxesAndGrid = updateAxesAndGrid;
        window.updateYAxisFromVisibleCandles = updateYAxisFromVisibleCandles;
        window.updateChartDisplayImmediate = updateChartDisplayImmediate;
        window.resetChartToDefault = resetChartToDefault;

        // Initialize/update chart context menu with current yScale
        if (typeof ChartContextMenu !== 'undefined') {
            const chartSvg = document.getElementById('candlestickChart');
            if (chartSvg && !ChartContextMenu._menu) {
                ChartContextMenu.init(chartSvg, baseYScale);
                console.log('📋 ChartContextMenu initialized after chart render');
            } else if (ChartContextMenu._menu) {
                ChartContextMenu.updateScale(baseYScale);
            }
        }

        // Draw algorithm renders if enabled
        await updateChartDisplay();

        // Draw direction swings (4 external swings for HTF direction)
        try {
            await drawDirectionSwings();
        } catch (e) {
            console.warn('drawDirectionSwings failed:', e);
        }

        // Run Universal Structure Pipeline automatically
        try {
            if (typeof runUniversalStructurePipeline === 'function') {
                console.log(`🔧 Auto-running Universal Structure Pipeline for ${currentSymbol} @ ${currentTimeframe}...`);

                // Get visible range from current x-axis domain
                let visibleStart = null;
                let visibleEnd = null;
                if (xScale && xScale.domain) {
                    const domain = xScale.domain();
                    if (domain && domain.length === 2) {
                        visibleStart = domain[0] instanceof Date ? domain[0].getTime() : domain[0];
                        visibleEnd = domain[1] instanceof Date ? domain[1].getTime() : domain[1];
                        console.log(`📍 Visible range: ${new Date(visibleStart).toISOString()} - ${new Date(visibleEnd).toISOString()}`);
                    }
                }

                const result = await runUniversalStructurePipeline({
                    symbol: currentSymbol,
                    current_timeframe: currentTimeframe,
                    periods: UMA_LOOKBACK_PERIODS,
                    phase_config: phaseAnalyzerConfig,  // Include phase config from toolbar
                    visible_start_timestamp: visibleStart,
                    visible_end_timestamp: visibleEnd
                });

                // Log phases received from backend
                console.log('📊 PHASES RECEIVED FROM BACKEND:');
                if (result.phases_by_timeframe) {
                    Object.entries(result.phases_by_timeframe).forEach(([tf, phases]) => {
                        console.log(`  [${tf}] ${phases.length} phases:`, phases.map(p => ({
                            phase: p.phase,
                            start: p.start_timestamp,
                            end: p.end_timestamp,
                            is_active: p.is_active
                        })));
                    });
                } else {
                    console.log('  No phases_by_timeframe in result');
                }

                console.log('📦 Full pipeline result:', result);

                // ======================================================================
                // PROXIMITY TRACKING DATA - Log all tracking info
                // ======================================================================
                if (result.proximity_tracking) {
                    console.log('\n' + '='.repeat(80));
                    console.log('🎯 PRICE PROXIMITY TRACKING SYSTEM');
                    console.log('='.repeat(80));

                    const tracking = result.proximity_tracking;
                    const stats = tracking.stats;

                    console.log(`\n📊 TRACKING STATISTICS:`);
                    console.log(`   Total Structures Tracked: ${tracking.total_structures_tracked}`);
                    console.log(`   Active Alerts: ${tracking.active_alert_count}`);
                    console.log(`   Current Price: $${stats.current_price.toFixed(2)}`);

                    console.log(`\n📈 REGISTRY BREAKDOWN:`);
                    console.log(`   By Type:`, stats.registry.by_type);
                    console.log(`   By Timeframe:`, stats.registry.by_timeframe);

                    console.log(`\n⚠️  ALERTS BY PRIORITY:`);
                    console.log(`   Critical: ${tracking.alerts_by_priority.critical || 0}`);
                    console.log(`   High: ${tracking.alerts_by_priority.high || 0}`);
                    console.log(`   Medium: ${tracking.alerts_by_priority.medium || 0}`);
                    console.log(`   Low: ${tracking.alerts_by_priority.low || 0}`);
                    console.log(`   Info: ${tracking.alerts_by_priority.info || 0}`);

                    if (tracking.alerts && tracking.alerts.length > 0) {
                        console.log(`\n🔔 ACTIVE ALERTS (${tracking.alerts.length}):`);
                        tracking.alerts.forEach((alert, idx) => {
                            console.log(`\n   [${idx + 1}] ${alert.priority.toUpperCase()} - ${alert.title}`);
                            console.log(`       Structure: ${alert.structure_label} @ $${alert.structure_price.toFixed(2)} (${alert.structure_timeframe})`);
                            console.log(`       Distance: ${alert.distance_pct.toFixed(2)}%`);
                            console.log(`       Message: ${alert.message}`);
                            console.log(`       Action: ${alert.action}`);
                            if (alert.implications && alert.implications.length > 0) {
                                console.log(`       Implications:`);
                                alert.implications.forEach(impl => {
                                    console.log(`         • ${impl}`);
                                });
                            }
                        });
                    } else {
                        console.log(`\n✅ No active alerts - all clear!`);
                    }

                    console.log('\n' + '='.repeat(80) + '\n');

                    // ======================================================================
                    // INTEGRATE WITH MARKET NARRATOR WARNINGS
                    // ======================================================================
                    window.proximityTrackingData = result.proximity_tracking;

                    // Convert proximity alerts to warnings format for narrator
                    const proximityWarnings = convertProximityAlertsToWarnings(result.proximity_tracking);

                    // Merge with existing warnings or create new
                    if (window.lastMarketWarnings && window.lastMarketWarnings.warnings) {
                        window.lastMarketWarnings.warnings = [
                            ...proximityWarnings,
                            ...window.lastMarketWarnings.warnings
                        ];
                    } else {
                        window.lastMarketWarnings = {
                            warnings: proximityWarnings,
                            overall_risk_level: proximityWarnings.length > 0 ?
                                (proximityWarnings.some(w => w.severity === 'critical') ? 'critical' :
                                    proximityWarnings.some(w => w.severity === 'high') ? 'high' : 'elevated') : 'normal'
                        };
                    }

                    console.log(`📊 Merged ${proximityWarnings.length} proximity warnings into Market Narrator`);
                }

                // Store pipeline data globally
                universalStructureData = result;
                window.universalStructureData = result;

                // Update market analysis summary with real data
                if (window.marketAnalysisSummary && typeof updateMarketAnalysisSummaryWithRealData === 'function') {
                    updateMarketAnalysisSummaryWithRealData(result);
                }

                // Run Deep Phase Analysis and log to console
                if (typeof runDeepPhaseAnalysis === 'function') {
                    try {
                        console.log('\n🔬 Running Deep Phase Analysis...');
                        const deepAnalysis = await runDeepPhaseAnalysis({
                            symbol: currentSymbol,
                            current_timeframe: currentTimeframe,
                            periods: UMA_LOOKBACK_PERIODS,
                            max_drill_depth: 2,  // Drill down 2 levels
                            include_history: true
                        });

                        // Pretty print to console
                        if (typeof logDeepPhaseAnalysis === 'function') {
                            logDeepPhaseAnalysis(deepAnalysis);
                        }

                        // Add all events from universalStructureData to analysis for narrator
                        if (result && result.events) {
                            deepAnalysis.all_events = result.events;
                        }

                        // Store globally for access
                        window.deepPhaseAnalysisData = deepAnalysis;

                        // Populate lastMarketAnalysisData from deepAnalysis for bento cards
                        window.lastMarketAnalysisData = convertDeepAnalysisToBentoFormat(deepAnalysis);

                        // Update bento cards with the converted data
                        if (typeof updateBentoCardsFromNarrator === 'function') {
                            updateBentoCardsFromNarrator();
                        }


                        // Update the narrator panel with new data
                        if (window.MarketNarrator && typeof window.MarketNarrator.forceUpdate === 'function') {
                            window.MarketNarrator.forceUpdate();
                        }

                        // Update chart analysis card
                        if (typeof updateChartAnalysisCard === 'function') {
                            updateChartAnalysisCard();
                        }
                    } catch (error) {
                        console.error('❌ Deep phase analysis failed:', error);
                    }
                } else {
                    // runDeepPhaseAnalysis not available - update bento cards directly from universalStructureData
                    console.log('🔄 Updating bento cards from universalStructureData (fallback)');
                    window.lastMarketAnalysisData = convertUniversalStructureToBentoFormat(result);
                    if (typeof updateBentoCardsFromNarrator === 'function') {
                        updateBentoCardsFromNarrator();
                    }
                }

                // Clear existing persistent structure layer so it gets re-rendered with new data
                g.selectAll('.persistent-structure-layer').remove();

                // Create structure layer and set orchestrator context immediately
                let structureLayer = g.select('.persistent-structure-layer');
                if (structureLayer.empty()) {
                    structureLayer = g.insert('g', ':first-child')
                        .attr('class', 'persistent-structure-layer')
                        .attr('clip-path', 'url(#chart-clip)');
                }

                // Set context for StructureOrchestrator with new data
                if (typeof StructureOrchestrator !== 'undefined') {
                    StructureOrchestrator.setContext(result, chartData, structureLayer, xScale, yScale, {
                        selectedTimeframe: currentTimeframe
                    });
                    console.log('✅ StructureOrchestrator context set after initial pipeline run');
                }

                //console.log('\n' + '='.repeat(80));
                //console.log('🎯 UNIVERSAL STRUCTURE PIPELINE RESULTS');
                //console.log('='.repeat(80));
                //console.log(`📊 Symbol: ${currentSymbol}`);
                //console.log(`⏱️  Timeframes: ${result.timeframes_analyzed.join(', ')}`);

                // Stage 1: Swings
                //console.log('\n[STAGE 1] SWING SCANNER');
                Object.entries(result.swings_by_timeframe).forEach(([tf, count]) => {
                    //console.log(`  ${tf}: ${count} swings detected`);
                });

                // Stage 1b: Internal/External Classification
                if (result.swing_classification) {
                    //console.log('\n[STAGE 1b] INTERNAL/EXTERNAL CLASSIFICATION');
                    Object.entries(result.swing_classification).forEach(([tf, counts]) => {
                        //console.log(`  ${tf}: ${counts.external} external, ${counts.internal} internal`);
                    });
                }

                // Stage 2: Events  
                //console.log('\n[STAGE 2] EVENT SCANNER');
                //console.log(`  Total events: ${result.events.length}`);
                result.events.forEach((event, i) => {
                    //console.log(`  ${i + 1}. [${event.timeframe}] ${event.type} ${event.direction} @ ${event.price.toFixed(2)}`);
                });

                // Stage 3: Phases
                //console.log('\n[STAGE 3] PHASE ANALYZER');
                Object.entries(result.phases_by_timeframe).forEach(([tf, phases]) => {
                    //console.log(`  [${tf}] ${phases.length} phase(s)`);
                    phases.forEach((phase, i) => {
                        //console.log(`    ${i + 1}. ${phase.phase} (conf: ${phase.confidence.toFixed(2)}) - Bull: ${phase.bullish_events} | Bear: ${phase.bearish_events}`);
                    });
                });

                // Stage 4: Key Levels
                if (result.key_levels_by_timeframe) {
                    //console.log('\n[STAGE 4] KEY LEVELS RESOLVER');
                    Object.entries(result.key_levels_by_timeframe).forEach(([tf, levels]) => {
                        //console.log(`  [${tf}] Processing levels...`);
                        //console.log(`    Raw levels type: ${typeof levels}, isArray: ${Array.isArray(levels)}`);

                        if (!Array.isArray(levels)) {
                            //console.log(`    ERROR: levels is not an array for ${tf}, got:`, levels);
                            return;
                        }

                        //console.log(`  [${tf}] ${levels.length} key levels`);

                        // Group by type for summary
                        const highs = levels.filter(l => l && (l.levelType === 'high' || l.levelType === 'structural_high'));
                        const lows = levels.filter(l => l && (l.levelType === 'low' || l.levelType === 'structural_low'));
                        const resistance = levels.filter(l => l && l.levelType === 'resistance');
                        const support = levels.filter(l => l && l.levelType === 'support');
                        /*
                        console.log(`    ├─ ${highs.length} swing highs`);
                        console.log(`    ├─ ${lows.length} swing lows`);
                        console.log(`    ├─ ${resistance.length} resistance levels`);
                        console.log(`    └─ ${support.length} support levels`);
                        */
                        // Log first few levels as samples
                        if (levels.length > 0) {
                            //console.log('    Sample levels:');
                            levels.slice(0, 5).forEach((level, i) => {
                                if (!level) {
                                    //console.log(`      ${i + 1}. NULL/UNDEFINED level`);
                                    return;
                                }
                                const levelType = level.levelType || 'unknown';
                                const price = level.price || 0;
                                const index = level.index || 0;
                                //console.log(`      ${i + 1}. ${levelType.toUpperCase()} @ $${price.toFixed(2)} (index: ${index})`);
                            });
                            if (levels.length > 5) {
                                //console.log(`      ... and ${levels.length - 5} more`);
                            }
                        }
                    });
                }

                // Log Market Analysis if available
                if (result.market_structure) {
                    console.log('📊 MARKET STRUCTURE DATA:', result.market_structure);

                    const analysis = result.market_structure;

                    // Update quick overview cards with the data
                    console.log('🔄 Calling updateQuickOverviewCards with:', analysis);
                    updateQuickOverviewCards(analysis, result.volume_by_timeframe, result.volatility_by_timeframe);

                    // Show analysis results and hide loading spinner
                    const panel = document.getElementById('marketAnalysisPanel');
                    console.log('📋 Panel element:', panel);
                    if (panel) {
                        const loading = panel.querySelector('.analysis-loading');
                        const results = panel.querySelector('.analysis-results');
                        console.log('📋 Loading element:', loading, 'Results element:', results);
                        if (loading) loading.style.display = 'none';
                        if (results) results.style.display = 'block';
                        console.log('✅ Panel visibility updated');
                    } else {
                        console.error('❌ marketAnalysisPanel not found in DOM!');
                    }

                    // Log Current TF Analysis
                    if (analysis.current_tf) {
                        console.log('\n📈 CURRENT TIMEFRAME ANALYSIS');
                        console.log('━'.repeat(60));
                        const ctf = analysis.current_tf;

                        if (ctf.summary) {
                            console.log('%c' + ctf.summary, 'color: #22c55e; font-size: 13px; font-weight: bold;');
                        }

                        console.log(`\n⏱️  Timeframe: ${ctf.timeframe?.current || 'N/A'}`);
                        console.log(`💰 Current Price: $${ctf.price?.current?.toFixed(2) || 'N/A'}`);

                        console.log(`\n📊 Phase: ${ctf.phase?.current || 'unknown'} (${((ctf.phase?.confidence || 0) * 100).toFixed(0)}% confidence)`);
                        console.log(`🧭 Direction: ${ctf.direction?.current || 'neutral'}`);

                        console.log(`\n🔄 Structure:`);
                        console.log(`   Pattern: ${ctf.structure?.recent_pattern || 'N/A'}`);
                        if (ctf.structure?.last_swing) {
                            console.log(`   Last Swing: ${ctf.structure.last_swing.structure} @ $${ctf.structure.last_swing.price?.toFixed(2)}`);
                        }
                        if (ctf.structure?.last_event) {
                            console.log(`   Last Event: ${ctf.structure.last_event.type} (${ctf.structure.last_event.direction})`);
                        }

                        console.log(`\n📍 Key Levels:`);
                        if (ctf.levels?.nearest_support) {
                            console.log(`   Support: $${ctf.levels.nearest_support.price?.toFixed(2)}`);
                        }
                        if (ctf.levels?.nearest_resistance) {
                            console.log(`   Resistance: $${ctf.levels.nearest_resistance.price?.toFixed(2)}`);
                        }
                        console.log(`   Total Levels: ${ctf.levels?.all_levels?.length || 0}`);
                    }

                    // Log HTF Analysis
                    if (analysis.htf) {
                        console.log('\n\n📈 HIGHER TIMEFRAME ANALYSIS');
                        console.log('━'.repeat(60));
                        const htf = analysis.htf;

                        if (htf.summary) {
                            console.log('%c' + htf.summary, 'color: #3b82f6; font-size: 13px; font-weight: bold;');
                        }

                        console.log(`\n⏱️  Timeframe: ${htf.timeframe?.current || 'N/A'}`);
                        console.log(`💰 Current Price: $${htf.price?.current?.toFixed(2) || 'N/A'}`);

                        console.log(`\n📊 Phase: ${htf.phase?.current || 'unknown'} (${((htf.phase?.confidence || 0) * 100).toFixed(0)}% confidence)`);
                        console.log(`🧭 Direction: ${htf.direction?.current || 'neutral'}`);

                        console.log(`\n🔄 Structure:`);
                        console.log(`   Pattern: ${htf.structure?.recent_pattern || 'N/A'}`);
                        if (htf.structure?.last_swing) {
                            console.log(`   Last Swing: ${htf.structure.last_swing.structure} @ $${htf.structure.last_swing.price?.toFixed(2)}`);
                        }
                        if (htf.structure?.last_event) {
                            console.log(`   Last Event: ${htf.structure.last_event.type} (${htf.structure.last_event.direction})`);
                        }

                        console.log(`\n📍 Key Levels:`);
                        if (htf.levels?.nearest_support) {
                            console.log(`   Support: $${htf.levels.nearest_support.price?.toFixed(2)}`);
                        }
                        if (htf.levels?.nearest_resistance) {
                            console.log(`   Resistance: $${htf.levels.nearest_resistance.price?.toFixed(2)}`);
                        }
                        console.log(`   Total Levels: ${htf.levels?.all_levels?.length || 0}`);
                    } else {
                        console.log('\n\n📈 HIGHER TIMEFRAME: Not Available');
                    }

                    console.log('\n' + '🎯'.repeat(40) + '\n');
                    console.log('📦 Full Market Structure Object:', analysis);
                }
                /*
                if (result.market_analysis) {
                    console.log('\n' + '🎯'.repeat(40));
                    console.log('📊 MARKET STRUCTURE ANALYSIS');
                    console.log('🎯'.repeat(40));
                    
                    // Log the human-readable summary
                    if (result.market_analysis.summary) {
                        console.log('\n📝 Summary:');
                        console.log('%c' + result.market_analysis.summary, 'color: #22c55e; font-size: 14px; font-weight: bold;');
                    }
                    
                    // Log detailed analysis
                    if (result.market_analysis.detailed) {
                        const detailed = result.market_analysis.detailed;
                        
                        console.log('\n📈 Phase Analysis:');
                        console.log(`   Current Phase: ${detailed.phase?.current || 'unknown'}`);
                        console.log(`   Confidence: ${((detailed.phase?.confidence || 0) * 100).toFixed(0)}%`);
                        console.log(`   HTF Phase: ${detailed.phase?.htf || 'N/A'}`);
                        
                        console.log('\n🧭 Direction:');
                        console.log(`   Current: ${detailed.direction?.current || 'neutral'}`);
                        console.log(`   HTF: ${detailed.direction?.htf || 'N/A'}`);
                        
                        console.log('\n🔄 Structure:');
                        console.log(`   Recent Pattern: ${detailed.structure?.recent_pattern || 'N/A'}`);
                        if (detailed.structure?.last_swing) {
                            console.log(`   Last Swing: ${detailed.structure.last_swing.structure} @ $${detailed.structure.last_swing.price?.toFixed(2)}`);
                        }
                        if (detailed.structure?.last_event) {
                            console.log(`   Last Event: ${detailed.structure.last_event.type} (${detailed.structure.last_event.direction})`);
                        }
                        
                        console.log('\n📍 Key Levels:');
                        if (detailed.levels?.nearest_support) {
                            console.log(`   Nearest Support: $${detailed.levels.nearest_support.price?.toFixed(2)}`);
                        }
                        if (detailed.levels?.nearest_resistance) {
                            console.log(`   Nearest Resistance: $${detailed.levels.nearest_resistance.price?.toFixed(2)}`);
                        }
                        
                        console.log('\n💰 Price:');
                        console.log(`   Current: $${detailed.price?.current?.toFixed(2) || 'N/A'}`);
                        console.log(`   Timeframe: ${detailed.timeframe?.current || 'N/A'} (HTF: ${detailed.timeframe?.htf || 'N/A'})`);
                    }
                    
                    console.log('\n' + '🎯'.repeat(40) + '\n');
                }
                    */

                //console.log('\n📦 Full pipeline result:', result);
                //console.log('='.repeat(80) + '\n');

                // Store universal structure data globally for rendering
                universalStructureData = result;
                window.universalStructureData = result;

                // Update market analysis summary with real data
                if (window.marketAnalysisSummary && typeof updateMarketAnalysisSummaryWithRealData === 'function') {
                    updateMarketAnalysisSummaryWithRealData(result);
                }

                // Clear existing persistent structure layer so it gets re-rendered with new data
                g.selectAll('.persistent-structure-layer').remove();

                // Render visualization if enabled via structure-client.js STRUCTURE_DRAW_CONFIG
                const structureConfigEnabled = typeof window.STRUCTURE_DRAW_CONFIG !== 'undefined' && window.STRUCTURE_DRAW_CONFIG.enabled;

                // Create persistent structure layer regardless of config (orchestrator needs it)
                // Use existing structureLayer variable from earlier in this function
                structureLayer = g.select('.persistent-structure-layer');
                if (structureLayer.empty()) {
                    structureLayer = g.insert('g', ':first-child')
                        .attr('class', 'persistent-structure-layer')
                        .attr('clip-path', 'url(#chart-clip)');
                }

                // ALWAYS set context for StructureOrchestrator when new data loads
                // This ensures the orchestrator has correct references before user clicks play
                if (typeof StructureOrchestrator !== 'undefined') {
                    StructureOrchestrator.setContext(universalStructureData, chartData, structureLayer, xScale, yScale, {
                        selectedTimeframe: currentTimeframe
                    });
                    console.log('✅ StructureOrchestrator context set with new data');
                }

                if (structureConfigEnabled && typeof renderUniversalStructureClient === 'function') {
                    console.log('🎨 Universal Structure data stored; rendering phases and events...');
                    // Structure rendering is now handled by the orchestrator play button
                    // Don't auto-render phases/events/swings on init - wait for user to click play
                    console.log('✅ Structure data ready - click play button to render');
                }
            }
        } catch (error) {
            console.error('❌ Failed to auto-run Universal Structure Pipeline:', error);
        }

        // Update narrator's references to latest chart data and scales
        if (chartNarrator) {
            chartNarrator.chartData = chartData;
            chartNarrator.xScale = xScale;
            chartNarrator.yScale = yScale;
            console.log('📊 Updated narrator chartData reference');
        }

        // Count visible candles and log on reload
        try {
            const domain = xScale && xScale.domain ? xScale.domain() : null;
            if (domain && domain.length === 2) {
                const [visibleStart, visibleEnd] = domain;
                const xData = chartData.x || [];
                const startTs = visibleStart.getTime ? visibleStart.getTime() : visibleStart;
                const endTs = visibleEnd.getTime ? visibleEnd.getTime() : visibleEnd;
                let visibleCount = 0;
                for (let i = 0; i < xData.length; i++) {
                    const t = xData[i] && xData[i].getTime ? xData[i].getTime() : xData[i];
                    if (t >= startTs && t <= endTs) visibleCount++;
                }
                console.log(`📈 Visible candles on reload: ${visibleCount}`);
            } else {
                console.log('📈 Visible candles on reload: domain unavailable');
            }
        } catch (e) {
            console.warn('Could not compute visible candle count:', e);
        }
        // Load narrator analysis only if enabled
        if (chartNarrator && renderStates.narrator) {
            try {
                await chartNarrator.loadAnalysis(currentSymbol, currentTimeframe, { swingOnly: true });
                console.log('✅ Narrator analysis loaded');
            } catch (error) {
                console.error('❌ Failed to load narrator analysis:', error);
            }
        }

        // Load trendline patterns (triangles, wedges, pennants) if enabled
        if (window.trendlinePatternRenderer && renderStates.patterns) {
            try {
                await window.trendlinePatternRenderer.fetchPatterns(currentSymbol, currentTimeframe, chartData.x.length);
                console.log('✅ Trendline patterns loaded');
            } catch (error) {
                console.error('❌ Failed to load trendline patterns:', error);
            }
        }

        // Load zone visibility data for dynamic drawing filtering
        if (typeof window.ZoneVisibilityController !== 'undefined') {
            try {
                const zoneResponse = await fetch(`/api/core/zone-visibility?symbol=${currentSymbol}&timeframe=${currentTimeframe}&periods=${chartData.x.length}`);
                const zoneData = await zoneResponse.json();
                if (zoneData.success) {
                    // Cache zone data for use in renderChart
                    window.cachedZoneData = {
                        zones: zoneData.visibility.zones || [],
                        currentPrice: zoneData.current_price,
                        totalZones: zoneData.visibility.total_zones,
                    };
                    console.log(`✅ Zone visibility loaded: ${zoneData.visibility.visible_zones} visible zones`);
                }
            } catch (error) {
                console.error('❌ Failed to load zone visibility:', error);
            }
        }

        clearTimeout(timeoutId); // Clear timeout on success
        console.log('Chart loaded successfully');
    } catch (error) {
        clearTimeout(timeoutId); // Clear timeout on error
        console.error('Error loading historical data:', error);

        // Show error in overlay
        const loading = document.getElementById('loadingOverlay');
        if (loading) {
            loading.innerHTML = `
                <div class="error-message">
                    <p style="color: #ef4444; font-weight: bold;">Failed to load chart data</p>
                    <p style="color: #666;">${error.message || 'Network error - check console for details'}</p>
                    <button onclick="location.reload()" style="margin-top: 10px; padding: 8px 16px; background: #007bff; color: white; border: none; border-radius: 4px; cursor: pointer;">Retry</button>
                </div>
            `;
            loading.classList.remove('hidden');
        }
    } finally {
        // Loading overlay is now hidden immediately after chart render
        // (moved earlier to show chart as soon as it's ready)
    }
}

/**
 * Render candlestick chart using D3.js
 */
function renderChart() {
    if (!chartData.x || chartData.x.length === 0) return;

    // Prepare data
    const data = chartData.x.map((timestamp, i) => ({
        timestamp,
        open: chartData.open[i],
        high: chartData.high[i],
        low: chartData.low[i],
        close: chartData.close[i],
        volume: chartData.volume[i]
    }));

    // Zoom limits are calculated once in loadHistoricalData() based on full data range
    // They remain constant and independent of main chart zoom or current view

    // Only update base scales domains on initial load
    // This preserves the user's current pan/zoom position when toggling renders
    if (!chartInitialized) {
        // Ensure scales are initialized and have ranges before setting default view
        if (baseXScale && baseYScale) {
            // Ensure ranges are set (they should be set in initializeChart, but double-check)
            if (!baseXScale.range() || baseXScale.range().length === 0) {
                baseXScale.range([0, chartWidth]);
            }
            if (!baseYScale.range() || baseYScale.range().length === 0) {
                baseYScale.range([chartHeight, 0]);
            }
            // Set default view (3x zoom, 10% right margin, 5% top/bottom padding)
            setDefaultChartView(data);
            chartInitialized = true;
        } else {
            // If scales don't exist yet, set them up with default view
            console.warn('Scales not initialized, setting up default view');
            baseXScale = d3.scaleTime().range([0, chartWidth]);
            baseYScale = d3.scaleLinear().range([chartHeight, 0]);
            setDefaultChartView(data);
            chartInitialized = true;
        }
    }

    // Use base scales directly (no zoom transform applied)
    xScale = baseXScale;
    yScale = baseYScale;

    // Initialize DrawingManager if not already done
    if (typeof DrawingManager !== 'undefined' && !DrawingManager.isInitialized) {
        if (g) {
            DrawingManager.init(g, 'chart-clip');
            // S/R zones drawing disabled - using core structure drawings instead
            // if (typeof SRZonesDrawing !== 'undefined') {
            //     SRZonesDrawing.register();
            // }
            DrawingManager.setScales(xScale, yScale);
        }
    }

    // Update DrawingManager context and refresh if symbol/timeframe changed
    if (typeof DrawingManager !== 'undefined' && DrawingManager.isInitialized) {
        const contextChanged = DrawingManager.setContext(currentSymbol, currentTimeframe);
        DrawingManager.setScales(xScale, yScale);
        if (contextChanged) {
            DrawingManager.refresh();  // Full refresh on context change
        }
    }

    // Update axes and grid (separate function for performance)
    updateAxesAndGrid();

    // Update candlesticks (separate function for performance)
    updateCandlesticks();

    // Update structure renders with new scales
    updateStructureRenders();

    // Initialize and render trendline patterns (triangles, wedges, pennants)
    if (window.trendlinePatternRenderer && renderStates.patterns) {
        // Initialize if not already done
        if (!window.trendlinePatternRenderer.patternGroup && g) {
            window.trendlinePatternRenderer.init(svg, g, xScale, yScale);
        } else {
            // Update scales for zoom/pan
            window.trendlinePatternRenderer.updateScales(xScale, yScale);
        }

        // Prepare candle data for rendering
        const patternCandles = chartData.x.map((timestamp, i) => ({
            timestamp,
            open: chartData.open[i],
            high: chartData.high[i],
            low: chartData.low[i],
            close: chartData.close[i],
            volume: chartData.volume[i],
            index: i
        }));

        window.trendlinePatternRenderer.render(patternCandles);
    }

    // Update zone visibility controller with current price
    // This dynamically shows/hides drawings based on price position relative to zones
    if (typeof window.ZoneVisibilityController !== 'undefined' && chartData.close && chartData.close.length > 0) {
        const currentPrice = chartData.close[chartData.close.length - 1];

        // If we have cached zone data, update visibility
        if (window.cachedZoneData && window.cachedZoneData.zones) {
            window.ZoneVisibilityController.init(window.cachedZoneData.zones, currentPrice);
        } else {
            // Just update with current price (will recalculate when zones are loaded)
            window.ZoneVisibilityController.update(currentPrice);
        }
    }
}

/**
 * Update structure renders when scales change
 */
function updateStructureRenders() {
    const persistentStructure = g.select('.persistent-structure-layer');
    const structureEnabled = typeof window.STRUCTURE_DRAW_CONFIG !== 'undefined' && window.STRUCTURE_DRAW_CONFIG.enabled;

    if (!persistentStructure.empty() && structureEnabled && universalStructureData && typeof updateUniversalStructureClient === 'function') {
        const drawConfig = typeof window.getStructureDrawConfig === 'function' ? window.getStructureDrawConfig() : {};

        updateUniversalStructureClient(universalStructureData, chartData, persistentStructure, xScale, yScale, {
            showSwings: drawConfig.swings || false,
            showEvents: drawConfig.events || false,
            showPhases: drawConfig.phases || false,
            showHTFSwings: false,  // Handled by orchestrator
            showKeyLevels: drawConfig.keyLevels || false,
            selectedTimeframe: currentTimeframe
        });
    }
}

/**
 * Reset chart to default state (reset pan/zoom to initial view)
 * Shows the most recent candles with 10% space on the right
 */
function resetChartToDefault() {
    if (!chartData || !chartData.x || chartData.x.length === 0) return;

    // Prepare data
    const data = chartData.x.map((timestamp, i) => ({
        timestamp,
        open: chartData.open[i],
        high: chartData.high[i],
        low: chartData.low[i],
        close: chartData.close[i],
        volume: chartData.volume[i]
    }));

    // Calculate view to show most recent candles (like initial load)
    // Use viewport capacity to determine how many candles to show
    const viewportCapacity = getViewportCandleCapacity();
    const candlesToShow = Math.min(viewportCapacity, chartData.x.length);

    // Get the most recent candles (end of the array)
    const lastCandle = chartData.x[chartData.x.length - 1];
    const firstVisibleCandle = chartData.x[Math.max(0, chartData.x.length - candlesToShow)];

    // Calculate time range for visible candles
    const visibleTimeRange = lastCandle.getTime() - firstVisibleCandle.getTime();

    // Position so last candle has 10% space on the right
    const rightEdge = lastCandle.getTime();
    const adjustedRightEdge = rightEdge + (visibleTimeRange * 0.1);
    const adjustedLeftEdge = rightEdge - (visibleTimeRange * 0.9);

    // Update xScale to show the reset view (but keep baseXScale covering all data)
    xScale.domain([
        new Date(adjustedLeftEdge),
        new Date(adjustedRightEdge)
    ]);

    // Update y-axis to show only visible candles (90% of chart height)
    updateYAxisFromVisibleCandles(data);

    // Update scales
    yScale = baseYScale;

    // Update chart
    if (renderAnimationFrame) {
        cancelAnimationFrame(renderAnimationFrame);
    }
    renderAnimationFrame = requestAnimationFrame(() => {
        updateAxesAndGrid();
        updateCandlesticks();
        if (updateThrottleTimer) {
            clearTimeout(updateThrottleTimer);
            updateThrottleTimer = null;
        }
        updateChartDisplayImmediate();
        recordFrameForFps();
    });
}

/**
 * Update axes and grid (optimized, called separately)
 */
function updateAxesAndGrid() {
    if (!xScale || !yScale) return;

    // Update axes with crisp rendering
    xAxis.call(d3.axisBottom(xScale)
        .tickFormat('') // Remove x-axis labels
        .tickSize(0)) // Remove tick marks
        .style('shape-rendering', 'crispEdges'); // Crisp axis lines

    yAxis.call(d3.axisRight(yScale)
        .tickFormat(d => `$${d.toFixed(2)}`))
        .style('shape-rendering', 'crispEdges'); // Crisp axis lines

    // Grid lines - black with 5% opacity, 1px width
    // Vertical grid lines (from x-axis ticks) - doubled count for reasonable density
    const defaultXTicks = xScale.ticks();
    const xTickCount = defaultXTicks.length * 2; // Double (reduced from 4x for performance)
    const xTicks = xScale.ticks(xTickCount);
    const gridX = g.selectAll('.grid-x')
        .data(xTicks, d => d.getTime ? d.getTime() : d);

    gridX.enter()
        .append('line')
        .attr('class', 'grid grid-x')
        .merge(gridX)
        .attr('x1', d => Math.round(xScale(d)) + 0.5) // Half-pixel alignment for crisp 1px lines
        .attr('x2', d => Math.round(xScale(d)) + 0.5) // Half-pixel alignment for crisp 1px lines
        .attr('y1', 0)
        .attr('y2', chartHeight)
        .style('stroke', 'rgba(0, 0, 0, 0)') // Disabled - set to 0 opacity
        .style('stroke-width', '1px')
        .style('shape-rendering', 'crispEdges') // Crisp grid lines
        .style('pointer-events', 'none');

    gridX.exit().remove();

    // Add labels on each vertical grid line (only show if there's enough space)
    const gridXLabels = g.selectAll('.grid-x-label')
        .data(xTicks, d => d.getTime ? d.getTime() : d);

    // Calculate minimum spacing needed between labels (approximate text width + padding)
    const minLabelSpacing = 50; // pixels
    const labelData = [];
    let lastLabelX = -Infinity;

    // Filter labels to prevent overlap
    xTicks.forEach(tick => {
        const x = xScale(tick);
        if (x - lastLabelX >= minLabelSpacing) {
            labelData.push(tick);
            lastLabelX = x;
        }
    });

    const filteredLabels = g.selectAll('.grid-x-label')
        .data(labelData, d => d.getTime ? d.getTime() : d);

    filteredLabels.enter()
        .append('text')
        .attr('class', 'grid-x-label')
        .merge(filteredLabels)
        .attr('x', d => xScale(d))
        .attr('y', chartHeight + 8) // Position below the chart with better spacing
        .attr('text-anchor', 'middle')
        .attr('dominant-baseline', 'hanging')
        .style('font-size', '11px')
        .style('font-family', '-apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif')
        .style('fill', 'var(--text-secondary, #787b86)') // Theme-aware color
        .style('pointer-events', 'none')
        .text(d => {
            // Check if time is 00:00 (midnight)
            const hours = d.getHours();
            const minutes = d.getMinutes();

            if (hours === 0 && minutes === 0) {
                // Show day number and day of week for midnight
                const dayOfMonth = d.getDate();
                const dayOfWeek = d3.timeFormat('%a')(d); // Mon, Tue, Wed, etc.
                return `${dayOfMonth} ${dayOfWeek}`;
            } else {
                // Show time for other hours
                return d3.timeFormat('%H:%M')(d);
            }
        });

    filteredLabels.exit().remove();

    // Horizontal grid lines (from y-axis ticks) - use default count for performance
    const defaultYTicks = yScale.ticks();
    const yTickCount = defaultYTicks.length; // Use default count (reduced from 2x for performance)
    const yTicks = yScale.ticks(yTickCount);
    const gridY = g.selectAll('.grid-y')
        .data(yTicks, d => d);

    gridY.enter()
        .append('line')
        .attr('class', 'grid grid-y')
        .merge(gridY)
        .attr('x1', 0)
        .attr('x2', chartWidth)
        .attr('y1', d => Math.round(yScale(d)) + 0.5) // Half-pixel alignment for crisp 1px lines
        .attr('y2', d => Math.round(yScale(d)) + 0.5) // Half-pixel alignment for crisp 1px lines
        .style('stroke', 'rgba(0, 0, 0, 0)') // Disabled - set to 0 opacity
        .style('stroke-width', '1px')
        .style('shape-rendering', 'crispEdges') // Crisp grid lines
        .style('pointer-events', 'none');

    gridY.exit().remove();

    // Update current price line
    updateCurrentPriceLine();

    // Check if we need to load more historical candles (debounced lazy loading)
    // This triggers on any pan/zoom interaction
    if (checkNeedMoreCandles()) {
        loadMoreHistoricalCandles();
    }
}

/**
 * Update the current price line position
 */
function updateCurrentPriceLine() {
    if (!currentPriceLine || !yScale || !chartData.close || chartData.close.length === 0) return;

    const currentPrice = chartData.close[chartData.close.length - 1];
    const yPosition = yScale(currentPrice);

    // Determine if bullish or bearish (compare to previous close or open)
    const lastOpen = chartData.open ? chartData.open[chartData.open.length - 1] : currentPrice;
    const isBullish = currentPrice >= lastOpen;
    const priceColor = isBullish ? 'var(--candle-up, #089981)' : 'var(--candle-down, #f23645)';

    // Update line position with half-pixel alignment for crisp rendering
    currentPriceLine
        .attr('x1', 0)
        .attr('x2', chartWidth)
        .attr('y1', Math.round(yPosition) + 0.5) // Half-pixel alignment
        .attr('y2', Math.round(yPosition) + 0.5) // Half-pixel alignment
        .style('stroke', priceColor)
        .style('display', 'block');

    // Update current price badge on Y-axis
    if (window._currentPriceBadge) {
        const badge = window._currentPriceBadge;
        const priceText = currentPrice >= 1000
            ? `$${currentPrice.toLocaleString(undefined, { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`
            : currentPrice >= 1
                ? `$${currentPrice.toFixed(4)}`
                : `$${currentPrice.toFixed(6)}`;

        // Get the text element and update it
        const textEl = badge.select('.current-price-badge-text');
        textEl.text(priceText);

        // Calculate badge dimensions
        const textNode = textEl.node();
        const textBBox = textNode ? textNode.getBBox() : { width: 70, height: 14 };
        const padding = 6;
        const badgeWidth = textBBox.width + padding * 2;
        const badgeHeight = 22;

        // Position badge on Y-axis (right side of chart)
        const badgeX = margin.left + chartWidth + 12;
        const badgeY = margin.top + yPosition - badgeHeight / 2;

        // Update background
        badge.select('.current-price-badge-bg')
            .attr('x', badgeX)
            .attr('y', badgeY)
            .attr('width', badgeWidth)
            .style('fill', isBullish ? '#089981' : '#f23645');

        // Update arrow (pointing left into the chart)
        badge.select('.current-price-badge-arrow')
            .attr('d', `M${badgeX} ${margin.top + yPosition} L${badgeX - 6} ${margin.top + yPosition - 5} L${badgeX - 6} ${margin.top + yPosition + 5} Z`)
            .style('fill', isBullish ? '#089981' : '#f23645');

        // Update text position
        textEl
            .attr('x', badgeX + padding)
            .attr('y', margin.top + yPosition);

        // Show badge
        badge.style('display', 'block');
    }
}

/**
 * Update candlesticks (optimized, uses data join pattern)
 */
function updateCandlesticks() {
    if (!chartData.x || chartData.x.length === 0 || !candlestickContainer) return;

    // Get visible time range from scale
    const visibleDomain = xScale.domain();
    const visibleStart = visibleDomain[0].getTime();
    const visibleEnd = visibleDomain[1].getTime();

    // Add buffer (10% on each side) for smooth scrolling
    const buffer = (visibleEnd - visibleStart) * 0.1;
    const cullStart = visibleStart - buffer;
    const cullEnd = visibleEnd + buffer;

    // Prepare only visible data (viewport culling for performance)
    const data = [];
    for (let i = 0; i < chartData.x.length; i++) {
        const ts = chartData.x[i].getTime();
        if (ts >= cullStart && ts <= cullEnd) {
            data.push({
                timestamp: chartData.x[i],
                open: chartData.open[i],
                high: chartData.high[i],
                low: chartData.low[i],
                close: chartData.close[i],
                volume: chartData.volume[i]
            });
        }
    }

    // Efficient data join: only update what changed
    const candlesticks = candlestickContainer.selectAll('.candlestick')
        .data(data, d => d.timestamp.getTime()); // Use timestamp as key for efficient updates

    // Remove old candlesticks
    candlesticks.exit().remove();

    // Enter: create new candlesticks
    const candlesticksEnter = candlesticks.enter()
        .append('g')
        .attr('class', 'candlestick')
        .style('cursor', 'pointer');

    // Draw wicks for new candlesticks
    candlesticksEnter.append('line')
        .attr('class', 'wick wick-top');

    candlesticksEnter.append('line')
        .attr('class', 'wick wick-bottom');

    candlesticksEnter.append('rect')
        .attr('class', 'body');

    // Merge enter and update selections
    const candlesticksMerged = candlesticksEnter.merge(candlesticks);

    // Calculate body width (cached calculation)
    let bodyWidth;
    if (data.length > 1) {
        const sampleSize = Math.min(10, Math.floor(data.length / 2));
        let totalSpacing = 0;
        let spacingCount = 0;

        for (let i = 0; i < sampleSize && i < data.length - 1; i++) {
            const x1 = xScale(data[i].timestamp);
            const x2 = xScale(data[i + 1].timestamp);
            totalSpacing += Math.abs(x2 - x1);
            spacingCount++;
        }

        const avgSpacing = spacingCount > 0 ? totalSpacing / spacingCount : chartWidth / data.length;
        // No zoom scale applied (zoom removed)
        const widthPercentage = 0.6;
        bodyWidth = Math.max(1, Math.min(50, avgSpacing * widthPercentage));
    } else {
        // No zoom scale applied (zoom removed)
        bodyWidth = Math.max(2, Math.min(50, (chartWidth / Math.max(data.length, 10)) * 0.6));
    }

    // Update all candlesticks (position and appearance) with pixel-perfect alignment
    // Add 0.5px spacing between candles by offsetting each candle based on its index
    candlesticksMerged
        .attr('transform', d => {
            const x = xScale(d.timestamp);
            // Add 0.25px spacing on each side (0.5px total between candles)
            const spacingOffset = (d.index || 0) * 0.5;
            return `translate(${x + spacingOffset},0)`;
        });

    // Update wicks - centered at x=0 to align with body center
    // Use exact yScale values without rounding to prevent cumulative shifting
    candlesticksMerged.select('.wick-top')
        .attr('x1', 0)
        .attr('x2', 0)
        .attr('y1', d => yScale(Math.max(d.open, d.close))) // Exact value, no rounding
        .attr('y2', d => yScale(d.high)) // Exact value, no rounding
        .attr('stroke', d => d.close >= d.open ? '#10b981' : '#ef4444')
        .attr('stroke-width', 1)
        .style('shape-rendering', 'crispEdges'); // Crisp wick lines

    candlesticksMerged.select('.wick-bottom')
        .attr('x1', 0)
        .attr('x2', 0)
        .attr('y1', d => yScale(Math.min(d.open, d.close))) // Exact value, no rounding
        .attr('y2', d => yScale(d.low)) // Exact value, no rounding
        .attr('stroke', d => d.close >= d.open ? '#10b981' : '#ef4444')
        .attr('stroke-width', 1)
        .style('shape-rendering', 'crispEdges'); // Crisp wick lines

    // Update bodies - centered at x=0 to align with wick center
    // Use exact yScale values without rounding to prevent cumulative shifting
    candlesticksMerged.select('.body')
        .attr('x', -bodyWidth / 2) // Center at x=0 (exact calculation, perfect centering with wick)
        .attr('y', d => yScale(Math.max(d.open, d.close))) // Exact value, no rounding
        .attr('width', bodyWidth) // Use exact width (no rounding) to maintain perfect centering
        .attr('height', d => Math.max(1, Math.abs(yScale(d.close) - yScale(d.open)))) // Exact value, min 1px
        .attr('fill', d => d.close >= d.open ? '#10b981' : '#ef4444')
        .attr('stroke', d => d.close >= d.open ? '#10b981' : '#ef4444') // Border same color as body
        .attr('stroke-width', 1)
        .style('shape-rendering', 'crispEdges'); // Crisp edges for sharp rectangles
}

/**
 * Handle zoom event (throttled for performance)
 */
// Main chart zoom handler removed - zoom functionality disabled for main chart panel

/**
 * Handle y-axis zoom event (vertical zoom only)
 * Scroll down / drag down = zoom out (larger price range)
 * Scroll up / drag up = zoom in (smaller price range)
 */
function handleYAxisZoom(event) {
    // For drag events, handle zoom based on vertical movement
    if (event.sourceEvent && event.sourceEvent.type === 'mousedown') {
        // Store initial state when drag starts
        yAxisDragStartY = event.sourceEvent.clientY;
        yAxisDragStartDomain = baseYScale.domain().slice(); // Copy array
        return;
    }

    if (event.sourceEvent && event.sourceEvent.type === 'mousemove' && event.sourceEvent.buttons === 1 && yAxisDragStartY !== null) {
        // Calculate vertical drag distance
        const currentY = event.sourceEvent.clientY;
        const deltaY = currentY - yAxisDragStartY;

        // Calculate vertical position in y-axis label area (0 = bottom, 1 = top)
        // Get the y-axis zoom area element
        const yAxisRect = yAxisZoomArea.node().getBoundingClientRect();
        const currentYRelative = currentY - yAxisRect.top;
        const positionFromBottom = 1 - (currentYRelative / yAxisRect.height); // 0 at top, 1 at bottom

        // Calculate sensitivity multiplier based on vertical position
        // At bottom (positionFromBottom = 1): multiplier = 1.0 (100% sensitivity)
        // At top (positionFromBottom = 0): multiplier = 0.35 (35% sensitivity)
        const sensitivityMultiplier = 0.35 + (positionFromBottom * 0.65);

        // Drag down (positive deltaY) = zoom in (decrease range) - INVERTED
        // Drag up (negative deltaY) = zoom out (increase range) - INVERTED
        const baseDragSensitivity = 0.001; // Base sensitivity
        const dragSensitivity = baseDragSensitivity * sensitivityMultiplier;

        if (yAxisDragStartDomain) {
            const startRange = yAxisDragStartDomain[1] - yAxisDragStartDomain[0];
            // Always use the center of the initial price domain as zoom center
            const priceCenterY = (yAxisDragStartDomain[0] + yAxisDragStartDomain[1]) / 2;

            // Calculate zoom factor from drag distance
            // Positive deltaY (drag down) decreases range (zoom in) - INVERTED
            // Negative deltaY (drag up) increases range (zoom out) - INVERTED
            const zoomFactor = 1 - (deltaY * dragSensitivity);

            let newYDomainRange = startRange / zoomFactor;

            // Apply zoom limits
            if (yAxisMinRange !== null && newYDomainRange < yAxisMinRange) {
                newYDomainRange = yAxisMinRange;
            }
            if (yAxisMaxRange !== null && newYDomainRange > yAxisMaxRange) {
                newYDomainRange = yAxisMaxRange;
            }

            // Always zoom from the vertical center of the price range
            const newYDomain = [
                priceCenterY - newYDomainRange / 2,
                priceCenterY + newYDomainRange / 2
            ];

            // Clamp domain to prevent invalid ranges
            if (newYDomainRange > 0 && newYDomain[0] < newYDomain[1]) {
                baseYScale.domain(newYDomain);

                // Update working scale (no transform needed - we use baseYScale directly)
                yScale = baseYScale;

                // Update chart
                if (renderAnimationFrame) {
                    cancelAnimationFrame(renderAnimationFrame);
                }
                renderAnimationFrame = requestAnimationFrame(() => {
                    updateAxesAndGrid();
                    updateCandlesticks();
                    if (updateThrottleTimer) {
                        clearTimeout(updateThrottleTimer);
                        updateThrottleTimer = null;
                    }
                    updateChartDisplayImmediate();
                    recordFrameForFps();
                });
            }
        }
        return;
    }

    if (event.sourceEvent && event.sourceEvent.type === 'mouseup') {
        // Reset drag state
        yAxisDragStartY = null;
        yAxisDragStartDomain = null;
        return;
    }
}

function handleXAxisZoom(event) {
    // For drag events, handle zoom based on horizontal movement
    if (event.sourceEvent && event.sourceEvent.type === 'mousedown') {
        // Store initial state when drag starts
        xAxisDragStartX = event.sourceEvent.clientX;
        xAxisDragStartDomain = baseXScale.domain().slice(); // Copy array
        return;
    }

    if (event.sourceEvent && event.sourceEvent.type === 'mousemove' && event.sourceEvent.buttons === 1 && xAxisDragStartX !== null) {
        // Calculate horizontal drag distance
        const currentX = event.sourceEvent.clientX;
        const deltaX = currentX - xAxisDragStartX;

        // Calculate horizontal position in x-axis label area (0 = left, 1 = right)
        // Get the x-axis zoom area element
        const xAxisRect = xAxisZoomArea.node().getBoundingClientRect();
        const currentXRelative = currentX - xAxisRect.left;
        const positionFromLeft = currentXRelative / xAxisRect.width; // 0 at left, 1 at right

        // Calculate sensitivity multiplier based on horizontal position
        // At center (positionFromLeft = 0.5): multiplier = 1.0 (100% sensitivity)
        // At edges (positionFromLeft = 0 or 1): multiplier = 0.35 (35% sensitivity)
        const distanceFromCenter = Math.abs(positionFromLeft - 0.5) * 2; // 0 at center, 1 at edges
        const sensitivityMultiplier = 0.35 + ((1 - distanceFromCenter) * 0.65);

        // Drag right (positive deltaX) = zoom in (decrease range) - INVERTED
        // Drag left (negative deltaX) = zoom out (increase range) - INVERTED
        const baseDragSensitivity = 0.001; // Base sensitivity
        const dragSensitivity = baseDragSensitivity * sensitivityMultiplier;

        if (xAxisDragStartDomain) {
            const startRange = xAxisDragStartDomain[1] - xAxisDragStartDomain[0];
            // Always use the center of the initial time domain as zoom center
            const timeCenterX = (xAxisDragStartDomain[0] + xAxisDragStartDomain[1]) / 2;

            // Calculate zoom factor from drag distance
            // Positive deltaX (drag right) decreases range (zoom in) - INVERTED
            // Negative deltaX (drag left) increases range (zoom out) - INVERTED
            const zoomFactor = 1 - (deltaX * dragSensitivity);

            let newXDomainRange = startRange / zoomFactor;

            // Apply zoom limits
            if (xAxisMinRange !== null && newXDomainRange < xAxisMinRange) {
                newXDomainRange = xAxisMinRange;
            }
            if (xAxisMaxRange !== null && newXDomainRange > xAxisMaxRange) {
                newXDomainRange = xAxisMaxRange;
            }

            // Always zoom from the horizontal center of the time range
            const newXDomain = [
                timeCenterX - newXDomainRange / 2,
                timeCenterX + newXDomainRange / 2
            ];

            // Clamp domain to prevent invalid ranges
            if (newXDomainRange > 0 && newXDomain[0] < newXDomain[1]) {
                baseXScale.domain(newXDomain);

                // Update working scale (no transform needed - we use baseXScale directly)
                xScale = baseXScale;

                // Update chart
                if (renderAnimationFrame) {
                    cancelAnimationFrame(renderAnimationFrame);
                }
                renderAnimationFrame = requestAnimationFrame(() => {
                    updateAxesAndGrid();
                    updateCandlesticks();
                    updateStructureRenders(); // Update structure positions after zoom
                    if (updateThrottleTimer) {
                        clearTimeout(updateThrottleTimer);
                        updateThrottleTimer = null;
                    }
                    updateChartDisplayImmediate();
                    recordFrameForFps();

                    // Check if we need to load more historical candles (lazy loading)
                    if (checkNeedMoreCandles()) {
                        loadMoreHistoricalCandles();
                    }
                });
            }
        }
        return;
    }

    if (event.sourceEvent && event.sourceEvent.type === 'mouseup') {
        // Reset drag state
        xAxisDragStartX = null;
        xAxisDragStartDomain = null;
        return;
    }
}

// X-axis zoom functionality removed - now handled by main chart zoom with x-axis zoom logic

// Main chart zoom functions removed - zoom functionality disabled for main chart panel

function formatTFKey(tf) {
    // Keep minute 'm' lowercase to avoid confusion with monthly 'M'
    if (tf.endsWith('m') && tf !== '1M') return tf;
    return tf.toUpperCase();
}

/**
 * Collect and export swings for multiple timeframes
 * LEGACY: swing-detection and export-swings APIs were removed - this is now a no-op stub
 */
async function collectAndExportSwings() {
    // Legacy swing detection API was removed - no-op
    return;
}

/**
 * Toggle render state for an algorithm
 */
async function toggleRender(algoName) {
    renderStates[algoName] = !renderStates[algoName];

    if (!renderStates[algoName]) {
        clearRender(algoName);
    } else {
        updateChartDisplay();
    }
}




/**
 * Clear render from chart
 */
function clearRender(algoName) {
    // Remove algorithm-specific overlays
    if (algoName === 'keyLevels') {
        g.selectAll('.key-levels-group').remove();
        g.selectAll('.key-level-line').remove();
        g.selectAll('.key-level-label').remove();
    } else if (algoName === 'swings') {
        g.selectAll('.swings-group').remove();
        g.selectAll('.swing-line').remove();
        g.selectAll('.swing-label').remove();
        g.selectAll('.swing-bos').remove();
        g.selectAll('.swing-choch').remove();
        g.selectAll('.swing-quality').remove();
        g.selectAll('.swing-quality-box').remove();
    } else if (algoName === 'phases') {
        g.selectAll('.phases-group').remove();
        g.selectAll('.phase-rect').remove();
        g.selectAll('.phase-label').remove();
    } else if (algoName === 'events') {
        g.selectAll('.events-group').remove();
        g.selectAll('.event-marker').remove();
        g.selectAll('.event-label').remove();
    } else if (algoName === 'volatility') {
        g.selectAll('.volatility-group').remove();
        g.selectAll('.volatility-rect').remove();
        g.selectAll('.volatility-label').remove();
    } else if (algoName === 'momentum') {
        g.selectAll('.momentum-group').remove();
        g.selectAll('.momentum-rect').remove();
    } else if (algoName === 'volume') {
        g.selectAll('.volume-group').remove();
        g.selectAll('.volume-label').remove();
    } else if (algoName === 'emas') {
        g.selectAll('.ema-line').remove();
        g.selectAll('.ema-label').remove();
    } else if (algoName === 'consolidation') {
        g.selectAll('.consolidation-group').remove();
        g.selectAll('.consolidation-rect').remove();
    } else if (algoName === 'universalStructure') {
        // Clear persistent structure layer for phases/swings/events
        g.selectAll('.persistent-structure-layer').remove();
        g.selectAll('.client-structure-group').remove();
        g.selectAll('.client-phases-layer').remove();
    } else {
        g.selectAll(`.${algoName}`).remove();
    }

    // Don't call renderChart() here - it resets the user's pan/zoom position
    // Just removing the overlays is sufficient
}

/**
 * Update chart display with all enabled algorithm renders (immediate, no throttle)
 * Used during zoom/drag for smooth movement
 */
async function updateChartDisplayImmediate() {
    if (!chartData || chartData.x.length === 0) return;

    // UMA lookback highlight removed per user request
    // drawUmaLookbackHighlight();

    // Clear all algorithm overlays first (except persistent structure layer)
    g.selectAll('.algorithm-overlay').remove();
    g.selectAll('.key-level-line').remove();
    g.selectAll('.key-level-label').remove();
    g.selectAll('.key-level-label-bg').remove();
    g.selectAll('.key-level-type').remove();
    g.selectAll('.key-level-type-bg').remove();

    // Create overlay group for algorithm renders
    const overlay = g.append('g')
        .attr('class', 'algorithm-overlay')
        .attr('clip-path', 'url(#chart-clip)');

    // Call detection functions based on render states (in parallel where possible)
    const promises = [];

    if (renderStates.swings) {
        promises.push(detectAndDrawSwings(overlay));
    }

    // Handle structure updates - orchestrator takes priority if it has rendered
    if (typeof StructureOrchestrator !== 'undefined' && universalStructureData) {
        // Create structure layer if needed
        let structureLayer = g.select('.persistent-structure-layer');
        if (structureLayer.empty()) {
            structureLayer = g.insert('g', ':first-child')
                .attr('class', 'persistent-structure-layer')
                .attr('clip-path', 'url(#chart-clip)');
        }

        // Update context with current scales (this does NOT trigger redraws)
        StructureOrchestrator.setContext(universalStructureData, chartData, structureLayer, xScale, yScale, {
            selectedTimeframe: currentTimeframe
        });

        // If user has already rendered via play button, let orchestrator handle updates
        if (StructureOrchestrator.isRendered) {
            StructureOrchestrator.updateScales(xScale, yScale);
        }
    }

    // Key levels rendering disabled - now handled by orchestrator
    // if (universalStructureData && universalStructureData.key_levels_by_timeframe) {
    //     const currentTfKeyLevels = universalStructureData.key_levels_by_timeframe[currentTimeframe];
    //     if (currentTfKeyLevels && currentTfKeyLevels.length > 0) {
    //         renderKeyLevels(overlay, currentTfKeyLevels, xScale, yScale);
    //     }
    // }

    if (renderStates.volatility) {
        promises.push(detectAndDrawVolatility(overlay));
    }

    if (renderStates.momentum) {
        promises.push(detectAndDrawMomentum(overlay));
    }

    if (renderStates.volume) {
        promises.push(detectAndDrawVolume(overlay));
    }

    if (renderStates.emas) {
        promises.push(detectAndDrawEMAs(overlay));
    }

    if (renderStates.consolidation) {
        promises.push(detectAndDrawConsolidation(overlay));
    }

    // Wait for all renders to complete
    await Promise.all(promises);

    // Update DrawingManager overlays (S/R zones, etc.) with current scales
    if (typeof DrawingManager !== 'undefined' && DrawingManager.isInitialized) {
        DrawingManager.updateScales(xScale, yScale);
    }

    // Update Market Narrator panel with latest data
    if (typeof MarketNarrator !== 'undefined' && MarketNarrator.update) {
        MarketNarrator.update(currentSymbol, currentTimeframe, chartData, universalStructureData);
    }
}

/**
 * Draw shaded region showing how far back the Universal Market Analyzer looks
 * Uses UMA_LOOKBACK_PERIODS candles on the currently selected timeframe.
 */
function drawUmaLookbackHighlight() {
    if (!g || !xScale || !chartData || !chartData.x || chartData.x.length === 0) return;

    // Remove any existing highlight
    g.selectAll('.uma-lookback-highlight').remove();

    const totalCandles = chartData.x.length;
    const candlesToHighlight = Math.min(UMA_LOOKBACK_PERIODS, totalCandles);
    if (candlesToHighlight <= 0) return;

    const startIndex = totalCandles - candlesToHighlight;
    const endIndex = totalCandles - 1;

    const startTime = chartData.x[startIndex];
    const endTime = chartData.x[endIndex];
    if (!startTime || !endTime) return;

    const x1 = xScale(startTime);
    const x2 = xScale(endTime);
    const width = x2 - x1;
    if (!isFinite(x1) || !isFinite(x2) || width <= 0) return;

    const rect = g.append('rect')
        .attr('class', 'uma-lookback-highlight')
        .attr('x', x1)
        .attr('y', 0)
        .attr('width', width)
        .attr('height', chartHeight)
        .attr('fill', 'var(--blue)')
        .attr('fill-opacity', 0.06)
        .attr('stroke', 'var(--blue)')
        .attr('stroke-opacity', 0.4)
        .attr('stroke-width', 1)
        .attr('clip-path', 'url(#chart-clip)')
        .style('pointer-events', 'none');

    // Ensure the highlight sits behind candles and overlays
    if (typeof rect.lower === 'function') {
        rect.lower();
    }
}

/**
 * Render key levels as horizontal lines across the chart
 */
function renderKeyLevels(overlay, keyLevels, xScale, yScale) {
    if (!keyLevels || !Array.isArray(keyLevels) || keyLevels.length === 0) {
        console.log('  No key levels to render');
        return;
    }

    console.log(`  Rendering ${keyLevels.length} key levels from universal structure`);

    // Remove existing key levels
    overlay.selectAll('.key-level-line').remove();
    overlay.selectAll('.key-level-label').remove();

    // Define colors for different level types
    const LEVEL_COLORS = {
        'resistance': '#ef4444',        // Red
        'support': '#22c55e',          // Green
        'structural_high': '#f59e0b',  // Orange
        'structural_low': '#3b82f6',   // Blue
        'high': '#f59e0b',             // Orange (fallback)
        'low': '#3b82f6',              // Blue (fallback)
        'unknown': '#6b7280'           // Gray
    };

    // Get chart dimensions
    const xRange = xScale.range();
    const xStart = Math.min(xRange[0], xRange[1]);
    const xEnd = Math.max(xRange[0], xRange[1]);

    keyLevels.forEach((level, index) => {
        if (!level || typeof level.price !== 'number') {
            console.log(`    Skipping invalid level at index ${index}:`, level);
            return;
        }

        const price = level.price;
        const levelType = level.levelType || 'unknown';
        const strength = level.strength || 1.0;
        const touches = level.touches || 1;
        const source = level.source || 'unknown';
        const label = level.label || levelType;

        // Calculate y position
        const y = yScale(price);
        if (isNaN(y)) {
            console.log(`    Skipping level with invalid y position: price=${price}, y=${y}`);
            return;
        }

        // Determine line color and style based on level type
        const baseColor = LEVEL_COLORS[levelType] || LEVEL_COLORS.unknown;

        // Adjust opacity based on strength (0.3 to 0.8)
        const opacity = Math.max(0.3, Math.min(0.8, 0.3 + strength * 0.5));

        // Adjust line width based on touches (1 to 3 pixels)
        const lineWidth = Math.max(1, Math.min(3, 1 + touches * 0.5));

        // Draw the horizontal line across the full chart width
        overlay.append('line')
            .attr('class', 'key-level-line')
            .attr('x1', xStart)
            .attr('y1', y)
            .attr('x2', xEnd)
            .attr('y2', y)
            .attr('stroke', baseColor)
            .attr('stroke-width', lineWidth)
            .attr('stroke-opacity', opacity)
            .attr('stroke-dasharray', levelType.includes('structural') ? '5,5' : 'none')
            .style('pointer-events', 'none');

        // Add price label on the right side
        const labelX = xEnd - 10;  // 10px from right edge
        const labelY = y - 5;      // Slightly above the line

        // Background rectangle for label
        const labelText = `$${price.toFixed(2)}`;
        const textWidth = labelText.length * 7;  // Rough estimate

        overlay.append('rect')
            .attr('class', 'key-level-label-bg')
            .attr('x', labelX - textWidth - 4)
            .attr('y', labelY - 12)
            .attr('width', textWidth + 8)
            .attr('height', 16)
            .attr('fill', 'rgba(0, 0, 0, 0.8)')
            .attr('stroke', baseColor)
            .attr('stroke-width', 1)
            .attr('rx', 3);

        // Price text
        overlay.append('text')
            .attr('class', 'key-level-label')
            .attr('x', labelX)
            .attr('y', labelY)
            .attr('text-anchor', 'end')
            .attr('fill', 'white')
            .attr('font-size', '11px')
            .attr('font-weight', 'bold')
            .attr('font-family', 'monospace')
            .text(labelText);

        // Add level type indicator on the left
        const typeLabel = levelType.replace('_', ' ').toUpperCase();
        const typeLabelX = xStart + 10;
        const typeLabelY = y - 5;

        overlay.append('rect')
            .attr('class', 'key-level-type-bg')
            .attr('x', typeLabelX - 2)
            .attr('y', typeLabelY - 12)
            .attr('width', typeLabel.length * 6 + 4)
            .attr('height', 16)
            .attr('fill', baseColor)
            .attr('stroke', 'white')
            .attr('stroke-width', 1)
            .attr('rx', 2);

        overlay.append('text')
            .attr('class', 'key-level-type')
            .attr('x', typeLabelX)
            .attr('y', typeLabelY)
            .attr('text-anchor', 'start')
            .attr('fill', 'white')
            .attr('font-size', '9px')
            .attr('font-weight', 'bold')
            .text(typeLabel);

        if (index < 3) {
            console.log(`    Level ${index}: ${levelType} @ $${price.toFixed(2)} (strength: ${strength.toFixed(2)}, touches: ${touches})`);
        }
    });

    console.log(`  ✓ Rendered ${keyLevels.length} key levels`);
}

/**
 * Update chart display with all enabled algorithm renders (throttled for performance)
 */
async function updateChartDisplay() {
    if (!chartData || chartData.x.length === 0) return;

    // Throttle updates to prevent excessive rendering
    if (updateThrottleTimer) {
        clearTimeout(updateThrottleTimer);
    }

    updateThrottleTimer = setTimeout(async () => {
        await updateChartDisplayImmediate();
    }, 50); // 50ms throttle
}

/**
 * Setup event listeners
 */
function setupEventListeners() {
    console.log('🔧 setupEventListeners called');

    // Get fresh references to DOM elements (in case they weren't available at module load time)
    const symbolSelectEl = document.getElementById('symbolSelect');
    const timeframeSelectEl = document.getElementById('timeframeSelect');

    console.log('🔧 symbolSelectEl:', symbolSelectEl);
    console.log('🔧 timeframeSelectEl:', timeframeSelectEl);

    if (!symbolSelectEl || !timeframeSelectEl) {
        console.error('❌ Could not find symbolSelect or timeframeSelect elements');
        return;
    }

    console.log('✅ Setting up event listeners for selects');

    symbolSelectEl.addEventListener('change', async (e) => {
        console.log('📊 Symbol changed to:', e.target.value);
        const wasRunning = isRunning;
        if (wasRunning) stopUpdate();
        currentSymbol = e.target.value;
        window.currentSymbol = currentSymbol; // Update for ConsolePrint

        // Show loading state on bento cards and narrator panel
        showPanelsLoading();

        // Clear pipeline cache to ensure fresh data for new symbol
        if (window.pipelineCache) {
            window.pipelineCache.clear();
            console.log('🗑️ Cleared pipeline cache for symbol change');
        }

        // Clear stored analysis data
        window.deepPhaseAnalysisData = null;
        window.lastMarketAnalysisData = null;
        window.lastMarketNarrative = null;
        window.lastMarketWarnings = null;

        if (window.updateChartTitle) window.updateChartTitle();
        try {
            await resetChart();
            if (wasRunning) await startUpdate();

            // Update Core Engine with new symbol
            if (typeof CoreEngine !== 'undefined' && CoreEngine.setSymbol) {
                CoreEngine.setSymbol(currentSymbol);
            }
        } finally {
            // Hide loading state after data is loaded
            hidePanelsLoading();
        }
    });

    // Debounce timeframe changes
    let timeframeSwitchTimeout = null;
    timeframeSelectEl.addEventListener('change', async (e) => {
        console.log('⏱️ Timeframe change event fired:', e.target.value);

        // Clear any pending timeframe switch
        if (timeframeSwitchTimeout) {
            clearTimeout(timeframeSwitchTimeout);
        }

        const wasRunning = isRunning;
        if (wasRunning) stopUpdate();
        currentTimeframe = e.target.value;
        window.currentTimeframe = currentTimeframe; // Update for ConsolePrint

        // Save selected timeframe to localStorage
        localStorage.setItem('selectedTimeframe', currentTimeframe);

        // Show loading state on bento cards and narrator panel
        showPanelsLoading();

        // Clear pipeline cache to ensure fresh data for new timeframe
        if (window.pipelineCache) {
            window.pipelineCache.clear();
            console.log('🗑️ Cleared pipeline cache for timeframe change');
        }

        // Clear stored analysis data
        window.deepPhaseAnalysisData = null;
        window.lastMarketAnalysisData = null;
        window.lastMarketNarrative = null;
        window.lastMarketWarnings = null;

        // Reset orchestrator to Ready state when timeframe changes
        if (typeof StructureOrchestrator !== 'undefined' && StructureOrchestrator.clearAll) {
            StructureOrchestrator.clearAll();
        }

        if (window.updateChartTitle) window.updateChartTitle();

        // Update HTF badges when timeframe changes
        updateHTFBadges();

        // Reset chart with new timeframe data
        console.log(`⏱️ Switching timeframe to ${currentTimeframe}...`);
        timeframeSwitchTimeout = setTimeout(async () => {
            try {
                await resetChart();
                if (wasRunning) await startUpdate();

                // Update Core Engine with new timeframe
                if (typeof CoreEngine !== 'undefined' && CoreEngine.setTimeframe) {
                    CoreEngine.setTimeframe(currentTimeframe);
                }
            } finally {
                // Hide loading state after data is loaded
                hidePanelsLoading();
            }
        }, 100);
    });

    // HTF badge toggle buttons
    const htfToggles = document.querySelectorAll('.htf-toggle');
    htfToggles.forEach((badge, index) => {
        badge.addEventListener('click', async () => {
            selectedHtfIndex = index;
            updateHTFBadges();
            // Reload HTF panel data only
            await loadHTFPanelData();
        });
    });

    // Reset chart button
    const resetChartBtn = document.getElementById('resetChartBtn');
    if (resetChartBtn) {
        resetChartBtn.addEventListener('click', resetChartToDefault);
    }

    // Theme toggle
    if (themeToggleBtn) {
        themeToggleBtn.addEventListener('click', toggleTheme);
    }

    // Initialize chart context menu (right-click)
    if (typeof ChartContextMenu !== 'undefined') {
        const chartSvg = document.getElementById('candlestickChart');
        if (chartSvg) {
            ChartContextMenu.init(chartSvg, baseYScale);
            console.log('📋 ChartContextMenu initialized');
        }
    }

    // Market Analysis Panel Toggle
    const toggleMarketAnalysisBtn = document.getElementById('toggleMarketAnalysis');
    if (toggleMarketAnalysisBtn) {
        toggleMarketAnalysisBtn.addEventListener('click', () => {
            if (window.marketAnalysis && window.marketAnalysis.togglePanel) {
                window.marketAnalysis.togglePanel();
                // Toggle active state on button
                toggleMarketAnalysisBtn.classList.toggle('active');
            }
        });
    }

    // Universal Market Analyzer button
    const runAnalyzerBtn = document.getElementById('runAnalyzerBtn');
    if (runAnalyzerBtn) {
        if (typeof runUniversalMarketAnalysis === 'function') {
            runAnalyzerBtn.addEventListener('click', async () => {
                try {
                    const symbol = symbolSelect?.value || 'BTCUSDT';
                    const tf = currentTimeframe || '1h';
                    console.log(`🚀 Running Universal Market Analyzer for ${symbol} @ ${tf}...`);
                    const analysis = await runUniversalMarketAnalysis({
                        symbol,
                        current_timeframe: tf,
                        periods: UMA_LOOKBACK_PERIODS
                    });

                    console.log('\n' + '='.repeat(80));
                    console.log('✅ UNIVERSAL MARKET ANALYSIS COMPLETE');
                    console.log('='.repeat(80));
                    console.log(`📊 Symbol: ${symbol} | Timeframe: ${tf}`);
                    console.log(`📈 Analyzed Timeframes: ${Object.keys(analysis.timeframes || {}).join(', ')}`);

                    // Log each timeframe's analysis
                    if (analysis.timeframes) {
                        Object.entries(analysis.timeframes).forEach(([timeframe, tfData]) => {
                            console.log(`\n[${timeframe.toUpperCase()}] ${tfData.trend_direction || 'UNKNOWN'} (strength: ${tfData.trend_strength || 0})`);
                            console.log(`  Swings: ${tfData.swings_count || 0} | Events: ${tfData.events_count || 0} | Levels: ${tfData.levels_count || 0}`);
                            console.log(`  Macro: ${tfData.macro_trend_direction || 'UNKNOWN'} (${tfData.macro_trend_strength || 0})`);
                            console.log(`  Micro: ${tfData.micro_trend_direction || 'UNKNOWN'} (${tfData.micro_trend_strength || 0})`);
                        });
                    }

                    console.log('\n📊 Complete analysis object:', analysis);
                    console.log('='.repeat(80) + '\n');

                    // Optional: later we can surface this in a dedicated UI panel
                } catch (error) {
                    console.error('❌ Failed to run Universal Market Analyzer:', error);
                }
            });
            console.log('✅ Universal Market Analyzer button listener attached');
        } else {
            console.warn('⚠️ Universal Market Analyzer function not yet available');
            runAnalyzerBtn.disabled = true;
            runAnalyzerBtn.title = 'Waiting for indicators-api.js to load...';
        }
    }

    // Universal Structure Pipeline - Now runs automatically on chart load
    // Button listener disabled - pipeline runs after chart data is fetched
    const runPipelineBtn = document.getElementById('runPipelineBtn');
    if (runPipelineBtn) {
        // Disable button since pipeline runs automatically
        runPipelineBtn.disabled = true;
        runPipelineBtn.title = 'Pipeline runs automatically on chart load';
        console.log('ℹ️  Universal Structure Pipeline runs automatically on chart load');
    }

    // Start/Stop, Reset, and Zoom buttons removed from UI
    // Zoom still works via mouse wheel/gestures

    // ========================================
    // FAVORITE TIMEFRAMES FUNCTIONALITY
    // ========================================
    initializeFavoriteTimeframes();
}

/**
 * Initialize favorite timeframes functionality
 * - Loads favorites from localStorage
 * - Renders favorite chips
 * - Sets up custom dropdown with inline star buttons
 */
function initializeFavoriteTimeframes() {
    const STORAGE_KEY = 'favoriteTimeframes';
    const favoritesContainer = document.getElementById('favoriteTimeframes');
    const favoritesDivider = document.getElementById('favoritesDivider');
    const timeframeSelectEl = document.getElementById('timeframeSelect');

    // Custom dropdown elements
    const dropdownWrapper = document.getElementById('timeframeDropdownWrapper');
    const dropdownTrigger = document.getElementById('timeframeDropdownTrigger');
    const dropdownMenu = document.getElementById('timeframeDropdownMenu');
    const timeframeCurrent = document.getElementById('timeframeCurrent');

    if (!favoritesContainer || !timeframeSelectEl) {
        console.warn('⚠️ Favorite timeframes elements not found');
        return;
    }

    // Load favorites from localStorage
    function loadFavorites() {
        try {
            const stored = localStorage.getItem(STORAGE_KEY);
            return stored ? JSON.parse(stored) : [];
        } catch (e) {
            console.warn('Failed to load favorite timeframes:', e);
            return [];
        }
    }

    // Save favorites to localStorage
    function saveFavorites(favorites) {
        try {
            localStorage.setItem(STORAGE_KEY, JSON.stringify(favorites));
        } catch (e) {
            console.warn('Failed to save favorite timeframes:', e);
        }
    }

    // Get display name for timeframe
    function getTimeframeDisplay(tf) {
        const displays = {
            '1m': '1m', '5m': '5m', '15m': '15m',
            '1h': '1H', '4h': '4H', '1d': '1D',
            '1w': '1W', '1M': '1M'
        };
        return displays[tf] || tf.toUpperCase();
    }

    // Toggle dropdown open/close
    function toggleDropdown(forceClose = false) {
        if (!dropdownMenu || !dropdownTrigger) return;

        if (forceClose || dropdownMenu.classList.contains('show')) {
            dropdownMenu.classList.remove('show');
            dropdownTrigger.classList.remove('open');
        } else {
            dropdownMenu.classList.add('show');
            dropdownTrigger.classList.add('open');
            updateDropdownStars();
            updateDropdownActiveItem();
        }
    }

    // Update star buttons in dropdown to reflect favorites
    function updateDropdownStars() {
        if (!dropdownMenu) return;
        const favorites = loadFavorites();
        const starBtns = dropdownMenu.querySelectorAll('.tf-star-btn');

        starBtns.forEach(btn => {
            const tf = btn.dataset.tf;
            if (favorites.includes(tf)) {
                btn.classList.add('is-favorite');
            } else {
                btn.classList.remove('is-favorite');
            }
        });
    }

    // Update active item in dropdown
    function updateDropdownActiveItem() {
        if (!dropdownMenu) return;
        const currentValue = timeframeSelectEl.value;
        const items = dropdownMenu.querySelectorAll('.timeframe-dropdown-item');

        items.forEach(item => {
            if (item.dataset.value === currentValue) {
                item.classList.add('active');
            } else {
                item.classList.remove('active');
            }
        });
    }

    // Update dropdown trigger display
    function updateDropdownTrigger() {
        if (!timeframeCurrent) return;
        timeframeCurrent.textContent = getTimeframeDisplay(timeframeSelectEl.value);
    }

    // Render favorite chips
    function renderFavorites() {
        const favorites = loadFavorites();
        favoritesContainer.innerHTML = '';

        favorites.forEach(tf => {
            const chip = document.createElement('div');
            chip.className = 'tf-chip';
            if (tf === currentTimeframe) {
                chip.classList.add('active');
            }
            chip.dataset.timeframe = tf;

            const label = document.createElement('span');
            label.className = 'chip-label';
            label.textContent = getTimeframeDisplay(tf);

            const removeBtn = document.createElement('span');
            removeBtn.className = 'chip-remove';
            removeBtn.textContent = '×';
            removeBtn.title = 'Remove from favorites';

            chip.appendChild(label);
            chip.appendChild(removeBtn);

            // Click on chip to switch timeframe
            chip.addEventListener('click', (e) => {
                if (e.target.classList.contains('chip-remove')) return;
                timeframeSelectEl.value = tf;
                timeframeSelectEl.dispatchEvent(new Event('change'));
                updateDropdownTrigger();
            });

            // Click on remove button to unfavorite
            removeBtn.addEventListener('click', (e) => {
                e.stopPropagation();
                removeFavorite(tf);
            });

            favoritesContainer.appendChild(chip);
        });

        // Show/hide divider based on favorites count
        if (favoritesDivider) {
            if (favorites.length > 0) {
                favoritesDivider.style.display = '';
            } else {
                favoritesDivider.style.display = 'none';
            }
        }

        // Update dropdown stars
        updateDropdownStars();
    }

    // Add timeframe to favorites
    function addFavorite(tf) {
        const favorites = loadFavorites();
        if (!favorites.includes(tf)) {
            favorites.push(tf);
            saveFavorites(favorites);
            renderFavorites();
            console.log(`⭐ Added ${tf} to favorites`);
        }
    }

    // Remove timeframe from favorites
    function removeFavorite(tf) {
        let favorites = loadFavorites();
        favorites = favorites.filter(f => f !== tf);
        saveFavorites(favorites);
        renderFavorites();
        console.log(`⭐ Removed ${tf} from favorites`);
    }

    // Toggle favorite for a specific timeframe
    function toggleFavorite(tf, starBtn) {
        const favorites = loadFavorites();

        // Add animation to star button
        if (starBtn) {
            starBtn.classList.add('animating');
            setTimeout(() => starBtn.classList.remove('animating'), 300);
        }

        if (favorites.includes(tf)) {
            removeFavorite(tf);
        } else {
            addFavorite(tf);
        }
    }

    // Update active chip when timeframe changes
    function updateActiveChip() {
        const chips = favoritesContainer.querySelectorAll('.tf-chip');
        chips.forEach(chip => {
            if (chip.dataset.timeframe === currentTimeframe) {
                chip.classList.add('active');
            } else {
                chip.classList.remove('active');
            }
        });
        updateDropdownTrigger();
        updateDropdownActiveItem();
    }

    // Setup dropdown trigger clicks - both main button and arrow button toggle dropdown
    const dropdownArrowBtn = document.getElementById('timeframeMenuToggle');

    if (dropdownTrigger) {
        dropdownTrigger.addEventListener('click', (e) => {
            e.stopPropagation();
            toggleDropdown();
        });
    }

    if (dropdownArrowBtn) {
        dropdownArrowBtn.addEventListener('click', (e) => {
            e.stopPropagation();
            toggleDropdown();
        });
    }

    // Setup dropdown item clicks
    if (dropdownMenu) {
        const items = dropdownMenu.querySelectorAll('.timeframe-dropdown-item');
        items.forEach(item => {
            // Click on item (but not star) to select timeframe
            item.addEventListener('click', (e) => {
                // Ignore clicks on the star button
                if (e.target.closest('.tf-star-btn')) {
                    console.log('Click on star button - ignoring for selection');
                    return;
                }

                const value = item.dataset.value;
                console.log(`📅 Timeframe dropdown item clicked: ${value}`);

                timeframeSelectEl.value = value;
                timeframeSelectEl.dispatchEvent(new Event('change'));
                updateDropdownTrigger();

                // Force close dropdown with slight delay to ensure UI updates
                requestAnimationFrame(() => {
                    toggleDropdown(true);
                    console.log('Dropdown closed');
                });
            });
        });

        // Setup star button clicks
        const starBtns = dropdownMenu.querySelectorAll('.tf-star-btn');
        starBtns.forEach(btn => {
            btn.addEventListener('click', (e) => {
                e.stopPropagation();
                const tf = btn.dataset.tf;
                toggleFavorite(tf, btn);
            });
        });
    }

    // Close dropdown when clicking outside
    document.addEventListener('click', (e) => {
        if (dropdownWrapper && !dropdownWrapper.contains(e.target)) {
            toggleDropdown(true);
        }
    });

    // Close dropdown on escape key
    document.addEventListener('keydown', (e) => {
        if (e.key === 'Escape') {
            toggleDropdown(true);
        }
    });

    // Listen for timeframe changes to update UI
    timeframeSelectEl.addEventListener('change', () => {
        setTimeout(updateActiveChip, 50); // Small delay to ensure currentTimeframe is updated
    });

    // Initial render
    renderFavorites();
    updateDropdownTrigger();
    console.log('✅ Favorite timeframes initialized with custom dropdown');
}

/**
 * Listen for narrator events to highlight swings
 */
window.addEventListener('narrator-highlight-swings', (event) => {
    const { indices, timestamps } = event.detail;
    // Highlight regular swings only
    const gSelection = g.select ? g : d3.select(g);
    if (typeof window.highlightSwingPoints === 'function') {
        window.highlightSwingPoints(indices, timestamps || [], gSelection, xScale, yScale, chartData, detectedSwings);
    }
});

window.addEventListener('narrator-clear-highlights', () => {
    console.log('🧹 Clearing narrator swing highlights');
    const gSelection = g.select ? g : d3.select(g);
    if (typeof window.clearNarratorHighlights === 'function') {
        window.clearNarratorHighlights(gSelection);
    }
});

/**
 * Fetch historical candlestick data from Binance or Backend (for forex)
 * @param {string} symbol - Trading pair symbol
 * @param {string} interval - Candle interval (1m, 5m, 1h, etc)
 * @param {number} limit - Max candles to fetch (default 5000)
 * @param {Date} startTime - Optional: fetch candles AFTER this time
 * @param {Date} endTime - Optional: fetch candles BEFORE this time (for lazy loading)
 */
async function fetchHistoricalData(symbol, interval, limit = 5000, startTime = null, endTime = null) {
    // Forex pairs that need to go through backend API (Massive.com/Polygon.io)
    const FOREX_PAIRS = ['EURUSD', 'GBPUSD', 'USDJPY', 'AUDUSD', 'USDCAD', 'USDCHF', 'NZDUSD'];
    const isForex = FOREX_PAIRS.includes(symbol.toUpperCase());

    if (isForex) {
        // Fetch from backend API for forex pairs
        return await fetchFromBackendAPI(symbol, interval, limit);
    }

    // Fetch from Binance for crypto pairs
    try {
        const startTimeMs = startTime ? startTime.getTime() : null;
        const endTimeMs = endTime ? endTime.getTime() : null;

        let url = `${BINANCE_API_BASE}/klines?symbol=${symbol}&interval=${interval}&limit=${limit}`;
        if (startTimeMs) {
            url += `&startTime=${startTimeMs}`;
        }
        if (endTimeMs) {
            url += `&endTime=${endTimeMs - 1}`; // -1 to exclude the endTime candle (avoid duplicates)
        }

        console.log(`Fetching from: ${url}`);

        const response = await fetch(url, {
            method: 'GET',
            headers: {
                'Accept': 'application/json'
            }
        });

        if (!response.ok) {
            const errorText = await response.text();
            throw new Error(`HTTP ${response.status}: ${errorText || response.statusText}`);
        }

        const data = await response.json();

        if (!Array.isArray(data) || data.length === 0) {
            throw new Error(`No data returned from Binance API for ${symbol}`);
        }

        let candles = data.map(kline => ({
            timestamp: new Date(kline[0]),
            open: parseFloat(kline[1]),
            high: parseFloat(kline[2]),
            low: parseFloat(kline[3]),
            close: parseFloat(kline[4]),
            volume: parseFloat(kline[5])
        }));

        return candles;
    } catch (error) {
        console.error('Error fetching historical data:', error);
        throw error;
    }
}

/**
 * Fetch data from backend API (for forex pairs via Massive.com/Polygon.io)
 */
async function fetchFromBackendAPI(symbol, interval, limit) {
    try {
        const url = `${BACKEND_API_BASE}/api/chart-data?symbol=${symbol}&timeframe=${interval}&periods=${limit}`;
        console.log(`Fetching forex from backend: ${url}`);

        const response = await fetch(url, {
            method: 'GET',
            headers: {
                'Accept': 'application/json'
            }
        });

        if (!response.ok) {
            const errorText = await response.text();
            throw new Error(`HTTP ${response.status}: ${errorText || response.statusText}`);
        }

        const result = await response.json();

        if (!result.data || result.data.length === 0) {
            throw new Error(`No data returned from backend API for ${symbol}`);
        }

        // Convert backend format to chart format
        let candles = result.data.map(item => ({
            timestamp: new Date(item.time * 1000), // Backend returns Unix timestamp
            open: parseFloat(item.open),
            high: parseFloat(item.high),
            low: parseFloat(item.low),
            close: parseFloat(item.close),
            volume: parseFloat(item.volume || 0)
        }));

        console.log(`✅ Fetched ${candles.length} forex candles for ${symbol}`);
        return candles;
    } catch (error) {
        console.error('Error fetching from backend API:', error);
        throw error;
    }
}

/**
 * Initialize WebSocket connection for real-time updates
 * Features:
 * - Robust reconnection that handles Binance 24-hour timeout (code 1000)
 * - Health monitoring to detect zombie connections
 * - Automatic gap-filling to fetch missed candles after reconnection
 */
function initializeWebSocket() {
    // Clean up existing connection
    if (healthCheckInterval) {
        clearInterval(healthCheckInterval);
        healthCheckInterval = null;
    }
    if (websocket) {
        websocket.onclose = null;
        websocket.close();
        websocket = null;
    }

    const symbol = currentSymbol.toLowerCase();
    const interval = timeframeMap[currentTimeframe] || '1h';
    const stream = `${symbol}@kline_${interval}`;
    const wsUrl = `${BINANCE_WS_BASE}/${stream}`;

    console.log(`Connecting to Binance WebSocket: ${wsUrl}`);

    // Clear any existing reconnect timeout
    if (reconnectTimeout) {
        clearTimeout(reconnectTimeout);
        reconnectTimeout = null;
    }

    let reconnectAttempts = 0;
    const maxRapidReconnectAttempts = 5; // Limit for rapid reconnects (within 30s)
    const reconnectDelay = 3000;

    /**
     * Start health monitoring to detect zombie connections
     */
    const startHealthCheck = () => {
        if (healthCheckInterval) {
            clearInterval(healthCheckInterval);
        }
        healthCheckInterval = setInterval(() => {
            if (lastMessageTime && Date.now() - lastMessageTime > WS_MESSAGE_TIMEOUT) {
                console.warn('⚠️ WebSocket appears dead - no messages in 60s. Reconnecting...');
                if (websocket) {
                    websocket.close();
                }
            }
        }, WS_HEALTH_CHECK_INTERVAL);
    };

    /**
     * Fetch candles that may have been missed during disconnection
     */
    const fetchMissedCandles = async () => {
        if (chartData.x.length === 0) return;

        const lastCandleTime = chartData.x[chartData.x.length - 1].getTime();
        const now = Date.now();
        const timeSinceLast = now - lastCandleTime;

        // Get timeframe interval in milliseconds
        const tfIntervals = {
            '1m': 60000, '5m': 300000, '15m': 900000, '1h': 3600000,
            '4h': 14400000, '1d': 86400000, '1w': 604800000, '1M': 2592000000
        };
        const intervalMs = tfIntervals[currentTimeframe] || 3600000;

        // Only fetch if we might have missed candles (gap > 1.5x interval)
        if (timeSinceLast > intervalMs * 1.5) {
            console.log(`📊 Detected potential gap of ${Math.round(timeSinceLast / intervalMs)} candles, fetching missed data...`);

            try {
                const binanceInterval = timeframeMap[currentTimeframe] || '1h';
                const candlesToFetch = Math.min(100, Math.ceil(timeSinceLast / intervalMs) + 5);

                const response = await fetch(
                    `${BINANCE_API_BASE}/klines?symbol=${currentSymbol}&interval=${binanceInterval}&limit=${candlesToFetch}`
                );
                const data = await response.json();

                if (data && data.length > 0) {
                    let addedCount = 0;
                    for (const kline of data) {
                        const candleTime = new Date(kline[0]);
                        // Only add if this candle is newer than our last one
                        if (candleTime.getTime() > lastCandleTime) {
                            const existingIndex = chartData.x.findIndex(t => t.getTime() === candleTime.getTime());
                            if (existingIndex < 0) {
                                // Insert in chronological order
                                chartData.x.push(candleTime);
                                chartData.open.push(parseFloat(kline[1]));
                                chartData.high.push(parseFloat(kline[2]));
                                chartData.low.push(parseFloat(kline[3]));
                                chartData.close.push(parseFloat(kline[4]));
                                chartData.volume.push(parseFloat(kline[5]));
                                addedCount++;
                            }
                        }
                    }
                    if (addedCount > 0) {
                        console.log(`✅ Fetched ${addedCount} missed candles`);
                        // Re-render chart with new data
                        renderChart();
                    }
                }
            } catch (error) {
                console.error('Failed to fetch missed candles:', error);
            }
        }
    };

    const connect = () => {
        try {
            websocket = new WebSocket(wsUrl);

            websocket.onopen = async () => {
                console.log('✅ WebSocket connected to Binance');
                lastSuccessfulConnectionTime = Date.now();
                lastMessageTime = Date.now();
                reconnectAttempts = 0;

                if (statusEl) {
                    statusEl.textContent = 'Connected';
                    statusEl.className = 'status running';
                }

                if (reconnectTimeout) {
                    clearTimeout(reconnectTimeout);
                    reconnectTimeout = null;
                }

                // Start health monitoring
                startHealthCheck();

                // Fetch any missed candles (for reconnection scenarios)
                await fetchMissedCandles();
            };

            websocket.onmessage = async (event) => {
                lastMessageTime = Date.now(); // Update for health monitoring

                try {
                    const data = JSON.parse(event.data);

                    if (data.k) {
                        const kline = data.k;
                        const candle = {
                            timestamp: new Date(kline.t),
                            open: parseFloat(kline.o),
                            high: parseFloat(kline.h),
                            low: parseFloat(kline.l),
                            close: parseFloat(kline.c),
                            volume: parseFloat(kline.v)
                        };

                        if (kline.x) {
                            // Candle is closed - add or update it
                            await addCandleToChart(candle);
                        } else {
                            // Candle is still open - update current candle or add new one if timestamp changed
                            await updateCurrentCandle(candle);
                        }
                    }
                } catch (error) {
                    console.error('Error parsing WebSocket message:', error);
                }
            };

            websocket.onerror = (error) => {
                console.error('WebSocket error:', error);
            };

            websocket.onclose = (event) => {
                console.log(`WebSocket disconnected (code: ${event.code}, reason: ${event.reason || 'none'})`);

                // Clean up health monitoring
                if (healthCheckInterval) {
                    clearInterval(healthCheckInterval);
                    healthCheckInterval = null;
                }

                if (isRunning) {
                    // Determine if this is a rapid reconnect (within 30s of last success)
                    const timeSinceSuccess = lastSuccessfulConnectionTime
                        ? Date.now() - lastSuccessfulConnectionTime
                        : Infinity;
                    const isRapidReconnect = timeSinceSuccess < 30000;

                    // For rapid reconnects, apply limit to prevent infinite loops
                    // For normal disconnects (like 24-hour timeout), always reconnect
                    const shouldReconnect = !isRapidReconnect || reconnectAttempts < maxRapidReconnectAttempts;

                    if (shouldReconnect) {
                        reconnectAttempts++;
                        // Exponential backoff with cap
                        const delay = Math.min(reconnectDelay * Math.pow(1.5, reconnectAttempts - 1), 30000);

                        if (statusEl) {
                            statusEl.textContent = `Reconnecting in ${Math.round(delay / 1000)}s...`;
                            statusEl.className = 'status stopped';
                        }

                        console.log(`🔄 Scheduling reconnect in ${Math.round(delay / 1000)}s (attempt ${reconnectAttempts})`);

                        reconnectTimeout = setTimeout(() => {
                            if (isRunning) {
                                connect();
                            }
                        }, delay);
                    } else {
                        console.error('❌ Max rapid reconnection attempts reached. Please refresh the page.');
                        if (statusEl) {
                            statusEl.textContent = 'Connection Lost';
                            statusEl.className = 'status stopped';
                        }
                    }
                }
            };
        } catch (error) {
            console.error('Error creating WebSocket:', error);
        }
    };

    connect();
}

/**
 * Add new candle to chart
 */
async function addCandleToChart(candle) {
    // Check if candle already exists (by timestamp)
    const existingIndex = chartData.x.findIndex(t => t.getTime() === candle.timestamp.getTime());

    if (existingIndex >= 0) {
        // Update existing candle
        chartData.open[existingIndex] = candle.open;
        chartData.high[existingIndex] = candle.high;
        chartData.low[existingIndex] = candle.low;
        chartData.close[existingIndex] = candle.close;
        chartData.volume[existingIndex] = candle.volume;
    } else {
        // Add new candle
        chartData.x.push(candle.timestamp);
        chartData.open.push(candle.open);
        chartData.high.push(candle.high);
        chartData.low.push(candle.low);
        chartData.close.push(candle.close);
        chartData.volume.push(candle.volume);
    }

    // Update price display
    const lastPrice = chartData.close[chartData.close.length - 1];
    if (currentPriceEl) {
        currentPriceEl.textContent = `$${lastPrice.toFixed(2)}`;
    }

    // Check price alerts
    if (typeof AlertSystem !== 'undefined' && AlertSystem.checkPrice) {
        AlertSystem.checkPrice(lastPrice);
    }

    if (chartData.close.length > 1) {
        const prevPrice = chartData.close[chartData.close.length - 2];
        const change = ((lastPrice - prevPrice) / prevPrice) * 100;
        if (priceChangeEl) {
            priceChangeEl.textContent = `${change >= 0 ? '+' : ''}${change.toFixed(2)}%`;
            priceChangeEl.className = change >= 0 ? 'change positive' : 'change negative';
        }
    }

    const lastVolume = chartData.volume[chartData.volume.length - 1];
    if (volumeEl) {
        volumeEl.textContent = lastVolume.toFixed(2);
    }

    // Reset initialization flag when changing symbol/timeframe so chart reinitializes
    chartInitialized = false;

    // Re-render chart
    renderChart();
    await updateChartDisplay();
}

/**
 * Update current (open) candle (optimized - only updates last candle)
 * Also handles transition to new candle when timeframe changes
 */
async function updateCurrentCandle(candle) {
    const lastIndex = chartData.x.length - 1;

    if (lastIndex < 0) {
        // No candles yet, add this one
        chartData.x.push(candle.timestamp);
        chartData.open.push(candle.open);
        chartData.high.push(candle.high);
        chartData.low.push(candle.low);
        chartData.close.push(candle.close);
        chartData.volume.push(candle.volume);

        // Full render for first candle
        renderChart();
        await updateChartDisplay();
        return;
    }

    const lastTimestamp = chartData.x[lastIndex];
    const candleTime = candle.timestamp.getTime();
    const lastTime = lastTimestamp.getTime();

    // Check if this is a new candle (timestamp is different/newer)
    if (candleTime > lastTime) {
        // New candle has started - add it
        chartData.x.push(candle.timestamp);
        chartData.open.push(candle.open);
        chartData.high.push(candle.high);
        chartData.low.push(candle.low);
        chartData.close.push(candle.close);
        chartData.volume.push(candle.volume);

        // Update price display
        if (currentPriceEl) {
            const lastPrice = chartData.close[chartData.close.length - 1];
            currentPriceEl.textContent = `$${lastPrice.toFixed(2)}`;
        }

        // Update current price line
        updateCurrentPriceLine();

        // Re-render chart to show new candle
        renderChart();
        await updateChartDisplay();
        return;
    }

    // Check if this is the current candle (same timestamp)
    if (candleTime === lastTime) {
        // Update existing candle data
        chartData.high[lastIndex] = Math.max(chartData.high[lastIndex], candle.high);
        chartData.low[lastIndex] = Math.min(chartData.low[lastIndex], candle.low);
        chartData.close[lastIndex] = candle.close;
        chartData.volume[lastIndex] = candle.volume;

        // Update price display
        if (currentPriceEl) {
            const lastPrice = chartData.close[lastIndex];
            currentPriceEl.textContent = `$${lastPrice.toFixed(2)}`;
        }

        // Update current price line
        updateCurrentPriceLine();

        // Ensure we're using the current scales (they should be set in renderChart)
        // Use baseXScale and baseYScale directly since we're not using zoom transforms
        if (!baseXScale || !baseYScale) {
            console.warn('Scales not initialized, skipping candlestick update');
            return;
        }

        // Update only the last candlestick (much faster than full render)
        if (candlestickContainer) {
            // Find the candlestick by timestamp match, not by index
            const targetTimestamp = chartData.x[lastIndex].getTime();
            const lastCandle = candlestickContainer.selectAll('.candlestick')
                .filter(function (d) {
                    return d && d.timestamp && d.timestamp.getTime() === targetTimestamp;
                });

            if (!lastCandle.empty()) {
                const d = {
                    timestamp: chartData.x[lastIndex],
                    open: chartData.open[lastIndex],
                    high: chartData.high[lastIndex],
                    low: chartData.low[lastIndex],
                    close: chartData.close[lastIndex]
                };

                // Use baseXScale and baseYScale directly (they are the current working scales)
                const xPos = baseXScale(d.timestamp);
                const openY = baseYScale(d.open);
                const closeY = baseYScale(d.close);
                const highY = baseYScale(d.high);
                const lowY = baseYScale(d.low);

                lastCandle.attr('transform', `translate(${xPos},0)`);
                lastCandle.select('.wick-top')
                    .attr('y1', baseYScale(Math.max(d.open, d.close)))
                    .attr('y2', highY);
                lastCandle.select('.wick-bottom')
                    .attr('y1', baseYScale(Math.min(d.open, d.close)))
                    .attr('y2', lowY);
                lastCandle.select('.body')
                    .attr('y', baseYScale(Math.max(d.open, d.close)))
                    .attr('height', Math.abs(closeY - openY) || 1)
                    .attr('fill', d.close >= d.open ? '#10b981' : '#ef4444')
                    .attr('stroke', d.close >= d.open ? '#10b981' : '#ef4444');
            } else {
                // Candlestick not found in DOM (may be virtualized or not yet rendered)
                // Silently trigger a re-render on next frame
                if (!window._chartRenderPending) {
                    window._chartRenderPending = true;
                    requestAnimationFrame(() => {
                        window._chartRenderPending = false;
                        renderChart();
                    });
                }
            }
        }

        // Update y-scale if price moved outside current domain
        const currentYDomain = baseYScale.domain();
        if (candle.high > currentYDomain[1] || candle.low < currentYDomain[0]) {
            const data = chartData.x.map((timestamp, i) => ({
                timestamp,
                low: chartData.low[i],
                high: chartData.high[i]
            }));
            const minPrice = d3.min(data, d => d.low);
            const maxPrice = d3.max(data, d => d.high);
            const priceRange = maxPrice - minPrice;
            const padding = priceRange * 0.02;

            baseYScale.domain([
                Math.max(0, minPrice - padding),
                maxPrice + padding
            ]);

            // Update working scales
            xScale = baseXScale;
            yScale = baseYScale;

            // Update axes and grid
            updateAxesAndGrid();

            // Re-render the last candlestick with new scale
            if (candlestickContainer) {
                // Find the candlestick by timestamp match, not by index
                const targetTimestamp = chartData.x[lastIndex].getTime();
                const lastCandle = candlestickContainer.selectAll('.candlestick')
                    .filter(function (d) {
                        return d && d.timestamp && d.timestamp.getTime() === targetTimestamp;
                    });

                if (!lastCandle.empty()) {
                    const d = {
                        timestamp: chartData.x[lastIndex],
                        open: chartData.open[lastIndex],
                        high: chartData.high[lastIndex],
                        low: chartData.low[lastIndex],
                        close: chartData.close[lastIndex]
                    };

                    const xPos = baseXScale(d.timestamp);
                    const openY = baseYScale(d.open);
                    const closeY = baseYScale(d.close);
                    const highY = baseYScale(d.high);
                    const lowY = baseYScale(d.low);

                    lastCandle.attr('transform', `translate(${xPos},0)`);
                    lastCandle.select('.wick-top')
                        .attr('y1', baseYScale(Math.max(d.open, d.close)))
                        .attr('y2', highY);
                    lastCandle.select('.wick-bottom')
                        .attr('y1', baseYScale(Math.min(d.open, d.close)))
                        .attr('y2', lowY);
                    lastCandle.select('.body')
                        .attr('y', baseYScale(Math.max(d.open, d.close)))
                        .attr('height', Math.abs(closeY - openY) || 1)
                        .attr('fill', d.close >= d.open ? '#10b981' : '#ef4444')
                        .attr('stroke', d.close >= d.open ? '#10b981' : '#ef4444');
                }
            }
        }
    }
    // If timestamp is older, ignore it (shouldn't happen in normal operation)
}

/**
 * Toggle update (start/stop)
 */
async function toggleUpdate() {
    if (isRunning) {
        stopUpdate();
    } else {
        await startUpdate();
    }
}

/**
 * Start real-time updates
 */
async function startUpdate() {
    if (isRunning) return;

    isRunning = true;
    if (statusEl) {
        if (statusEl) {
            statusEl.textContent = 'Starting...';
            statusEl.className = 'status running';
        }
    }

    initializeWebSocket();
}

/**
 * Stop real-time updates
 */
function stopUpdate() {
    if (!isRunning) return;

    isRunning = false;
    if (statusEl) {
        statusEl.textContent = 'Stopped';
        statusEl.className = 'status stopped';
    }

    // Clear any pending reconnection attempts
    if (reconnectTimeout) {
        clearTimeout(reconnectTimeout);
        reconnectTimeout = null;
    }

    // Clear health check interval
    if (healthCheckInterval) {
        clearInterval(healthCheckInterval);
        healthCheckInterval = null;
    }

    if (websocket) {
        // Remove all event handlers to prevent errors during close
        websocket.onopen = null;
        websocket.onmessage = null;
        websocket.onerror = null;
        websocket.onclose = null;

        // Only close if WebSocket is in a state that can be closed
        // 0 = CONNECTING, 1 = OPEN, 2 = CLOSING, 3 = CLOSED
        if (websocket.readyState === WebSocket.CONNECTING || websocket.readyState === WebSocket.OPEN) {
            try {
                websocket.close();
            } catch (error) {
                // Ignore errors when closing (connection might already be closed)
                console.log('WebSocket close error (ignored):', error);
            }
        }

        websocket = null;
    }

    if (updateInterval) {
        clearInterval(updateInterval);
        updateInterval = null;
    }
}

/**
 * Reset chart
 */
async function resetChart() {
    stopUpdate();
    chartData = {
        x: [],
        open: [],
        high: [],
        low: [],
        close: [],
        volume: []
    };
    detectedSwings = [];
    detectedPhases = [];

    // Main chart zoom reset removed - zoom functionality disabled

    await loadHistoricalData();
}

// Placeholder functions for algorithm detection (to be implemented)
async function detectAndDrawSwings(overlay) {
    // Handle macro swings using universal structure swing scanner
    // Macro swings use swing points from the next higher timeframe
    if (renderStates.macroSwings) {
        if (typeof detectSwingStructure !== 'function') {
            console.error('Universal swing detection API not loaded.');
        } else {
            try {
                // Get the higher timeframe for macro swings
                const macroTimeframe = getMacroSwingTimeframe(currentTimeframe);

                if (!macroTimeframe) {
                    console.warn(`No higher timeframe available for macro swings on ${currentTimeframe}`);
                    return;
                }

                // Fetch data for the higher timeframe
                const macroInterval = timeframeMap[macroTimeframe] || macroTimeframe;
                const higherTFCandles = await fetchHistoricalData(currentSymbol, macroInterval, 5000);

                if (!higherTFCandles || higherTFCandles.length === 0) {
                    console.warn(`No data available for higher timeframe ${macroTimeframe}`);
                    return;
                }

                // Convert to chart data format
                const macroChartData = {
                    x: higherTFCandles.map(c => c.timestamp),
                    open: higherTFCandles.map(c => c.open),
                    high: higherTFCandles.map(c => c.high),
                    low: higherTFCandles.map(c => c.low),
                    close: higherTFCandles.map(c => c.close),
                    volume: higherTFCandles.map(c => c.volume)
                };

                // Detect macro swings using universal structure on higher timeframe data
                const macroSwings = await detectSwingStructure(
                    macroChartData,
                    macroTimeframe,
                    false, // Not a higher TF from the macro TF's perspective
                    swingSensitivity
                );

                // Render macro swings using standard swing renderer if available
                if (macroSwings.length > 0) {
                    if (typeof renderSwingsD3 === 'function') {
                        renderSwingsD3(macroSwings, overlay, xScale, yScale, {
                            showLabels: true,
                            showBOS: true,
                            showCHOCH: true,
                            showLines: true,
                            chartData: chartData
                        });
                    }
                }
            } catch (error) {
                console.error('Error in macro swing detection:', error);
            }
        }
    }

    // Micro swing detection removed (no longer used)

    // Handle regular swings using original scanner
    if (renderStates.swings) {
        if (typeof detectSwingStructure !== 'function' && typeof evaluateSwingsWithQuality !== 'function') {
            //console.error('Swing detection API not loaded.');
            return;
        }

        const isHigherTF = currentTimeframe === '4h' || currentTimeframe === '1d';

        try {
            if (typeof evaluateSwingsWithQuality === 'function') {
                detectedSwings = await evaluateSwingsWithQuality(
                    chartData,
                    currentTimeframe,
                    isHigherTF,
                    swingSensitivity
                );
            } else {
                detectedSwings = await detectSwingStructure(
                    chartData,
                    currentTimeframe,
                    isHigherTF,
                    swingSensitivity
                );
            }
        } catch (error) {
            //console.error('Error in swing detection:', error);
            return;
        }

        if (detectedSwings.length === 0) return;

        // Log external/internal classification
        const external = detectedSwings.filter(s => s.swing_class === 'external');
        const internal = detectedSwings.filter(s => s.swing_class === 'internal');
        const externalHighs = external.filter(s => s.type === 'high').length;
        const externalLows = external.filter(s => s.type === 'low').length;
        const internalHighs = internal.filter(s => s.type === 'high').length;
        const internalLows = internal.filter(s => s.type === 'low').length;
        //console.log(`📊 Regular swings detected: ${detectedSwings.length} total`);
        //console.log(`   🔵 External: ${externalHighs} highs, ${externalLows} lows`);
        //console.log(`   🟢 Internal: ${internalHighs} highs, ${internalLows} lows`);

        if (typeof renderSwingsD3 === 'function') {
            renderSwingsD3(detectedSwings, overlay, xScale, yScale, {
                showLabels: true,
                showBOS: true,
                showCHOCH: true,
                showLines: true,
                showQualityScores: true,
                chartData: chartData
            });
        }
    }
}

/**
 * Detect and draw volatility indicators
 * LEGACY: calculateVolatility API was removed - this is now a no-op stub
 */
async function detectAndDrawVolatility(overlay) {
    // Legacy volatility API was removed - no-op
    return;
}

/**
 * Detect and draw momentum indicators
 * LEGACY: calculateMomentum API was removed - this is now a no-op stub
 */
async function detectAndDrawMomentum(overlay) {
    // Legacy momentum API was removed - no-op
    return;
}

async function detectAndDrawVolume(overlay) {
    if (!renderStates.volume) return;

    if (!chartData || chartData.close.length < 2 || !chartData.volume) return;

    try {
        // Render volume bars for all candles (similar to Pine Script volume indicator)
        // Pass null for volumeData to indicate we want all candles rendered
        if (typeof renderVolumeD3 === 'function') {
            renderVolumeD3(null, chartData, overlay, xScale, yScale, {
                showLabels: false // No labels by default, just bars
            });
        }
    } catch (error) {
        console.error('Error in volume rendering:', error);
    }
}

/**
 * Detect and draw EMA indicators
 * LEGACY: calculateEMA API was removed - this is now a no-op stub
 */
async function detectAndDrawEMAs(overlay) {
    // Legacy EMA API was removed - no-op
    return;
}

/**
 * Detect and draw consolidation zones
 * LEGACY: calculateConsolidationZones API was removed - this is now a no-op stub
 */
async function detectAndDrawConsolidation(overlay) {
    // Legacy consolidation zones API was removed - no-op
    return;
}

/**
 * Initialize render orchestrators (Admin and User)
 */
function initializeRenderOrchestrators() {
    // No-op: render orchestrators removed from repository.
    adminOrchestrator = null;
    userOrchestrator = null;

    // Initialize Structure Orchestrator for animated structure renders
    if (typeof StructureOrchestrator !== 'undefined') {
        try {
            StructureOrchestrator.init();
            console.log('✅ Structure Orchestrator initialized');
        } catch (error) {
            console.error('❌ Failed to initialize Structure Orchestrator:', error);
        }
    } else {
        console.warn('⚠️ StructureOrchestrator not found. Retrying in 100ms...');
        // Retry after a short delay in case script hasn't loaded yet
        setTimeout(() => {
            if (typeof StructureOrchestrator !== 'undefined') {
                try {
                    StructureOrchestrator.init();
                    console.log('✅ Structure Orchestrator initialized (delayed)');
                } catch (error) {
                    console.error('❌ Failed to initialize Structure Orchestrator (delayed):', error);
                }
            } else {
                console.error('❌ StructureOrchestrator still not available after delay');
            }
        }, 100);
    }
}

/**
 * Initialize render mode toggle
 */
function initializeRenderModeToggle() {
    const toggle = document.getElementById('userRenderMode');
    if (!toggle) {
        // Toggle element not in DOM - this is fine, feature just won't be available
        return;
    }

    // Set initial state
    toggle.checked = isUserRenderMode;

    // Add change listener
    toggle.addEventListener('change', (e) => {
        isUserRenderMode = e.target.checked;
        console.log(`Render mode switched to: ${isUserRenderMode ? 'User (Animated)' : 'Admin (Instant)'}`);

        // Re-render if macro swings are currently visible
        if (renderStates.macroSwings) {
            console.log('Re-rendering macro swings with new render mode...');
            renderAlgorithms();
        }
    });

    console.log('✅ Render mode toggle initialized');
}

/**
 * Initialize Phase Analyzer Config Toolbar
 */
function initializePhaseConfigToolbar() {
    // Load saved config first
    loadPhaseConfigFromStorage();

    const toolbar = document.getElementById('phaseConfigToolbar');
    const toggleBtn = document.getElementById('phaseConfigToggle'); // Header toggle button
    const closeBtn = document.getElementById('closePhaseConfig'); // Close button in toolbar
    const content = document.getElementById('configToolbarContent');
    const applyBtn = document.getElementById('applyConfigBtn');
    const resetBtn = document.getElementById('resetConfigBtn');

    if (!toolbar) {
        console.warn('Phase config toolbar not found');
        return;
    }

    // Populate inputs with current config values
    populatePhaseConfigInputs();

    // Toggle button in header - show/hide toolbar
    if (toggleBtn) {
        toggleBtn.addEventListener('click', () => {
            const isVisible = toolbar.style.display !== 'none';
            toolbar.style.display = isVisible ? 'none' : 'block';
            console.log('Phase config toolbar:', isVisible ? 'hidden' : 'visible');
        });
    }

    // Close button in toolbar header
    if (closeBtn) {
        closeBtn.addEventListener('click', () => {
            toolbar.style.display = 'none';
        });
    }

    // Apply button - update config and refresh chart
    if (applyBtn) {
        applyBtn.addEventListener('click', async () => {
            readPhaseConfigFromInputs();
            savePhaseConfigToStorage();
            console.log('⚙️ Phase config updated:', phaseAnalyzerConfig);

            // Reset orchestrator and refresh data
            if (typeof window.resetUniversalStructureOrchestrator === 'function') {
                window.resetUniversalStructureOrchestrator();
            }

            // Re-fetch data with new config
            await refreshChartWithNewConfig();
        });
    }

    // Reset button - restore defaults
    if (resetBtn) {
        resetBtn.addEventListener('click', () => {
            phaseAnalyzerConfig = {
                lookback_window: 15,
                swing_lookback_window: 20,
                min_events_for_primary: 3,
                uptrend_bos_ratio: 0.55,
                downtrend_bos_ratio: 0.55,
                ranging_choch_threshold: 0.45,
                pre_trend_bos_count: 3,
                pre_trend_min_ratio: 0.50,
                strong_impulse_threshold: 2.5,
                swing_uptrend_ratio: 0.60,
                swing_downtrend_ratio: 0.60,
                confidence_threshold: 0.55,
                use_volume_confirmation: true,
                use_momentum_confirmation: true,
                volume_spike_threshold: 2.0,
                enable_immediate_volume_trigger: false,
                // Recency weighting for faster transitions
                use_recency_weighting: true,
                recency_weight_factor: 2.0,
                recency_half_window: 3,
                // Fast exit from ranging
                fast_transition_from_ranging: true,
                ranging_exit_window: 4,
                ranging_exit_bos_threshold: 2,
                // NEUTRAL as transition state
                use_neutral_transition: true,
                neutral_decision_events: 3,
                neutral_confirmation_bos: 2,
                neutral_to_range_choch: 2,
                range_breakout_to_neutral: true,
                // NEUTRAL max duration (temporary state)
                neutral_max_events: 5,
                neutral_force_trend_bias: true,
                // Timeframe scaling
                use_timeframe_scaling: true,
                tf_scale_base: "1d"
            };
            populatePhaseConfigInputs();
            savePhaseConfigToStorage();
            console.log('🔄 Phase config reset to defaults');
        });
    }

    // Start hidden by default
    toolbar.style.display = 'none';

    // Initialize preset buttons
    initializePresetButtons();

    console.log('✅ Phase config toolbar initialized');
}

/**
 * Preset configurations for phase analyzer
 */
const PHASE_PRESETS = {
    conservative: {
        name: 'Conservative',
        description: 'Fewer signals, higher confidence required',
        config: {
            lookback_window: 20,
            swing_lookback_window: 30,
            min_events_for_primary: 4,
            uptrend_bos_ratio: 0.65,
            downtrend_bos_ratio: 0.65,
            confidence_threshold: 0.70,
            use_volume_confirmation: true,
            use_momentum_confirmation: true,
            ranging_choch_threshold: 0.50,
            pre_trend_bos_count: 4,
            swing_uptrend_ratio: 0.65,
            swing_downtrend_ratio: 0.65
        }
    },
    balanced: {
        name: 'Balanced',
        description: 'Balanced detection with moderate sensitivity',
        config: {
            lookback_window: 15,
            swing_lookback_window: 20,
            min_events_for_primary: 3,
            uptrend_bos_ratio: 0.55,
            downtrend_bos_ratio: 0.55,
            confidence_threshold: 0.55,
            use_volume_confirmation: true,
            use_momentum_confirmation: true,
            ranging_choch_threshold: 0.45,
            pre_trend_bos_count: 3,
            swing_uptrend_ratio: 0.60,
            swing_downtrend_ratio: 0.60
        }
    },
    aggressive: {
        name: 'Aggressive',
        description: 'More signals, faster phase detection',
        config: {
            lookback_window: 10,
            swing_lookback_window: 15,
            min_events_for_primary: 2,
            uptrend_bos_ratio: 0.45,
            downtrend_bos_ratio: 0.45,
            confidence_threshold: 0.40,
            use_volume_confirmation: false,
            use_momentum_confirmation: true,
            ranging_choch_threshold: 0.35,
            pre_trend_bos_count: 2,
            swing_uptrend_ratio: 0.50,
            swing_downtrend_ratio: 0.50
        }
    }
};

/**
 * Initialize preset buttons
 */
function initializePresetButtons() {
    const presetBtns = document.querySelectorAll('.preset-btn');
    const descriptionEl = document.getElementById('presetDescription');

    if (!presetBtns.length) return;

    presetBtns.forEach(btn => {
        btn.addEventListener('click', () => {
            const preset = btn.dataset.preset;
            if (!preset || !PHASE_PRESETS[preset]) return;

            // Update active state
            presetBtns.forEach(b => b.classList.remove('active'));
            btn.classList.add('active');

            // Update description
            if (descriptionEl) {
                descriptionEl.textContent = PHASE_PRESETS[preset].description;
            }

            // Apply preset config
            applyPreset(preset);

            console.log(`📊 Applied ${PHASE_PRESETS[preset].name} preset`);
        });
    });
}

/**
 * Apply a preset configuration
 */
function applyPreset(presetName) {
    const preset = PHASE_PRESETS[presetName];
    if (!preset) return;

    // Merge preset config with current config
    Object.assign(phaseAnalyzerConfig, preset.config);

    // Update form inputs
    populatePhaseConfigInputs();

    // Save to storage
    localStorage.setItem('tradingbuddy_phase_preset', presetName);
}

/**
 * Populate phase config inputs with current config values
 */
function populatePhaseConfigInputs() {
    const setVal = (id, val) => {
        const el = document.getElementById(id);
        if (el) {
            if (el.type === 'checkbox') {
                el.checked = val;
            } else {
                el.value = val;
            }
        }
    };

    setVal('cfg_lookback_window', phaseAnalyzerConfig.lookback_window);
    setVal('cfg_swing_lookback_window', phaseAnalyzerConfig.swing_lookback_window);
    setVal('cfg_min_events_for_primary', phaseAnalyzerConfig.min_events_for_primary);
    setVal('cfg_uptrend_bos_ratio', phaseAnalyzerConfig.uptrend_bos_ratio);
    setVal('cfg_downtrend_bos_ratio', phaseAnalyzerConfig.downtrend_bos_ratio);
    setVal('cfg_ranging_choch_threshold', phaseAnalyzerConfig.ranging_choch_threshold);
    setVal('cfg_pre_trend_bos_count', phaseAnalyzerConfig.pre_trend_bos_count);
    setVal('cfg_pre_trend_min_ratio', phaseAnalyzerConfig.pre_trend_min_ratio);
    setVal('cfg_strong_impulse_threshold', phaseAnalyzerConfig.strong_impulse_threshold);
    setVal('cfg_swing_uptrend_ratio', phaseAnalyzerConfig.swing_uptrend_ratio);
    setVal('cfg_swing_downtrend_ratio', phaseAnalyzerConfig.swing_downtrend_ratio);
    setVal('cfg_confidence_threshold', phaseAnalyzerConfig.confidence_threshold);
    setVal('cfg_use_volume_confirmation', phaseAnalyzerConfig.use_volume_confirmation);
    setVal('cfg_use_momentum_confirmation', phaseAnalyzerConfig.use_momentum_confirmation);
    setVal('cfg_volume_spike_threshold', phaseAnalyzerConfig.volume_spike_threshold);
    setVal('cfg_enable_immediate_volume_trigger', phaseAnalyzerConfig.enable_immediate_volume_trigger);
    // Recency and fast exit settings
    setVal('cfg_use_recency_weighting', phaseAnalyzerConfig.use_recency_weighting);
    setVal('cfg_recency_weight_factor', phaseAnalyzerConfig.recency_weight_factor);
    setVal('cfg_recency_half_window', phaseAnalyzerConfig.recency_half_window);
    setVal('cfg_fast_transition_from_ranging', phaseAnalyzerConfig.fast_transition_from_ranging);
    setVal('cfg_ranging_exit_window', phaseAnalyzerConfig.ranging_exit_window);
    setVal('cfg_ranging_exit_bos_threshold', phaseAnalyzerConfig.ranging_exit_bos_threshold);
    // Neutral transition settings
    setVal('cfg_use_neutral_transition', phaseAnalyzerConfig.use_neutral_transition);
    setVal('cfg_neutral_decision_events', phaseAnalyzerConfig.neutral_decision_events);
    setVal('cfg_neutral_confirmation_bos', phaseAnalyzerConfig.neutral_confirmation_bos);
    setVal('cfg_neutral_to_range_choch', phaseAnalyzerConfig.neutral_to_range_choch);
    setVal('cfg_range_breakout_to_neutral', phaseAnalyzerConfig.range_breakout_to_neutral);
}

/**
 * Read phase config values from inputs
 */
function readPhaseConfigFromInputs() {
    const getVal = (id, isFloat = false, isCheck = false) => {
        const el = document.getElementById(id);
        if (!el) return null;
        if (isCheck) return el.checked;
        return isFloat ? parseFloat(el.value) : parseInt(el.value);
    };

    phaseAnalyzerConfig.lookback_window = getVal('cfg_lookback_window') || 15;
    phaseAnalyzerConfig.swing_lookback_window = getVal('cfg_swing_lookback_window') || 20;
    phaseAnalyzerConfig.min_events_for_primary = getVal('cfg_min_events_for_primary') || 3;
    phaseAnalyzerConfig.uptrend_bos_ratio = getVal('cfg_uptrend_bos_ratio', true) || 0.55;
    phaseAnalyzerConfig.downtrend_bos_ratio = getVal('cfg_downtrend_bos_ratio', true) || 0.55;
    phaseAnalyzerConfig.ranging_choch_threshold = getVal('cfg_ranging_choch_threshold', true) || 0.45;
    phaseAnalyzerConfig.pre_trend_bos_count = getVal('cfg_pre_trend_bos_count') || 3;
    phaseAnalyzerConfig.pre_trend_min_ratio = getVal('cfg_pre_trend_min_ratio', true) || 0.50;
    phaseAnalyzerConfig.strong_impulse_threshold = getVal('cfg_strong_impulse_threshold', true) || 2.5;
    phaseAnalyzerConfig.swing_uptrend_ratio = getVal('cfg_swing_uptrend_ratio', true) || 0.60;
    phaseAnalyzerConfig.swing_downtrend_ratio = getVal('cfg_swing_downtrend_ratio', true) || 0.60;
    phaseAnalyzerConfig.confidence_threshold = getVal('cfg_confidence_threshold', true) || 0.55;
    phaseAnalyzerConfig.use_volume_confirmation = getVal('cfg_use_volume_confirmation', false, true);
    phaseAnalyzerConfig.use_momentum_confirmation = getVal('cfg_use_momentum_confirmation', false, true);
    phaseAnalyzerConfig.volume_spike_threshold = getVal('cfg_volume_spike_threshold', true) || 2.0;
    phaseAnalyzerConfig.enable_immediate_volume_trigger = getVal('cfg_enable_immediate_volume_trigger', false, true);
    // Recency and fast exit settings
    phaseAnalyzerConfig.use_recency_weighting = getVal('cfg_use_recency_weighting', false, true);
    phaseAnalyzerConfig.recency_weight_factor = getVal('cfg_recency_weight_factor', true) || 2.0;
    phaseAnalyzerConfig.recency_half_window = getVal('cfg_recency_half_window') || 3;
    phaseAnalyzerConfig.fast_transition_from_ranging = getVal('cfg_fast_transition_from_ranging', false, true);
    phaseAnalyzerConfig.ranging_exit_window = getVal('cfg_ranging_exit_window') || 4;
    phaseAnalyzerConfig.ranging_exit_bos_threshold = getVal('cfg_ranging_exit_bos_threshold') || 2;
    // Neutral transition settings
    phaseAnalyzerConfig.use_neutral_transition = getVal('cfg_use_neutral_transition', false, true);
    phaseAnalyzerConfig.neutral_decision_events = getVal('cfg_neutral_decision_events') || 3;
    phaseAnalyzerConfig.neutral_confirmation_bos = getVal('cfg_neutral_confirmation_bos') || 2;
    phaseAnalyzerConfig.neutral_to_range_choch = getVal('cfg_neutral_to_range_choch') || 2;
    phaseAnalyzerConfig.range_breakout_to_neutral = getVal('cfg_range_breakout_to_neutral', false, true);
}

/**
 * Refresh chart with new phase config
 */
async function refreshChartWithNewConfig() {
    console.log('🔄 Refreshing chart with new phase config...');

    // Clear any existing cached data so we get fresh results
    if (typeof pipelineCache !== 'undefined' && pipelineCache.clear) {
        pipelineCache.clear();
    }

    // Get visible range from current x-axis domain
    let visibleStart = null;
    let visibleEnd = null;
    if (xScale && xScale.domain) {
        const domain = xScale.domain();
        if (domain && domain.length === 2) {
            visibleStart = domain[0] instanceof Date ? domain[0].getTime() : domain[0];
            visibleEnd = domain[1] instanceof Date ? domain[1].getTime() : domain[1];
        }
    }

    // Re-run the universal structure pipeline with new config
    if (typeof runUniversalStructurePipeline === 'function') {
        try {
            console.log('⚙️ Running pipeline with config:', phaseAnalyzerConfig);
            const result = await runUniversalStructurePipeline({
                symbol: currentSymbol,
                current_timeframe: currentTimeframe,
                periods: UMA_LOOKBACK_PERIODS,
                phase_config: phaseAnalyzerConfig,
                visible_start_timestamp: visibleStart,
                visible_end_timestamp: visibleEnd
            });

            // Store pipeline data globally
            universalStructureData = result;
            window.universalStructureData = result;

            // Clear and re-render structure layer
            if (g) {
                g.selectAll('.persistent-structure-layer').remove();
            }

            // Create the persistent structure layer
            let structureLayer = g.insert('g', ':first-child')
                .attr('class', 'persistent-structure-layer')
                .attr('clip-path', 'url(#chart-clip)');

            // Set context for StructureOrchestrator with refreshed data
            if (typeof StructureOrchestrator !== 'undefined') {
                StructureOrchestrator.setContext(result, chartData, structureLayer, xScale, yScale, {
                    selectedTimeframe: currentTimeframe
                });
                console.log('✅ StructureOrchestrator context set after config refresh');
            }

            // Get drawing config
            const drawConfig = typeof window.getStructureDrawConfig === 'function' ? window.getStructureDrawConfig() : {};

            // Render using renderUniversalStructureClient (correct height calculation)
            if (typeof renderUniversalStructureClient === 'function') {
                renderUniversalStructureClient(result, chartData, structureLayer, xScale, yScale, {
                    showSwings: drawConfig.swings || false,
                    showEvents: drawConfig.events !== undefined ? drawConfig.events : true,
                    showPhases: drawConfig.phases !== undefined ? drawConfig.phases : true,
                    showHTFSwings: drawConfig.htfSwings || false,
                    showKeyLevels: drawConfig.keyLevels || false,
                    selectedTimeframe: currentTimeframe,
                    clearExisting: true
                });
            }

            // Also re-render the chart
            renderChart();

            console.log('✅ Chart refreshed with new phase config');
        } catch (error) {
            console.error('❌ Failed to refresh chart:', error);
        }
    } else {
        // Fallback: just re-render the chart
        renderChart();
    }
}

// Expose phase config globally for other modules
if (typeof window !== 'undefined') {
    window.phaseAnalyzerConfig = phaseAnalyzerConfig;
    window.getPhaseAnalyzerConfig = () => phaseAnalyzerConfig;
    window.refreshChartWithNewConfig = refreshChartWithNewConfig;
}

// Profile Dropdown Toggle for Chart
function initializeProfileDropdown() {
    const profileToggleChart = document.getElementById('profileToggleChart');
    const profileDropdownChart = document.getElementById('profileDropdownChart');
    const profileDropdownContainer = profileToggleChart ? profileToggleChart.closest('.profile-dropdown') : null;

    if (profileToggleChart && profileDropdownChart) {
        profileToggleChart.addEventListener('click', function (e) {
            e.stopPropagation();
            if (profileDropdownContainer) {
                profileDropdownContainer.classList.toggle('active');
            }
        });

        // Close dropdown when clicking outside
        document.addEventListener('click', function (event) {
            if (profileDropdownContainer && !profileDropdownContainer.contains(event.target)) {
                profileDropdownContainer.classList.remove('active');
            }
        });
    }
}

/**
 * Initialize Market Analysis Summary
 * Loads sample data for the market analysis summary dashboard
 */
let marketAnalysisInitAttempts = 0;
const MAX_INIT_ATTEMPTS = 50; // 5 seconds max wait

function initializeMarketAnalysis() {
    marketAnalysisInitAttempts++;

    // Check if summary container exists
    const container = document.getElementById('marketAnalysisSummaryContainer');
    if (!container) {
        if (marketAnalysisInitAttempts < MAX_INIT_ATTEMPTS) {
            console.log(`Market analysis summary container not found yet (attempt ${marketAnalysisInitAttempts}), retrying...`);
            setTimeout(initializeMarketAnalysis, 100);
        } else {
            console.error('Market analysis summary container not found after maximum attempts');
        }
        return;
    }

    // Check if marketAnalysisSummary API is available
    if (window.marketAnalysisSummary && typeof window.marketAnalysisSummary.loadFragment === 'function') {
        console.log('Loading Market Analysis Summary fragment...');

        // Load the fragment
        window.marketAnalysisSummary.loadFragment().then(() => {
            console.log('✓ Market Analysis Summary fragment loaded');

            // If universal structure data is available, update the summary
            if (universalStructureData && universalStructureData.market_structure) {
                console.log('Updating Market Analysis Summary with real data...');
                updateMarketAnalysisSummaryWithRealData(universalStructureData);
                console.log('✓ Market Analysis Summary updated with real data');
            } else {
                console.log('Waiting for universal structure data to load...');
            }
        }).catch(err => {
            console.error('✗ Failed to load Market Analysis Summary fragment:', err);
        });
    } else {
        // marketAnalysisSummary not loaded yet, wait for it
        if (marketAnalysisInitAttempts < MAX_INIT_ATTEMPTS) {
            console.log(`Waiting for market-analysis-summary.js to load... (attempt ${marketAnalysisInitAttempts})`);
            setTimeout(initializeMarketAnalysis, 100);
        } else {
            console.error('market-analysis-summary.js failed to load after maximum attempts');
        }
    }
}

/**
 * Fetch and update market structure analysis
 * @param {string} symbol - Trading symbol (e.g., 'BTCUSDT')
 * @param {string} timeframe - Timeframe (e.g., '1h', '4h', '1d')
 */
async function fetchMarketStructureAnalysis(symbol, timeframe) {
    try {
        // Show loading state
        if (window.marketAnalysis && window.marketAnalysis.showLoading) {
            window.marketAnalysis.showLoading();
        }

        // Fetch market structure data from backend
        const response = await fetch(`${BACKEND_API_BASE}/api/market-structure/analyze?symbol=${encodeURIComponent(symbol)}&timeframe=${encodeURIComponent(timeframe)}`);

        if (!response.ok) {
            throw new Error(`HTTP error! status: ${response.status}`);
        }

        const data = await response.json();

        // Update the market analysis panel
        if (window.marketAnalysis && window.marketAnalysis.updateAnalysis) {
            window.marketAnalysis.updateAnalysis(data);
            console.log('Market structure analysis updated:', symbol, timeframe);
        }

        return data;
    } catch (error) {
        console.error('Error fetching market structure analysis:', error);

        // Hide loading on error
        if (window.marketAnalysis && window.marketAnalysis.hideLoading) {
            window.marketAnalysis.hideLoading();
        }

        throw error;
    }
}

/**
 * Convert proximity tracking alerts to Market Narrator warnings format
 * This allows the Price Proximity Tracker to integrate with the MARKET WARNINGS section
 */
function convertProximityAlertsToWarnings(proximityTracking) {
    if (!proximityTracking || !proximityTracking.alerts) {
        return [];
    }

    const priorityToSeverity = {
        'critical': 'critical',
        'high': 'high',
        'medium': 'medium',
        'low': 'medium',
        'info': 'low'
    };

    const structureTypeIcons = {
        'swing_high': '📈',
        'swing_low': '📉',
        'protected_swing': '🛡️',
        'external_swing': '🔶',
        'event_bos': '💥',
        'event_choch': '🔄',
        'key_level': '📍',
        'support': '🟢',
        'resistance': '🔴',
        'supply_zone': '🟥',
        'demand_zone': '🟩'
    };

    return proximityTracking.alerts.map((alert, idx) => {
        const icon = structureTypeIcons[alert.structure_type] || '⚠️';
        const distanceClass = alert.distance_pct < 0.5 ? 'CRITICAL' :
            alert.distance_pct < 1.0 ? 'CLOSE' :
                alert.distance_pct < 2.0 ? 'NEAR' : 'APPROACHING';

        // Format the title with structure info
        const structureLabel = alert.structure_label || alert.structure_type.replace(/_/g, ' ').toUpperCase();

        // Determine direction
        const isAbove = alert.structure_price > proximityTracking.stats?.current_price;
        const direction = isAbove ? 'above' : 'below';

        return {
            id: `proximity_${alert.id || idx}`,
            warning_type: 'proximity_alert',
            severity: priorityToSeverity[alert.priority] || 'medium',
            priority_score: alert.priority === 'critical' ? 100 :
                alert.priority === 'high' ? 80 :
                    alert.priority === 'medium' ? 60 : 40,
            title: `${icon} ${distanceClass}: ${structureLabel}`,
            description: alert.message,
            price_level: alert.structure_price,
            distance_pct: alert.distance_pct,
            direction: direction,
            timeframe: alert.structure_timeframe,
            action_suggested: alert.action,
            implication: alert.implications && alert.implications.length > 0 ?
                alert.implications.join(' ') :
                `Price is ${alert.distance_pct.toFixed(2)}% ${direction} from ${structureLabel}`,
            recency_score: 1.0, // Always current since these are real-time
            is_current: true,
            source: 'proximity_tracker',
            structure_type: alert.structure_type,
            structure_info: {
                label: alert.structure_label,
                price: alert.structure_price,
                timeframe: alert.structure_timeframe,
                type: alert.structure_type
            }
        };
    });
}

/**
 * Update market analysis summary with real data from universal structure pipeline
 */
function updateMarketAnalysisSummaryWithRealData(pipelineData) {
    if (!pipelineData) {
        console.warn('No pipeline data available');
        return;
    }

    // Check if market_structure exists
    if (!pipelineData.market_structure) {
        console.warn('No market_structure in pipeline response - backend may need restart');

        // Try using market_analysis summary if available
        if (pipelineData.market_analysis && pipelineData.market_analysis.summary) {
            console.log('Using market_analysis summary as fallback');
            const data = {
                summary: pipelineData.market_analysis.summary,
                context: {
                    current_phase: 'unknown',
                    current_direction: 'neutral',
                    phase_confidence: 0,
                    timeframe: currentTimeframe || '1h',
                    current_price: 0
                },
                structure: {
                    recent_pattern: null
                }
            };

            if (window.marketAnalysisSummary && typeof window.marketAnalysisSummary.updateAnalysis === 'function') {
                window.marketAnalysisSummary.updateAnalysis(data);
            }
        }
        return;
    }

    const marketStructure = pipelineData.market_structure;
    const summary = pipelineData.market_analysis ? pipelineData.market_analysis.summary : '';

    // Ensure context exists
    if (!marketStructure.context) {
        console.warn('No context in market structure data');
        return;
    }

    // Get all levels for the current timeframe
    const currentTf = currentTimeframe || '1h';
    const allLevels = pipelineData.key_levels_by_timeframe && pipelineData.key_levels_by_timeframe[currentTf]
        ? pipelineData.key_levels_by_timeframe[currentTf]
        : [];

    // Get recent pattern from swings
    let recentPattern = '--';
    if (pipelineData.swings && pipelineData.swings[currentTf]) {
        const recentSwings = pipelineData.swings[currentTf].slice(-6);
        if (recentSwings.length > 0) {
            recentPattern = recentSwings.map(s => s.structure).filter(s => s).join('→');
        }
    }

    // Format data for the analysis summary component
    const data = {
        summary: summary,
        context: marketStructure.context,
        structure: {
            recent_pattern: recentPattern,
            all_levels: allLevels
        }
    };

    // Update the UI
    if (window.marketAnalysisSummary && typeof window.marketAnalysisSummary.updateAnalysis === 'function') {
        window.marketAnalysisSummary.updateAnalysis(data);
        console.log('✓ Market Analysis Summary updated with real data');
    } else {
        console.warn('marketAnalysisSummary.updateAnalysis not available yet');
    }
}

/**
 * Update market analysis summary with sample/test data
 * Useful for testing the UI without backend
 */
function updateMarketAnalysisSummaryWithSampleData() {
    const sampleData = {
        summary: "Market is in uptrend, showing bullish bias, with recent BOS, at $95,234.50",
        context: {
            current_price: 95234.50,
            current_timestamp: Date.now(),
            timeframe: "1h",
            current_phase: "uptrend",
            current_direction: "bullish",
            phase_confidence: 0.85,
            last_swing: {
                id: "swing_1h_12345",
                type: "high",
                price: 96000.00,
                timestamp: Date.now() - 3600000,
                structure: "HH",
                swing_class: "external",
                timeframe: "1h",
                confirmed: true
            },
            last_event: {
                id: "event_1h_67890",
                type: "BOS",
                direction: "bullish",
                timestamp: Date.now() - 7200000,
                timeframe: "1h",
                trigger_price: 94500.00,
                broken_level: 94000.00
            },
            nearest_support: {
                id: "level_support_1",
                price: 93500.00,
                levelType: "support",
                timeframe: "1h",
                strength: 0.9,
                touches: 3,
                source: "ltf_1h",
                is_htf: false,
                is_ltf: true,
                broken: false,
                flipped: false
            },
            nearest_resistance: {
                id: "level_resistance_1",
                price: 97000.00,
                levelType: "resistance",
                timeframe: "1h",
                strength: 0.85,
                touches: 2,
                source: "ltf_1h",
                is_htf: false,
                is_ltf: true,
                broken: false,
                flipped: false
            },
            htf_phase: "uptrend",
            htf_direction: "bullish",
            htf_timeframe: "1d",
            recent_highs: [
                { structure: "HH", price: 96000.00, timestamp: Date.now() - 3600000 },
                { structure: "HH", price: 95500.00, timestamp: Date.now() - 7200000 },
                { structure: "HL", price: 95000.00, timestamp: Date.now() - 10800000 }
            ],
            recent_lows: [
                { structure: "HL", price: 93500.00, timestamp: Date.now() - 5400000 },
                { structure: "HL", price: 93000.00, timestamp: Date.now() - 9000000 },
                { structure: "HL", price: 92500.00, timestamp: Date.now() - 12600000 }
            ]
        },
        structure: {
            recent_pattern: "HH→HL→HH→HL→HH"
        }
    };

    if (window.marketAnalysisSummary && window.marketAnalysisSummary.updateAnalysis) {
        window.marketAnalysisSummary.updateAnalysis(sampleData);
        console.log('Market analysis summary updated with sample data');
    } else {
        console.warn('window.marketAnalysisSummary not available. Is market-analysis-summary.js loaded?');
    }
}

/**
 * Test market analysis summary display
 * Loads the summary with sample data for testing
 */
function testMarketAnalysisSummary() {
    console.log('Testing market analysis summary...');

    // First, ensure it's loaded
    if (!window.marketAnalysisSummary) {
        console.error('window.marketAnalysisSummary not available. Is market-analysis-summary.js loaded?');
        return;
    }

    // Load sample data
    updateMarketAnalysisSummaryWithSampleData();

    console.log('✓ Market analysis summary should now be visible with sample data');
}

/**
 * Render a structure pattern line chart in an SVG element
 * @param {string} svgId - ID of the SVG element
 * @param {string} pattern - Pattern string like "HH→HL→HH→HL"
 * @param {string} direction - Overall direction (bullish/bearish/neutral)
 */
function renderPatternLineChart(svgId, pattern, direction) {
    const svg = document.getElementById(svgId);
    if (!svg || !pattern || pattern === '--') return;

    // Parse the pattern
    const points = pattern.split('→').map(p => p.trim());
    if (points.length < 2) return;

    // Map pattern labels to y-values (HH=high, HL=mid-high, LH=mid-low, LL=low)
    const valueMap = {
        'HH': 10, 'H': 10,
        'HL': 30,
        'LH': 35,
        'LL': 55, 'L': 55
    };

    // Generate coordinates
    const width = 200;
    const height = 60;
    const padding = 10;
    const stepX = (width - padding * 2) / (points.length - 1);

    const coords = points.map((label, i) => {
        const cleanLabel = label.replace(/[^A-Za-z]/g, '').toUpperCase();
        return {
            x: padding + i * stepX,
            y: valueMap[cleanLabel] ?? 30,
            label: cleanLabel,
            isHigh: cleanLabel.includes('H') && !cleanLabel.includes('L'),
            isLow: cleanLabel.includes('L') && cleanLabel !== 'HL'
        };
    });

    // Determine colors based on direction
    const colors = {
        bullish: { line: '#22c55e', area: 'rgba(34, 197, 94, 0.2)', pointHigh: '#16a34a', pointLow: '#86efac' },
        bearish: { line: '#ef4444', area: 'rgba(239, 68, 68, 0.2)', pointHigh: '#fca5a5', pointLow: '#dc2626' },
        neutral: { line: '#64748b', area: 'rgba(100, 116, 139, 0.2)', pointHigh: '#94a3b8', pointLow: '#475569' }
    };
    const color = colors[direction] || colors.neutral;

    // Build line path
    let linePath = `M ${coords[0].x} ${coords[0].y}`;
    for (let i = 1; i < coords.length; i++) {
        linePath += ` L ${coords[i].x} ${coords[i].y}`;
    }

    // Build area path (fill under line)
    let areaPath = linePath + ` L ${coords[coords.length - 1].x} ${height} L ${coords[0].x} ${height} Z`;

    // Update gradients based on direction
    const lineGradient = svg.querySelector(`#${svgId.replace('Chart', 'LineGradient')}`);
    const areaGradient = svg.querySelector(`#${svgId.replace('Chart', 'AreaGradient')}`);

    if (lineGradient) {
        lineGradient.innerHTML = `
            <stop offset="0%" stop-color="${color.line}" />
            <stop offset="50%" stop-color="${direction === 'bullish' ? '#4ade80' : direction === 'bearish' ? '#f87171' : '#94a3b8'}" />
            <stop offset="100%" stop-color="${color.line}" />
        `;
    }

    if (areaGradient) {
        areaGradient.innerHTML = `
            <stop offset="0%" stop-color="${color.area}" />
            <stop offset="100%" stop-color="transparent" />
        `;
    }

    // Update paths
    const linePathEl = svg.querySelector('.line-path');
    const areaPathEl = svg.querySelector('.area-fill');

    if (linePathEl) {
        linePathEl.setAttribute('d', linePath);
        linePathEl.style.stroke = color.line;
        // Calculate path length for animation
        const pathLength = linePathEl.getTotalLength ? linePathEl.getTotalLength() : 500;
        linePathEl.style.strokeDasharray = pathLength;
        linePathEl.style.strokeDashoffset = pathLength;
        // Reset and trigger animation
        linePathEl.classList.remove('animated');
        linePathEl.style.animation = 'none';
        linePathEl.offsetHeight; // Trigger reflow
        linePathEl.style.animation = `lineDrawAnimation 1.5s ease-out forwards, lineGlow 2s ease-in-out infinite 1.5s`;
        linePathEl.classList.add('animated');
    }

    if (areaPathEl) {
        areaPathEl.setAttribute('d', areaPath);
        areaPathEl.style.fill = color.area;
        // Reset area animation
        areaPathEl.style.animation = 'none';
        areaPathEl.offsetHeight;
        areaPathEl.style.animation = 'areaFadeIn 1s ease-out 0.3s forwards';
    }

    // Add swing point markers
    const pointsGroup = svg.querySelector('.swing-points');
    if (pointsGroup) {
        pointsGroup.innerHTML = coords.map((coord, i) => {
            const pointColor = coord.isHigh ? color.pointHigh : color.pointLow;
            return `
                <circle 
                    cx="${coord.x}" 
                    cy="${coord.y}" 
                    r="4" 
                    fill="${pointColor}" 
                    stroke="white" 
                    stroke-width="1.5"
                    style="animation: pointPop 0.4s ease-out forwards; animation-delay: ${0.3 + i * 0.15}s; opacity: 0;"
                />
            `;
        }).join('');
    }
}

// Map abbreviated structure labels to full descriptive text
function mapStructureLabel(label) {
    if (!label) return null;
    const key = String(label).replace(/[^A-Za-z]/g, '').toUpperCase();
    switch (key) {
        case 'HL': return 'Higher Low';
        case 'LL': return 'Lower Low';
        case 'LH': return 'Lower High';
        case 'HH': return 'Higher High';
        default: return label;
    }
}

/**
 * Render volume bar chart from volume indicator data
 */
function renderVolumeBarChart(svgId, volumeData, summaryId) {
    const svg = document.getElementById(svgId);
    const summary = document.getElementById(summaryId);

    if (!svg || !volumeData || volumeData.length === 0) {
        if (summary) summary.textContent = 'No volume data';
        return;
    }

    // Use last 20 volume data points from indicator
    const recentVolume = volumeData.slice(-20);
    const volumes = recentVolume.map(v => v.volume || 0);
    const maxVolume = Math.max(...volumes);
    const avgVolume = recentVolume[0]?.averageVolume || (volumes.reduce((sum, v) => sum + v, 0) / volumes.length);

    const width = 200;
    const height = 60;
    const barWidth = width / recentVolume.length;
    const padding = 2;

    // Clear existing bars
    svg.innerHTML = '';

    // Create bars
    recentVolume.forEach((data, i) => {
        const volume = data.volume || 0;
        const barHeight = maxVolume > 0 ? (volume / maxVolume) * (height - 5) : 0;
        const x = i * barWidth;
        const y = height - barHeight;

        // Color based on direction from indicator
        const direction = data.direction || 'neutral';
        let color;
        if (direction === 'increasing') {
            color = '#22c55e'; // Green for increasing
        } else if (direction === 'decreasing') {
            color = '#ef4444'; // Red for decreasing
        } else {
            color = '#64748b'; // Gray for neutral
        }

        const opacity = volume > avgVolume ? 1 : 0.5;

        const rect = document.createElementNS('http://www.w3.org/2000/svg', 'rect');
        rect.setAttribute('class', 'volume-bar');
        rect.setAttribute('x', x + padding / 2);
        rect.setAttribute('y', y);
        rect.setAttribute('width', barWidth - padding);
        rect.setAttribute('height', barHeight);
        rect.setAttribute('fill', color);
        rect.setAttribute('opacity', opacity);
        rect.style.animationDelay = `${i * 0.02}s`;

        svg.appendChild(rect);
    });

    // Update summary
    if (summary) {
        const lastVolume = recentVolume[recentVolume.length - 1]?.volume || 0;
        const volumeRatio = recentVolume[recentVolume.length - 1]?.volumeRatio || 0;
        summary.textContent = `Current: ${formatVolume(lastVolume)} (${volumeRatio.toFixed(2)}x avg)`;
    }
}

/**
 * Render volatility (ATR) bar chart from volatility indicator data
 */
function renderVolatilityBarChart(svgId, volatilityData, summaryId) {
    const svg = document.getElementById(svgId);
    const summary = document.getElementById(summaryId);

    if (!svg || !volatilityData || volatilityData.length === 0) {
        if (summary) summary.textContent = 'No volatility data';
        return;
    }

    // Use last 20 volatility data points from indicator
    const recentVolatility = volatilityData.slice(-20);
    const volRatios = recentVolatility.map(v => v.volRatio || 0);
    const maxRatio = Math.max(...volRatios, 2.0); // At least 2.0 for scaling

    const width = 200;
    const height = 60;
    const barWidth = width / recentVolatility.length;
    const padding = 2;

    // Clear existing bars
    svg.innerHTML = '';

    // Create bars
    recentVolatility.forEach((data, i) => {
        const volRatio = data.volRatio || 0;
        const barHeight = (volRatio / maxRatio) * (height - 5);
        const x = i * barWidth;
        const y = height - barHeight;

        // Color based on volatility regime from indicator
        const regime = data.volRegime || 'NORMAL_VOL';
        let color;
        if (regime === 'HIGH_VOL') {
            color = '#dc2626'; // High volatility - red
        } else if (regime === 'LOW_VOL') {
            color = '#64748b'; // Low volatility - gray
        } else {
            // Normal - color by ratio
            if (volRatio > 1.5) color = '#f97316'; // Elevated - orange
            else if (volRatio > 1.2) color = '#eab308'; // Above normal - yellow
            else if (volRatio > 0.8) color = '#3b82f6'; // Normal - blue
            else color = '#64748b'; // Low - gray
        }

        const rect = document.createElementNS('http://www.w3.org/2000/svg', 'rect');
        rect.setAttribute('class', 'volatility-bar');
        rect.setAttribute('x', x + padding / 2);
        rect.setAttribute('y', y);
        rect.setAttribute('width', barWidth - padding);
        rect.setAttribute('height', barHeight);
        rect.setAttribute('fill', color);
        rect.style.animationDelay = `${i * 0.02}s`;

        svg.appendChild(rect);
    });

    // Update summary
    if (summary) {
        const lastData = recentVolatility[recentVolatility.length - 1];
        const volRatio = lastData?.volRatio || 0;
        const regime = lastData?.volRegime || 'NORMAL_VOL';

        let volatilityLabel = 'Normal';
        if (regime === 'HIGH_VOL') volatilityLabel = 'High';
        else if (regime === 'LOW_VOL') volatilityLabel = 'Low';

        summary.textContent = `${volatilityLabel} (${volRatio.toFixed(2)}x avg)`;
    }
}

/**
 * Format volume for display
 */
function formatVolume(volume) {
    if (volume >= 1e9) return `${(volume / 1e9).toFixed(2)}B`;
    if (volume >= 1e6) return `${(volume / 1e6).toFixed(2)}M`;
    if (volume >= 1e3) return `${(volume / 1e3).toFixed(2)}K`;
    return volume.toFixed(0);
}

/**
 * Update HTF badge labels and active states
 */
function updateHTFBadges() {
    const htfOptions = getHTFOptions(currentTimeframe);
    const badges = document.querySelectorAll('.htf-toggle');

    badges.forEach((badge, index) => {
        badge.textContent = htfOptions[index];
        badge.classList.toggle('active', index === selectedHtfIndex);
    });
}

/**
 * Load HTF panel data for the selected HTF
 * NOTE: /api/indicators/fast-structure-pipeline endpoint not yet implemented
 */
async function loadHTFPanelData() {
    // Endpoint not yet implemented - skip silently
    console.debug('[loadHTFPanelData] Endpoint not implemented, skipping...');
    return;
}

/**
 * Update only the HTF panel with new data
 */
function updateHTFPanelOnly(htfData, timeframe) {
    // Update HTF phase card
    const htfPhaseValue = document.getElementById('htfPhaseValue');
    const htfPhaseConf = document.getElementById('htfPhaseConf');
    const htfPhaseBar = document.getElementById('htfPhaseBar');
    if (htfPhaseValue && htfData.phase) {
        htfPhaseValue.textContent = htfData.phase.current || '--';
        const confidence = (htfData.phase.confidence || 0) * 100;
        if (htfPhaseConf) htfPhaseConf.textContent = `${confidence.toFixed(0)}%`;
        if (htfPhaseBar) htfPhaseBar.style.width = `${confidence}%`;
    }

    // Update HTF direction card
    const htfDirectionValue = document.getElementById('htfDirectionValue');
    if (htfDirectionValue && htfData.direction) {
        htfDirectionValue.textContent = htfData.direction.current || '--';
        htfDirectionValue.className = 'direction-badge';
        if (htfData.direction.current === 'bullish') htfDirectionValue.classList.add('bullish');
        else if (htfData.direction.current === 'bearish') htfDirectionValue.classList.add('bearish');
        else htfDirectionValue.classList.add('neutral');
    }

    // Update HTF structure pattern
    const htfPattern = document.getElementById('htfPattern');
    if (htfPattern && htfData.structure) {
        const pattern = htfData.structure.recent_pattern || '--';
        htfPattern.textContent = pattern;
        renderPatternLineChart('htfPatternChart', pattern, htfData.direction?.current || 'neutral');
    }

    // Update HTF last swing
    const htfLastSwing = document.getElementById('htfLastSwing');
    if (htfLastSwing && htfData.swings) {
        htfLastSwing.textContent = htfData.swings.last_swing || '--';
    }

    // Update HTF support/resistance levels
    const htfSupport = document.getElementById('htfSupport');
    const htfResistance = document.getElementById('htfResistance');
    if (htfData.levels) {
        if (htfSupport) {
            htfSupport.textContent = htfData.levels.nearest_support
                ? `$${htfData.levels.nearest_support.price?.toFixed(2)}`
                : '--';
        }
        if (htfResistance) {
            htfResistance.textContent = htfData.levels.nearest_resistance
                ? `$${htfData.levels.nearest_resistance.price?.toFixed(2)}`
                : '--';
        }
    }
}

/**
 * Update quick overview cards with market structure data
 * @param {Object} marketStructure - Market structure analysis from API
 */
function updateQuickOverviewCards(marketStructure, volumeByTF, volatilityByTF) {
    console.log('🔄 updateQuickOverviewCards called');
    console.log('  marketStructure:', marketStructure);
    console.log('  volumeByTF:', volumeByTF);
    console.log('  volatilityByTF:', volatilityByTF);

    if (!marketStructure) {
        console.warn('❌ No market structure data to display');
        return;
    }

    // Update HTF Panel
    console.log('📊 HTF data:', marketStructure.htf);
    console.log('📊 Current TF data:', marketStructure.current_tf);

    if (marketStructure.htf) {
        const htf = marketStructure.htf;
        console.log('  HTF phase:', htf.phase);
        console.log('  HTF direction:', htf.direction);
        console.log('  HTF structure:', htf.structure);

        // Update timeframe badge
        const htfBadge = document.getElementById('htfBadge');
        if (htfBadge && htf.timeframe?.current) {
            htfBadge.textContent = htf.timeframe.current;
        }

        // Update phase card
        const htfPhaseValue = document.getElementById('htfPhaseValue');
        const htfPhaseConf = document.getElementById('htfPhaseConf');
        const htfPhaseBar = document.getElementById('htfPhaseBar');
        if (htfPhaseValue && htf.phase) {
            htfPhaseValue.textContent = htf.phase.current || '--';
            const confidence = (htf.phase.confidence || 0) * 100;
            if (htfPhaseConf) htfPhaseConf.textContent = `${confidence.toFixed(0)}%`;
            if (htfPhaseBar) htfPhaseBar.style.width = `${confidence}%`;
        }

        // Update direction card
        const htfDirectionValue = document.getElementById('htfDirectionValue');
        if (htfDirectionValue && htf.direction) {
            htfDirectionValue.textContent = htf.direction.current || '--';
            htfDirectionValue.className = 'direction-badge';
            if (htf.direction.current === 'bullish') htfDirectionValue.classList.add('bullish');
            else if (htf.direction.current === 'bearish') htfDirectionValue.classList.add('bearish');
            else htfDirectionValue.classList.add('neutral');
        }

        // Update structure pattern card with line chart
        const htfPattern = document.getElementById('htfPattern');
        if (htfPattern && htf.structure) {
            const pattern = htf.structure.recent_pattern || '--';
            htfPattern.textContent = pattern;
            renderPatternLineChart('htfPatternChart', pattern, htf.direction?.current || 'neutral');
        }

        // Update last swing card with enhanced styling
        const htfLastSwing = document.getElementById('htfLastSwing');
        if (htfLastSwing && htf.structure?.last_swing) {
            const swing = htf.structure.last_swing;
            const isHigh = swing.type === 'high' || swing.structure?.includes('H');
            const swingClass = isHigh ? 'high' : 'low';
            htfLastSwing.innerHTML = `
                <span class="swing-type ${swingClass}">${mapStructureLabel(swing.structure) || swing.type?.toUpperCase() || 'N/A'}</span>
                <span class="swing-price">$${swing.price?.toFixed(2) || 'N/A'}</span>
            `;
        }

        // Update last event card with enhanced styling
        const htfLastEvent = document.getElementById('htfLastEvent');
        if (htfLastEvent && htf.structure?.last_event) {
            const event = htf.structure.last_event;
            const eventClass = event.type === 'BOS' ? 'bos' : 'choch';
            const directionClass = event.direction || 'neutral';
            const arrow = event.direction === 'bullish' ? '↑' : event.direction === 'bearish' ? '↓' : '→';
            const eventTypeDisplay = event.type === 'CHoCH' || event.type === 'CHOCH' ? 'Change of Direction' : event.type || 'N/A';
            htfLastEvent.innerHTML = `
                <div class="event-type-large ${eventClass}">${eventTypeDisplay}</div>
                <div class="event-direction ${directionClass}"><span class="event-arrow">${arrow}</span>${event.direction || ''}</div>
            `;
        }

        // Update key levels card
        const htfSupport = document.getElementById('htfSupport');
        const htfResistance = document.getElementById('htfResistance');
        if (htf.levels) {
            if (htfSupport) {
                htfSupport.textContent = htf.levels.nearest_support
                    ? `$${htf.levels.nearest_support.price?.toFixed(2)}`
                    : '--';
            }
            if (htfResistance) {
                htfResistance.textContent = htf.levels.nearest_resistance
                    ? `$${htf.levels.nearest_resistance.price?.toFixed(2)}`
                    : '--';
            }
        }
    } else {
        console.warn('❌ No HTF data in marketStructure');
    }

    // Update Current TF Panel
    if (marketStructure.current_tf) {
        const ctf = marketStructure.current_tf;
        console.log('📈 Updating Current TF Panel with:', ctf);

        // Update timeframe badge
        const currentTfBadge = document.getElementById('currentTfBadge');
        console.log('  currentTfBadge element:', currentTfBadge);
        if (currentTfBadge && ctf.timeframe?.current) {
            currentTfBadge.textContent = ctf.timeframe.current;
            console.log('  Set TF badge to:', ctf.timeframe.current);
        }

        // Update phase card (round loader)
        const currentPhaseValue = document.getElementById('currentPhaseValue');
        const currentPhaseLabel = document.getElementById('currentPhaseLabel');
        const currentPhaseConf = document.getElementById('currentPhaseConf');
        const currentPhaseProgress = document.getElementById('currentPhaseProgress');
        const currentPhaseBar = document.getElementById('currentPhaseBar'); // fallback
        console.log('  Phase elements:', currentPhaseValue, currentPhaseLabel, currentPhaseConf, currentPhaseProgress, currentPhaseBar);
        console.log('  Phase data:', ctf.phase);
        if (currentPhaseValue && ctf.phase) {
            const phaseName = ctf.phase.current || '--';
            // update text label(s)
            currentPhaseValue.textContent = phaseName;

            // Determine phase direction class
            let phaseDirectionClass = '';
            const phaseLC = phaseName.toLowerCase();
            if (phaseLC.includes('mark-up') || phaseLC.includes('uptrend') || phaseLC.includes('bullish') || phaseLC.includes('up')) {
                phaseDirectionClass = 'uptrend';
            } else if (phaseLC.includes('mark-down') || phaseLC.includes('downtrend') || phaseLC.includes('bearish') || phaseLC.includes('down')) {
                phaseDirectionClass = 'downtrend';
            } else if (phaseLC.includes('range') || phaseLC.includes('ranging') || phaseLC.includes('consolidat') || phaseLC.includes('sideways')) {
                phaseDirectionClass = 'ranging';
            }

            if (currentPhaseLabel) {
                currentPhaseLabel.textContent = phaseName;
                // Add direction class for color styling
                currentPhaseLabel.classList.remove('uptrend', 'downtrend', 'ranging');
                if (phaseDirectionClass) currentPhaseLabel.classList.add(phaseDirectionClass);
            }

            // Add class to phase card for background coloring
            const phaseCard = currentPhaseLabel?.closest('.bento-card.phase-card');
            if (phaseCard && phaseDirectionClass) {
                phaseCard.classList.remove('uptrend', 'downtrend', 'ranging');
                phaseCard.classList.add(phaseDirectionClass);
            }

            // Update phase sparkline SVG based on direction
            updatePhaseSparkline(phaseDirectionClass);

            // confidence as percent 0-100
            const confidence = Math.max(0, Math.min(100, Math.round((ctf.phase.confidence || 0) * 100)));
            if (currentPhaseConf) currentPhaseConf.textContent = `${confidence}%`;

            // Fallback bar (if present) for compatibility
            if (currentPhaseBar) currentPhaseBar.style.width = `${confidence}%`;

            // Update circular loader if present
            if (currentPhaseProgress) {
                // compute circumference from r attribute
                const r = parseFloat(currentPhaseProgress.getAttribute('r')) || 15.91549430918954;
                const circumference = 2 * Math.PI * r;
                // ensure dasharray equals circumference for smooth animation
                currentPhaseProgress.setAttribute('stroke-dasharray', String(circumference));
                // calculate offset
                const offset = circumference * (1 - (confidence / 100));
                // animate by setting dashoffset (CSS transition handles timing)
                currentPhaseProgress.style.transition = 'stroke-dashoffset 600ms cubic-bezier(0.4,0,0.2,1), stroke 300ms ease';
                currentPhaseProgress.setAttribute('stroke-dashoffset', String(offset));

                // choose color by phase type
                let strokeColor = '#6b7280'; // neutral fallback gray
                const phaseKey = (phaseName || '').toLowerCase();
                if (phaseKey.includes('mark-up') || phaseKey.includes('up') || phaseKey.includes('bull') || phaseKey.includes('buy') || phaseKey === 'uptrend') strokeColor = '#16a34a';
                else if (phaseKey.includes('mark-down') || phaseKey.includes('down') || phaseKey.includes('bear') || phaseKey.includes('sell') || phaseKey === 'downtrend') strokeColor = '#dc2626';
                else if (phaseKey.includes('range') || phaseKey.includes('rang')) strokeColor = '#3b82f6';

                currentPhaseProgress.setAttribute('stroke', strokeColor);
            }
        }

        // Update bias card
        const currentBiasDirection = document.getElementById('currentBiasDirection');
        const currentBiasConf = document.getElementById('currentBiasConf');
        if (currentBiasDirection && ctf.direction) {
            const biasDirection = ctf.direction.current || '--';
            currentBiasDirection.textContent = biasDirection.toUpperCase();
            currentBiasDirection.className = 'bias-direction';
            if (biasDirection === 'bullish') currentBiasDirection.classList.add('bullish');
            else if (biasDirection === 'bearish') currentBiasDirection.classList.add('bearish');
            else currentBiasDirection.classList.add('neutral');

            // Bias confidence
            const biasConfidence = Math.max(0, Math.min(100, Math.round((ctf.direction.confidence || 0) * 100)));
            if (currentBiasConf) currentBiasConf.textContent = `${biasConfidence}%`;
        }

        // Update direction card
        const currentDirectionValue = document.getElementById('currentDirectionValue');
        if (currentDirectionValue && ctf.direction) {
            currentDirectionValue.textContent = ctf.direction.current || '--';
            currentDirectionValue.className = 'direction-badge';
            if (ctf.direction.current === 'bullish') currentDirectionValue.classList.add('bullish');
            else if (ctf.direction.current === 'bearish') currentDirectionValue.classList.add('bearish');
            else currentDirectionValue.classList.add('neutral');
        }

        // Update structure pattern card with line chart
        const currentPattern = document.getElementById('currentPattern');
        if (currentPattern && ctf.structure) {
            const pattern = ctf.structure.recent_pattern || '--';
            currentPattern.textContent = pattern;
            renderPatternLineChart('currentPatternChart', pattern, ctf.direction?.current || 'neutral');
        }

        // Update last swing card with enhanced styling
        const currentLastSwing = document.getElementById('currentLastSwing');
        if (currentLastSwing && ctf.structure?.last_swing) {
            const swing = ctf.structure.last_swing;
            const isHigh = swing.type === 'high' || swing.structure?.includes('H');
            const swingClass = isHigh ? 'high' : 'low';
            currentLastSwing.innerHTML = `
                <span class="swing-type ${swingClass}">${mapStructureLabel(swing.structure) || swing.type?.toUpperCase() || 'N/A'}</span>
                <span class="swing-price">$${swing.price?.toFixed(2) || 'N/A'}</span>
            `;
            // Add class to parent card for background coloring fallback
            const swingCard = currentLastSwing.closest('.bento-card.swing-card');
            if (swingCard) {
                swingCard.classList.remove('high', 'low');
                swingCard.classList.add(swingClass);
            }

            // Update swing sparkline SVG based on type
            updateSwingSparkline(swingClass);
        }

        // Update last event card with enhanced styling
        const currentLastEvent = document.getElementById('currentLastEvent');
        if (currentLastEvent && ctf.structure?.last_event) {
            const event = ctf.structure.last_event;
            const eventClass = event.type === 'BOS' ? 'bos' : 'choch';
            const directionClass = event.direction || 'neutral';
            const arrow = event.direction === 'bullish' ? '↑' : event.direction === 'bearish' ? '↓' : '→';
            const eventTypeDisplay = event.type === 'CHoCH' || event.type === 'CHOCH' ? 'Change of Direction' : event.type || 'N/A';
            currentLastEvent.innerHTML = `
                <div class="event-type-large ${directionClass}">${eventTypeDisplay}</div>
                <div class="event-direction ${directionClass}"><span class="event-arrow">${arrow}</span>${event.direction || ''}</div>
            `;
            // Add class to parent card for background coloring fallback
            const eventCard = currentLastEvent.closest('.bento-card.event-card');
            if (eventCard) {
                eventCard.classList.remove('bullish', 'bearish', 'neutral');
                eventCard.classList.add(directionClass);
            }

            // Update event sparkline SVG based on type and direction
            updateEventSparkline(eventClass, directionClass);
        }

        // Update key levels card
        const currentSupport = document.getElementById('currentSupport');
        const currentResistance = document.getElementById('currentResistance');
        if (ctf.levels) {
            if (currentSupport) {
                currentSupport.textContent = ctf.levels.nearest_support
                    ? `$${ctf.levels.nearest_support.price?.toFixed(2)}`
                    : '--';
            }
            if (currentResistance) {
                currentResistance.textContent = ctf.levels.nearest_resistance
                    ? `$${ctf.levels.nearest_resistance.price?.toFixed(2)}`
                    : '--';
            }
        }

        // Update volume card with indicator data
        const currentTF = ctf.timeframe?.current || currentTimeframe;
        if (volumeByTF && volumeByTF[currentTF]) {
            renderVolumeBarChart('currentVolumeChart', volumeByTF[currentTF], 'currentVolumeSummary');
        }

        // Update volatility card with indicator data
        if (volatilityByTF && volatilityByTF[currentTF]) {
            renderVolatilityBarChart('currentVolatilityChart', volatilityByTF[currentTF], 'currentVolatilitySummary');
        }
    }

    console.log('✅ Dual-panel cards updated with market structure data');
}

/**
 * Determine trading bias from phase name
 */
function determineBiasFromPhase(phase) {
    if (!phase) return 'neutral';
    const p = phase.toLowerCase();
    if (p.includes('uptrend') || p.includes('bullish') || p.includes('up')) return 'bullish';
    if (p.includes('downtrend') || p.includes('bearish') || p.includes('down')) return 'bearish';
    return 'neutral';
}

/**
 * Convert deep phase analysis data to the format expected by bento cards
 */
function convertDeepAnalysisToBentoFormat(deepAnalysis) {
    if (!deepAnalysis) return null;

    const current = deepAnalysis.current_timeframe || {};
    const events = deepAnalysis.all_events || [];

    // Extract key levels from the analysis
    let supportLevels = [];
    let resistanceLevels = [];

    // Try to get levels from current_timeframe first
    if (current.key_levels) {
        supportLevels = current.key_levels.support || [];
        resistanceLevels = current.key_levels.resistance || [];
    }

    // Try to get from universal structure data if not available
    if (supportLevels.length === 0 && resistanceLevels.length === 0 && window.universalStructureData) {
        const usd = window.universalStructureData;
        const currentPrice = window.currentPrice || 0;

        // Get protected levels from the structure data
        if (usd.protected_levels && usd.protected_levels.annotated_levels) {
            usd.protected_levels.annotated_levels.forEach(level => {
                const levelData = {
                    price: level.price,
                    distance: Math.abs(level.price - currentPrice),
                    type: level.level_type
                };

                if (level.price < currentPrice) {
                    supportLevels.push(levelData);
                } else {
                    resistanceLevels.push(levelData);
                }
            });
        }
    }

    // Determine phase name - handle different possible structures
    let phaseName = current.phase || current.current_phase || 'Unknown';
    if (typeof phaseName === 'object' && phaseName.type) {
        phaseName = phaseName.type;
    }

    // Determine confidence
    let confidence = current.confidence || 0;
    if (current.phase && typeof current.phase === 'object' && current.phase.confidence) {
        confidence = current.phase.confidence;
    }

    return {
        phase: {
            type: phaseName,
            confidence: confidence
        },
        bias: {
            direction: determineBiasFromPhase(phaseName),
            confidence: confidence
        },
        last_event: events.length > 0 ? events[events.length - 1] : null,
        swings: current.key_swings || current.swings || [],
        key_levels: {
            support: supportLevels,
            resistance: resistanceLevels
        }
    };
}

/**
 * Convert universal structure pipeline data to the format expected by bento cards
 * This is used as a fallback when runDeepPhaseAnalysis is not available
 */
function convertUniversalStructureToBentoFormat(pipelineResult) {
    if (!pipelineResult) return null;

    const currentPrice = window.currentPrice || 0;
    let supportLevels = [];
    let resistanceLevels = [];

    // Get protected levels from the structure data
    if (pipelineResult.protected_levels && pipelineResult.protected_levels.annotated_levels) {
        pipelineResult.protected_levels.annotated_levels.forEach(level => {
            const levelData = {
                price: level.price,
                distance: Math.abs(level.price - currentPrice),
                type: level.level_type
            };

            if (level.price < currentPrice) {
                supportLevels.push(levelData);
            } else {
                resistanceLevels.push(levelData);
            }
        });
    }

    // Determine phase from market context if available
    let phaseName = 'Unknown';
    let confidence = 0;

    if (pipelineResult.market_context) {
        const ctx = pipelineResult.market_context;
        if (ctx.current_phase) {
            phaseName = ctx.current_phase;
        }
        if (ctx.phase_confidence) {
            confidence = ctx.phase_confidence;
        }
        // Try to infer from direction if phase not available
        if (phaseName === 'Unknown' && ctx.direction) {
            if (ctx.direction === 'bullish') phaseName = 'Uptrend';
            else if (ctx.direction === 'bearish') phaseName = 'Downtrend';
            else phaseName = 'Ranging';
        }
    }

    // Try to get phase from events if still unknown
    if (phaseName === 'Unknown' && pipelineResult.events && pipelineResult.events.length > 0) {
        const recentEvents = pipelineResult.events.slice(-10);
        const bullishCount = recentEvents.filter(e => e.direction === 'bullish').length;
        const bearishCount = recentEvents.filter(e => e.direction === 'bearish').length;

        if (bullishCount > bearishCount * 1.5) {
            phaseName = 'Uptrend';
            confidence = bullishCount / recentEvents.length;
        } else if (bearishCount > bullishCount * 1.5) {
            phaseName = 'Downtrend';
            confidence = bearishCount / recentEvents.length;
        } else {
            phaseName = 'Ranging';
            confidence = 0.5;
        }
    }

    // Get events
    const events = pipelineResult.events || [];

    // Get swings
    const swings = pipelineResult.swings || [];

    return {
        phase: {
            type: phaseName,
            confidence: confidence
        },
        bias: {
            direction: determineBiasFromPhase(phaseName),
            confidence: confidence
        },
        last_event: events.length > 0 ? events[events.length - 1] : null,
        swings: swings,
        key_levels: {
            support: supportLevels,
            resistance: resistanceLevels
        }
    };
}

/**
 * Update Quick Overview Bento Cards with Core API data
 * Called from PanelController.refresh() with /api/core/summary data
 */
function updateBentoCardsFromCoreData(coreData) {
    if (!coreData) {
        console.warn('❌ No core data available for bento cards');
        return;
    }

    console.log('🔄 Updating bento cards from core data:', coreData);

    // Update Phase Card
    const currentPhaseLabel = document.getElementById('currentPhaseLabel');
    const currentPhaseConf = document.getElementById('currentPhaseConf');
    if (currentPhaseLabel && coreData.structure) {
        // Construct phase from structure data
        const direction = coreData.structure.direction || 'neutral';
        const state = coreData.structure.state || 'unknown';

        // Build phase name from direction and state
        let phaseName = direction.charAt(0).toUpperCase() + direction.slice(1);
        if (state && state !== 'unknown') {
            phaseName += ` (${state})`;
        }

        currentPhaseLabel.textContent = phaseName;

        // Add direction class
        currentPhaseLabel.classList.remove('uptrend', 'downtrend', 'neutral');
        if (direction === 'bullish') {
            currentPhaseLabel.classList.add('uptrend');
        } else if (direction === 'bearish') {
            currentPhaseLabel.classList.add('downtrend');
        } else {
            currentPhaseLabel.classList.add('neutral');
        }
    }

    // Update confidence (use bias strength if available)
    if (currentPhaseConf && coreData.structure) {
        const bias = coreData.structure.bias || 'neutral';
        let confidence = 50;
        if (bias === 'bullish' || bias === 'bearish') {
            confidence = 75;
        } else if (bias === 'strongly_bullish' || bias === 'strongly_bearish') {
            confidence = 90;
        }
        currentPhaseConf.textContent = `${confidence}%`;
    }

    // Update Trading Bias Card
    const biasHeadline = document.getElementById('biasHeadline');
    const biasDescription = document.getElementById('biasDescription');
    if (coreData.structure) {
        const direction = coreData.structure.direction || 'neutral';
        const bias = coreData.structure.bias || 'neutral';

        if (biasHeadline) {
            let headline = bias.charAt(0).toUpperCase() + bias.slice(1).replace('_', ' ');
            biasHeadline.textContent = `${headline} Bias`;

            // Add direction styling
            biasHeadline.classList.remove('bullish', 'bearish', 'neutral');
            if (direction === 'bullish') {
                biasHeadline.classList.add('bullish');
            } else if (direction === 'bearish') {
                biasHeadline.classList.add('bearish');
            } else {
                biasHeadline.classList.add('neutral');
            }
        }

        if (biasDescription) {
            const structureEvents = coreData.structure_events || {};
            const bosCount = structureEvents.bos_count || 0;
            const chochCount = structureEvents.choch_count || 0;

            let description = `${direction.charAt(0).toUpperCase() + direction.slice(1)} structure`;
            if (bosCount > 0 || chochCount > 0) {
                description += ` with ${bosCount} BOS, ${chochCount} CHoCH`;
            }
            biasDescription.textContent = description;
        }
    }

    // Update Key Levels Card
    const supportValue = document.getElementById('nearestSupportValue');
    const resistanceValue = document.getElementById('nearestResistanceValue');

    if (coreData.levels) {
        if (supportValue && coreData.levels.low) {
            supportValue.textContent = `$${formatPrice(coreData.levels.low)}`;
        }
        if (resistanceValue && coreData.levels.high) {
            resistanceValue.textContent = `$${formatPrice(coreData.levels.high)}`;
        }
    }

    // Update with SR zones if available
    if (coreData.sr_zones) {
        const supports = coreData.sr_zones.support || [];
        const resistances = coreData.sr_zones.resistance || [];

        const currentPrice = coreData.current_price || 0;

        // Find nearest support (below current price)
        if (supports.length > 0 && supportValue) {
            const nearestSupport = supports
                .filter(z => z.price_start < currentPrice)
                .sort((a, b) => b.price_start - a.price_start)[0];
            if (nearestSupport) {
                supportValue.textContent = `$${formatPrice(nearestSupport.price_start)}`;
            }
        }

        // Find nearest resistance (above current price)
        if (resistances.length > 0 && resistanceValue) {
            const nearestResistance = resistances
                .filter(z => z.price_start > currentPrice)
                .sort((a, b) => a.price_start - b.price_start)[0];
            if (nearestResistance) {
                resistanceValue.textContent = `$${formatPrice(nearestResistance.price_start)}`;
            }
        }
    }

    console.log('✅ Bento cards updated from core data');
}

// Helper to format price
function formatPrice(price) {
    if (!price || isNaN(price)) return '--';
    if (price >= 1000) {
        return price.toLocaleString('en-US', { maximumFractionDigits: 2 });
    }
    return price.toFixed(price < 1 ? 6 : 2);
}

/**
 * Update bento cards using data from narrateMarketAnalysis (window.lastMarketAnalysisData)
 * This provides more accurate phase, bias, event, and swing data from the deep phase analyzer.
 */
function updateBentoCardsFromNarrator() {
    const data = window.lastMarketAnalysisData;
    if (!data) {
        console.warn('❌ No narrator data available for bento cards');
        return;
    }

    console.log('🔄 Updating bento cards from narrator data:', data);

    // Update Phase Card
    const currentPhaseLabel = document.getElementById('currentPhaseLabel');
    const currentPhaseConf = document.getElementById('currentPhaseConf');
    if (data.phase) {
        const phaseName = data.phase.type || '--';

        // Determine phase direction class
        let phaseDirectionClass = '';
        const phaseLC = phaseName.toLowerCase();
        if (phaseLC.includes('uptrend') || phaseLC.includes('bullish') || phaseLC.includes('up')) {
            phaseDirectionClass = 'uptrend';
        } else if (phaseLC.includes('downtrend') || phaseLC.includes('bearish') || phaseLC.includes('down')) {
            phaseDirectionClass = 'downtrend';
        } else if (phaseLC.includes('ranging') || phaseLC.includes('consolidat') || phaseLC.includes('range') || phaseLC.includes('sideways')) {
            phaseDirectionClass = 'ranging';
        }

        if (currentPhaseLabel) {
            currentPhaseLabel.textContent = phaseName;
            // Add direction class for color styling
            currentPhaseLabel.classList.remove('uptrend', 'downtrend', 'ranging');
            if (phaseDirectionClass) currentPhaseLabel.classList.add(phaseDirectionClass);
        }

        // Add class to phase card for background coloring
        const phaseCard = document.querySelector('.bento-card.phase-card');
        if (phaseCard && phaseDirectionClass) {
            phaseCard.classList.remove('uptrend', 'downtrend', 'ranging');
            phaseCard.classList.add(phaseDirectionClass);
        }

        const confidence = Math.max(0, Math.min(100, Math.round((data.phase.confidence || 0) * 100)));
        if (currentPhaseConf) currentPhaseConf.textContent = `${confidence}%`;
    }

    // Update Bias Card with full narrative
    const currentBiasHeadline = document.getElementById('currentBiasHeadline');
    const currentBiasDescription = document.getElementById('currentBiasDescription');
    const biasCard = document.querySelector('.bento-card.bias-card');
    if (data.bias) {
        const biasRaw = data.bias.direction || 'neutral';
        const biasConfidence = Math.max(0, Math.min(100, Math.round((data.bias.confidence || 0) * 100)));

        // Determine base direction (bullish, bearish, neutral)
        let baseDirection = 'neutral';
        if (biasRaw.includes('bull') || biasRaw === 'bullish' || biasRaw === 'strongly_bullish') {
            baseDirection = 'bullish';
        } else if (biasRaw.includes('bear') || biasRaw === 'bearish' || biasRaw === 'strongly_bearish') {
            baseDirection = 'bearish';
        }

        // Determine strength and build headline/description based on confidence (matching narrator logic)
        let emoji = '⚪';
        let headlineText = 'Neutral Bias';
        let description = 'No clear directional edge. Consider range-trading strategies or wait for a breakout.';
        let headlineClass = 'neutral';
        let cardClass = 'neutral';

        if (baseDirection === 'bullish') {
            if (biasConfidence >= 70) {
                emoji = '🟢';
                headlineText = `Strong Bullish Bias (${biasConfidence}%)`;
                description = 'Look for long entries on pullbacks to support. Avoid shorts unless for scalping.';
                headlineClass = 'bullish';
                cardClass = 'bullish';
            } else if (biasConfidence >= 40) {
                emoji = '🟡';
                headlineText = `Moderate Bullish Bias (${biasConfidence}%)`;
                description = 'Favor longs but be selective. Wait for clear setups with good risk/reward.';
                headlineClass = 'bullish';
                cardClass = 'bullish';
            } else {
                emoji = '🟠';
                headlineText = `Weak Bullish Bias (${biasConfidence}%)`;
                description = 'Slight bullish lean but conviction is low. Small positions only, tight stops.';
                headlineClass = 'weak';
                cardClass = 'weak-bullish';
            }
        } else if (baseDirection === 'bearish') {
            if (biasConfidence >= 70) {
                emoji = '🔴';
                headlineText = `Strong Bearish Bias (${biasConfidence}%)`;
                description = 'Look for short entries on rallies to resistance. Avoid longs unless for scalping.';
                headlineClass = 'bearish';
                cardClass = 'bearish';
            } else if (biasConfidence >= 40) {
                emoji = '🟡';
                headlineText = `Moderate Bearish Bias (${biasConfidence}%)`;
                description = 'Favor shorts but be selective. Wait for clear setups with good risk/reward.';
                headlineClass = 'bearish';
                cardClass = 'bearish';
            } else {
                emoji = '🟠';
                headlineText = `Weak Bearish Bias (${biasConfidence}%)`;
                description = 'Slight bearish lean but conviction is low. Small positions only, tight stops.';
                headlineClass = 'weak';
                cardClass = 'weak-bearish';
            }
        }

        if (currentBiasHeadline) {
            currentBiasHeadline.innerHTML = `${emoji} ${headlineText}`;
            currentBiasHeadline.className = 'bias-headline';
            currentBiasHeadline.classList.add(headlineClass);
        }

        if (currentBiasDescription) {
            currentBiasDescription.textContent = description;
        }

        // Add class to bias card for background coloring
        if (biasCard) {
            biasCard.classList.remove('bullish', 'bearish', 'neutral', 'weak-bullish', 'weak-bearish');
            biasCard.classList.add(cardClass);
        }
    }

    // Update Last Event Card
    const currentLastEvent = document.getElementById('currentLastEvent');
    const eventCard = document.querySelector('.bento-card.event-card');
    if (data.events && data.events.length > 0) {
        // Get the most recent event (highest priority or last in array)
        const sortedEvents = [...data.events].sort((a, b) => (b.priority_score || 0) - (a.priority_score || 0));
        const event = sortedEvents[0];

        const eventClass = event.event_type === 'BOS' ? 'bos' : 'choch';
        const directionClass = event.direction || 'neutral';
        const arrow = event.direction === 'bullish' ? '↑' : event.direction === 'bearish' ? '↓' : '→';
        const eventTypeDisplay = (event.event_type === 'CHoCH' || event.event_type === 'CHOCH') ? 'Change of Direction' : event.event_type || 'N/A';

        if (currentLastEvent) {
            currentLastEvent.innerHTML = `
                <div class="event-type-large ${directionClass}">${eventTypeDisplay}</div>
                <div class="event-direction ${directionClass}"><span class="event-arrow">${arrow}</span>${event.direction || ''}</div>
            `;
        }

        // Add class to event card for background coloring
        if (eventCard) {
            eventCard.classList.remove('bullish', 'bearish', 'neutral');
            eventCard.classList.add(directionClass);
        }
    }

    // Update Last Swing Card
    const currentLastSwing = document.getElementById('currentLastSwing');
    const swingCard = document.querySelector('.bento-card.swing-card');
    if (data.swings && data.swings.length > 0) {
        // Get the most recent swing (highest priority or last in array)
        const sortedSwings = [...data.swings].sort((a, b) => (b.priority_score || 0) - (a.priority_score || 0));
        const swing = sortedSwings[0];

        const isHigh = swing.swing_type?.includes('H') || swing.type === 'high';
        const swingClass = isHigh ? 'high' : 'low';
        const swingLabel = swing.swing_type || swing.type?.toUpperCase() || 'N/A';
        const swingPrice = swing.price ? `$${swing.price.toFixed(2)}` : 'N/A';

        if (currentLastSwing) {
            currentLastSwing.innerHTML = `
                <span class="swing-type ${swingClass}">${swingLabel}</span>
                <span class="swing-price">${swingPrice}</span>
            `;
        }

        // Add class to swing card for background coloring
        if (swingCard) {
            swingCard.classList.remove('high', 'low');
            swingCard.classList.add(swingClass);
        }
    }

    // Update Key Levels Card
    const currentSupport = document.getElementById('currentSupport');
    const currentResistance = document.getElementById('currentResistance');
    if (data.key_levels) {
        if (currentSupport && data.key_levels.support && data.key_levels.support.length > 0) {
            // Get nearest support (smallest distance)
            const nearestSupport = data.key_levels.support.reduce((nearest, level) =>
                (level.distance < nearest.distance) ? level : nearest
                , data.key_levels.support[0]);
            currentSupport.textContent = `$${nearestSupport.price.toFixed(2)}`;
        }

        if (currentResistance && data.key_levels.resistance && data.key_levels.resistance.length > 0) {
            // Get nearest resistance (smallest distance)
            const nearestResistance = data.key_levels.resistance.reduce((nearest, level) =>
                (level.distance < nearest.distance) ? level : nearest
                , data.key_levels.resistance[0]);
            currentResistance.textContent = `$${nearestResistance.price.toFixed(2)}`;
        }
    }

    console.log('✅ Bento cards updated from narrator data');
}

// Expose market structure functions globally
if (typeof window !== 'undefined') {
    window.fetchMarketStructureAnalysis = fetchMarketStructureAnalysis;
    window.updateMarketAnalysisSummaryWithSampleData = updateMarketAnalysisSummaryWithSampleData;
    window.testMarketAnalysisSummary = testMarketAnalysisSummary;
    window.updateQuickOverviewCards = updateQuickOverviewCards;
    window.updateBentoCardsFromNarrator = updateBentoCardsFromNarrator;
    window.renderPatternLineChart = renderPatternLineChart;
    window.renderVolumeBarChart = renderVolumeBarChart;
    window.renderVolatilityBarChart = renderVolatilityBarChart;
}

/**
 * Initialize chart analysis card (bind toggle button)
 */
function initializeChartAnalysisCard() {
    const toggleBtn = document.getElementById('chartAnalysisToggle');
    const card = document.getElementById('chartAnalysisCard');

    if (toggleBtn && card) {
        toggleBtn.addEventListener('click', () => {
            const isCollapsed = card.classList.toggle('collapsed');
            toggleBtn.textContent = isCollapsed ? '+' : '−';
        });
        // Set initial text
        toggleBtn.textContent = '−';
    }

    // Initial update
    updateChartAnalysisCard();
}

/**
 * Update the chart analysis card based on orchestrator state and Market Narrator data
 */
function updateChartAnalysisCard() {
    const cardContent = document.getElementById('chartAnalysisContent');
    if (!cardContent) return;

    // Get orchestrator state
    let orchestratorState = 'idle';
    if (typeof StructureOrchestrator !== 'undefined') {
        orchestratorState = StructureOrchestrator.currentState || 'idle';
    }

    // When state is idle (Ready), show empty/clean card
    if (orchestratorState === 'idle') {
        cardContent.innerHTML = '';
        // Remove phase highlight when returning to idle
        removePhaseHighlight();
        return;
    }

    let text = '';

    // Special handling for 'phases' state - show Current Market State
    if (orchestratorState === 'phases') {
        // Get Market Narrator data to extract Current Market State
        const narrative = window.lastMarketNarrative || '';
        const deepAnalysis = window.deepPhaseAnalysisData || null;

        // Extract "Current Market State" from narrative or generate from deep analysis
        if (narrative) {
            // Try to extract "Current Market State:" line from narrative
            const lines = narrative.split('\n');
            const stateLine = lines.find(line => line.includes('Current Market State:') || line.includes('**Current Market State:**'));
            if (stateLine) {
                // Extract the text after "Current Market State:"
                const match = stateLine.match(/(?:Current Market State:\s*\*{0,2}|Current Market State:)\s*(.*?)(?:\*{0,2}|$)/i);
                if (match && match[1]) {
                    text = match[1].replace(/\*\*/g, '').trim();
                }
            }
        }

        // Fallback: generate from deep analysis
        if (!text && deepAnalysis && deepAnalysis.current_phase) {
            const phase = deepAnalysis.current_phase;
            const phaseDescriptions = {
                'uptrend': 'in an active uptrend',
                'downtrend': 'in an active downtrend',
                'ranging': 'consolidating in a range',
                'unknown': 'in an undefined market structure'
            };
            const phaseDesc = phaseDescriptions[phase.phase_type] || 'showing mixed signals';
            const confidence = ((phase.confidence || 0) * 100).toFixed(0);
            text = `The market is ${phaseDesc} with ${confidence}% confidence.`;
        }

        // Highlight the current phase
        highlightCurrentPhase();
    } else {
        // Remove phase highlight for other states
        removePhaseHighlight();

        // Format text based on orchestrator state
        const stateDescriptions = {
            'htf_swings': 'Displaying Higher Timeframe (HTF) swing points. These provide context from larger timeframes to understand the broader market direction.',
            'support_resistance': 'Showing Support and Resistance levels. These key price zones are where price is likely to react or reverse.',
            'complete': 'All structure elements are visible: phases, HTF swings, support/resistance levels, and market structure events.'
        };

        text = stateDescriptions[orchestratorState] || '';

        // Add Market Narrator context if available (for states other than phases)
        const analysisData = window.lastMarketAnalysisData || null;
        const deepAnalysis = window.deepPhaseAnalysisData || null;
        const narrative = window.lastMarketNarrative || '';

        if (analysisData || deepAnalysis) {
            if (text) {
                text += '\n\n';
            }
            text += '═══════════════════════════════════════════════\n';
            text += '📊 MARKET ANALYSIS\n';
            text += '═══════════════════════════════════════════════\n\n';

            // Use narrative if available (already formatted text)
            if (narrative) {
                // Clean up markdown-style formatting for plain text display
                text += narrative
                    .replace(/\*\*(.*?)\*\*/g, '$1')  // Remove **bold**
                    .replace(/\*(.*?)\*/g, '$1')       // Remove *italic*
                    .replace(/#{1,6}\s/g, '')          // Remove markdown headers
                    .replace(/`(.*?)`/g, '$1')         // Remove inline code
                    .replace(/─+/g, '─')               // Simplify dividers
                    .trim();
            } else if (deepAnalysis) {
                // Fallback: create basic narrative from deep analysis
                const phase = deepAnalysis.current_phase;
                const symbol = deepAnalysis.symbol || 'BTCUSDT';
                const tf = deepAnalysis.base_timeframe || '1h';
                const price = deepAnalysis.current_price?.toFixed(2) || '--';

                if (phase) {
                    const phaseType = phase.phase_type || 'unknown';
                    const confidence = ((phase.confidence || 0) * 100).toFixed(0);
                    text += `${symbol} Market Analysis (${tf} timeframe)\n`;
                    text += `Current Price: $${price}\n\n`;
                    text += `Current Market State: ${phaseType.charAt(0).toUpperCase() + phaseType.slice(1)} phase with ${confidence}% confidence.\n\n`;

                    if (phase.summary) {
                        text += `${phase.summary}\n`;
                    }
                }
            }
        }
    }

    // Update the card content
    if (text) {
        const textElement = cardContent.querySelector('.chart-analysis-text');
        if (textElement) {
            textElement.textContent = text;
        } else {
            cardContent.innerHTML = `<div class="chart-analysis-text">${text}</div>`;
        }
    } else {
        cardContent.innerHTML = '';
    }
}

/**
 * Highlight the current/last phase with a border
 */
function highlightCurrentPhase() {
    if (typeof d3 === 'undefined' || !g) return;

    // Ensure g is a d3 selection
    const gSelection = g.select ? g : d3.select(g);

    // Phases are in: .persistent-structure-layer > .client-structure-group > .client-phases-layer > .client-phase-group > .client-phase-rect
    const persistentStructure = gSelection.select('.persistent-structure-layer');
    if (persistentStructure.empty()) return;

    // Find the active phase rectangle (last phase with data-is-active="true")
    const activePhaseRect = persistentStructure.select('.client-phase-rect[data-is-active="true"]');

    if (!activePhaseRect.empty()) {
        activePhaseRect.classed('phase-highlight', true);
    } else {
        // Try to find the last phase rect if no active one is marked
        const allPhaseRects = persistentStructure.selectAll('.client-phase-rect');
        if (!allPhaseRects.empty() && allPhaseRects.nodes().length > 0) {
            const lastRect = d3.select(allPhaseRects.nodes()[allPhaseRects.nodes().length - 1]);
            lastRect.classed('phase-highlight', true);
        }
    }
}

/**
 * Remove phase highlight
 */
function removePhaseHighlight() {
    if (typeof d3 === 'undefined' || !g) return;

    // Ensure g is a d3 selection
    const gSelection = g.select ? g : d3.select(g);

    // Remove highlight class from all phase rects
    const persistentStructure = gSelection.select('.persistent-structure-layer');
    if (!persistentStructure.empty()) {
        persistentStructure.selectAll('.client-phase-rect').classed('phase-highlight', false);
    }
}

// Expose chart analysis card functions globally (after they're defined)
if (typeof window !== 'undefined') {
    window.updateChartAnalysisCard = updateChartAnalysisCard;
    window.highlightCurrentPhase = highlightCurrentPhase;
    window.removePhaseHighlight = removePhaseHighlight;
}

// Initialize orchestrators and toggle when DOM is ready
if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', () => {
        // Set timeframeSelect to saved value
        if (timeframeSelect) {
            timeframeSelect.value = currentTimeframe;
        }
        initializeProfileDropdown();
        initializeRenderOrchestrators();
        initializeRenderModeToggle();
        initializePhaseConfigToolbar();
        initializePopupTriggers();
        initializeLayersToggle();
        updateHTFBadges(); // Initialize HTF badges on load
        initializeChartAnalysisCard(); // Initialize chart analysis card
        // initializeMarketAnalysis(); // Disabled - container not in DOM
    });
} else {
    // DOM already loaded
    // Set timeframeSelect to saved value
    if (timeframeSelect) {
        timeframeSelect.value = currentTimeframe;
    }
    initializeProfileDropdown();
    initializeRenderOrchestrators();
    initializeRenderModeToggle();
    initializePhaseConfigToolbar();
    initializePopupTriggers();
    initializeLayersToggle();
    updateHTFBadges(); // Initialize HTF badges on load
    initializeChartAnalysisCard(); // Initialize chart analysis card
    // initializeMarketAnalysis(); // Disabled - container not in DOM
}

/**
 * Initialize popup trigger buttons
 */
function initializePopupTriggers() {
    // Risk Calculator trigger
    const riskTrigger = document.getElementById('riskCalcTrigger');
    if (riskTrigger) {
        riskTrigger.addEventListener('click', () => {
            if (typeof RiskCalculator !== 'undefined' && RiskCalculator.toggle) {
                RiskCalculator.toggle();
            }
        });
    }

    // Trade Checklist trigger
    const checklistTrigger = document.getElementById('checklistTrigger');
    if (checklistTrigger) {
        checklistTrigger.addEventListener('click', () => {
            if (typeof TradeChecklist !== 'undefined' && TradeChecklist.toggle) {
                TradeChecklist.toggle();
            }
        });
    }

    console.log('✅ Popup triggers initialized');
}

/**
 * Update Session bento card
 */
function updateSessionBentoCard() {
    const now = new Date();
    const utcHour = now.getUTCHours();

    let sessionName = 'Off-Hours';
    let sessionClass = '';
    let countdown = '';

    // Define sessions (UTC hours)
    if (utcHour >= 0 && utcHour < 8) {
        sessionName = 'Asia';
        sessionClass = 'asia';
        countdown = `London in ${8 - utcHour}h`;
    } else if (utcHour >= 7 && utcHour < 16) {
        sessionName = 'London';
        sessionClass = 'london';
        countdown = `NY in ${13 - utcHour}h`;
    } else if (utcHour >= 13 && utcHour < 21) {
        sessionName = 'New York';
        sessionClass = 'new-york';
        countdown = `Close in ${21 - utcHour}h`;
    } else {
        countdown = `Asia in ${(24 - utcHour) % 24}h`;
    }

    // Update DOM
    const card = document.getElementById('sessionBentoCard');
    const nameEl = document.getElementById('bentoSessionName');
    const countdownEl = document.getElementById('bentoSessionCountdown');

    if (card) {
        card.className = 'bento-card session-card ' + sessionClass;
    }
    if (nameEl) nameEl.textContent = sessionName;
    if (countdownEl) countdownEl.textContent = countdown;
}

/**
 * Update MTF bento card
 */
function updateMtfBentoCard(mtfData) {
    if (!mtfData) return;

    const indicators = document.getElementById('bentoMtfIndicators');
    const strengthEl = document.getElementById('bentoMtfStrength');

    if (indicators && mtfData.timeframes) {
        const tfOrder = ['5m', '15m', '1h', '4h', '1d'];
        let bullishCount = 0;

        tfOrder.forEach(tf => {
            const span = indicators.querySelector(`[data-tf="${tf}"]`);
            const tfData = mtfData.timeframes[tf];
            if (span && tfData) {
                const isBullish = tfData.direction === 'bullish';
                span.textContent = isBullish ? '▲' : '▼';
                span.className = `mtf-tf ${isBullish ? 'bullish' : 'bearish'}`;
                if (isBullish) bullishCount++;
            }
        });

        // Calculate confluence
        const confluence = (bullishCount / 5) * 100;
        if (strengthEl) {
            strengthEl.textContent = `${Math.round(confluence)}%`;
            if (confluence >= 70) {
                strengthEl.className = 'mtf-strength strong-bullish';
            } else if (confluence <= 30) {
                strengthEl.className = 'mtf-strength strong-bearish';
            } else if (confluence >= 50) {
                strengthEl.className = 'mtf-strength moderate';
            } else {
                strengthEl.className = 'mtf-strength weak';
            }
        }
    }
}

// Start session bento card updates
setInterval(updateSessionBentoCard, 60000);
updateSessionBentoCard();

// Handle window resize events
let resizeTimeout;
window.addEventListener('resize', () => {
    // Debounce resize events to avoid excessive re-renders
    clearTimeout(resizeTimeout);
    resizeTimeout = setTimeout(() => {
        if (chartData && chartData.x && chartData.x.length > 0) {
            // Update dimensions first, then re-render if dimensions changed
            if (updateChartDimensions()) {
                console.log('📐 Window resized, re-rendering chart...');
                renderChart();
            }
        }
    }, 150); // Wait 150ms after resize stops
});

/**
 * Initialize drawing layers toggle menu
 */
function initializeLayersToggle() {
    const toggleBtn = document.getElementById('layersToggle');
    const menu = document.getElementById('layersMenu');

    if (!toggleBtn || !menu) return;

    // Toggle menu on button click
    toggleBtn.addEventListener('click', (e) => {
        e.stopPropagation();
        menu.classList.toggle('show');

        // Close other dropdowns
        document.querySelectorAll('.dropdown-menu.show').forEach(m => {
            if (m !== menu) m.classList.remove('show');
        });
    });

    // Close menu when clicking outside
    document.addEventListener('click', (e) => {
        if (!menu.contains(e.target) && !toggleBtn.contains(e.target)) {
            menu.classList.remove('show');
        }
    });

    // Core Engine layers
    const coreLayers = [
        'core-swings',      // Swing points with zig-zag
        'core-structure',   // BOS/CHoCH events
        'core-levels',      // Protected levels
        'core-zones',       // Drawing zones
        'core-sr_zones',    // S/R zones
        'core-fvgs',        // Fair Value Gaps
        'core-liquidity',   // Liquidity pools
        'core-sessions'     // Sessions
    ];

    // Price Action layers
    const paLayers = [
        'pa-single',        // Single candle patterns
        'pa-twocandle',     // Two-candle patterns
        'pa-threecandle',   // Three-candle patterns
        'pa-trendlines',    // Trendlines
        'pa-channels',      // Channels
        // Reversal patterns (grouped)
        'pa-double',        // Double Top/Bottom
        'pa-triple',        // Triple Top/Bottom
        'pa-head_shoulders', // Head & Shoulders + Inverse
        // Continuation patterns (grouped)
        'pa-flags',         // Bull + Bear Flags
        'pa-pennants',      // Bull + Bear Pennants
        'pa-triangles',     // All triangle types
        'pa-rectangle'      // Rectangle/Range
    ];


    // All layers combined
    const allLayers = [...coreLayers, ...paLayers];

    // Core Layer toggle handlers
    coreLayers.forEach(layer => {
        const checkbox = document.getElementById(`layer-${layer}`);
        if (checkbox) {
            checkbox.addEventListener('change', async () => {
                const layerName = layer.replace('core-', '');
                await toggleCoreLayer(layerName, checkbox.checked);
                console.log(`🔧 Core ${layerName} layer ${checkbox.checked ? 'shown' : 'hidden'}`);
            });
        }
    });

    // Price Action Layer toggle handlers
    paLayers.forEach(layer => {
        const checkbox = document.getElementById(`layer-${layer}`);
        if (checkbox) {
            checkbox.addEventListener('change', async () => {
                const layerName = layer.replace('pa-', '');
                await togglePriceActionLayer(layerName, checkbox.checked);
                console.log(`🎯 PA ${layerName} layer ${checkbox.checked ? 'shown' : 'hidden'}`);
            });
        }
    });

    // Show All button - shows all layers
    const showAllBtn = document.getElementById('layersShowAll');
    if (showAllBtn) {
        showAllBtn.addEventListener('click', async () => {
            // Show Core layers
            for (const layer of coreLayers) {
                const checkbox = document.getElementById(`layer-${layer}`);
                if (checkbox) {
                    checkbox.checked = true;
                    const layerName = layer.replace('core-', '');
                    await toggleCoreLayer(layerName, true);
                }
            }
            // Show PA layers
            for (const layer of paLayers) {
                const checkbox = document.getElementById(`layer-${layer}`);
                if (checkbox) {
                    checkbox.checked = true;
                    const layerName = layer.replace('pa-', '');
                    await togglePriceActionLayer(layerName, true);
                }
            }
            console.log('📐 All layers shown');
        });
    }

    // Hide All button - hides all layers
    const hideAllBtn = document.getElementById('layersHideAll');
    if (hideAllBtn) {
        hideAllBtn.addEventListener('click', async () => {
            // Hide Core layers
            for (const layer of coreLayers) {
                const checkbox = document.getElementById(`layer-${layer}`);
                if (checkbox) {
                    checkbox.checked = false;
                    const layerName = layer.replace('core-', '');
                    await toggleCoreLayer(layerName, false);
                }
            }
            // Hide PA layers
            for (const layer of paLayers) {
                const checkbox = document.getElementById(`layer-${layer}`);
                if (checkbox) {
                    checkbox.checked = false;
                    const layerName = layer.replace('pa-', '');
                    await togglePriceActionLayer(layerName, false);
                }
            }
            console.log('📐 All layers hidden');
        });
    }

    // Sync initial checkbox states with CoreEngine visibility defaults
    if (typeof CoreEngine !== 'undefined' && CoreEngine.getVisibility) {
        const visibility = CoreEngine.getVisibility();
        coreLayers.forEach(layer => {
            const layerName = layer.replace('core-', '');
            const checkbox = document.getElementById(`layer-${layer}`);
            if (checkbox && visibility.hasOwnProperty(layerName)) {
                checkbox.checked = visibility[layerName];
            }
        });
    }

    console.log('✅ Layers toggle initialized');
}

/**
 * Toggle visibility of Price Action engine layers
 */
async function togglePriceActionLayer(layerName, visible) {
    console.log(`[Layers] Toggle PA layer: ${layerName} = ${visible}`);

    switch (layerName) {
        case 'single':
            if (typeof SingleCandlePatterns !== 'undefined') {
                if (visible) {
                    const symbol = window.currentSymbol || 'BTCUSDT';
                    const timeframe = window.currentTimeframe || '1h';
                    await SingleCandlePatterns.test(symbol, timeframe);
                } else {
                    SingleCandlePatterns.clear();
                }
            }
            break;
        case 'twocandle':
            if (typeof TwoCandlePatterns !== 'undefined') {
                if (visible) {
                    // Get current symbol/timeframe and test
                    const symbol = window.currentSymbol || 'BTCUSDT';
                    const timeframe = window.currentTimeframe || '1h';
                    await TwoCandlePatterns.test(symbol, timeframe);
                } else {
                    TwoCandlePatterns.clear();
                }
            }
            break;
        case 'threecandle':
            if (typeof ThreeCandlePatterns !== 'undefined') {
                if (visible) {
                    const symbol = window.currentSymbol || 'BTCUSDT';
                    const timeframe = window.currentTimeframe || '1h';
                    await ThreeCandlePatterns.test(symbol, timeframe);
                } else {
                    ThreeCandlePatterns.clear();
                }
            }
            break;
        case 'trendlines':
            if (typeof Trendlines !== 'undefined') {
                if (visible) {
                    const symbol = window.currentSymbol || 'BTCUSDT';
                    const timeframe = window.currentTimeframe || '1h';
                    await Trendlines.testTrendlines(symbol, timeframe);
                } else {
                    Trendlines.clearTrendlines();
                }
            }
            break;
        case 'channels':
            if (typeof Trendlines !== 'undefined') {
                if (visible) {
                    const symbol = window.currentSymbol || 'BTCUSDT';
                    const timeframe = window.currentTimeframe || '1h';
                    await Trendlines.testChannels(symbol, timeframe);
                } else {
                    Trendlines.clearChannels();
                }
            }
            break;
        case 'patterns':
            if (typeof ChartPatterns !== 'undefined') {
                if (visible) {
                    const symbol = window.currentSymbol || 'BTCUSDT';
                    const timeframe = window.currentTimeframe || '1h';
                    await ChartPatterns.test(symbol, timeframe);
                } else {
                    ChartPatterns.clear();
                }
            }
            break;
        // Grouped reversal patterns
        case 'double':
            if (typeof ChartPatterns !== 'undefined') {
                if (visible) {
                    const symbol = window.currentSymbol || 'BTCUSDT';
                    const timeframe = window.currentTimeframe || '1h';
                    await ChartPatterns.testContinuation(symbol, timeframe, ['double_top', 'double_bottom']);
                } else {
                    ChartPatterns.clearPatternType('double_top');
                    ChartPatterns.clearPatternType('double_bottom');
                }
            }
            break;
        case 'triple':
            if (typeof ChartPatterns !== 'undefined') {
                if (visible) {
                    const symbol = window.currentSymbol || 'BTCUSDT';
                    const timeframe = window.currentTimeframe || '1h';
                    await ChartPatterns.testContinuation(symbol, timeframe, ['triple_top', 'triple_bottom']);
                } else {
                    ChartPatterns.clearPatternType('triple_top');
                    ChartPatterns.clearPatternType('triple_bottom');
                }
            }
            break;
        case 'head_shoulders':
            if (typeof ChartPatterns !== 'undefined') {
                if (visible) {
                    const symbol = window.currentSymbol || 'BTCUSDT';
                    const timeframe = window.currentTimeframe || '1h';
                    await ChartPatterns.testContinuation(symbol, timeframe, ['head_shoulders', 'inverse_head_shoulders']);
                } else {
                    ChartPatterns.clearPatternType('head_shoulders');
                    ChartPatterns.clearPatternType('inverse_head_shoulders');
                }
            }
            break;
        // Grouped continuation patterns
        case 'flags':
            if (typeof ChartPatterns !== 'undefined') {
                if (visible) {
                    const symbol = window.currentSymbol || 'BTCUSDT';
                    const timeframe = window.currentTimeframe || '1h';
                    await ChartPatterns.testContinuation(symbol, timeframe, ['bull_flag', 'bear_flag']);
                } else {
                    ChartPatterns.clearPatternType('bull_flag');
                    ChartPatterns.clearPatternType('bear_flag');
                }
            }
            break;
        case 'pennants':
            if (typeof ChartPatterns !== 'undefined') {
                if (visible) {
                    const symbol = window.currentSymbol || 'BTCUSDT';
                    const timeframe = window.currentTimeframe || '1h';
                    await ChartPatterns.testContinuation(symbol, timeframe, ['bull_pennant', 'bear_pennant']);
                } else {
                    ChartPatterns.clearPatternType('bull_pennant');
                    ChartPatterns.clearPatternType('bear_pennant');
                }
            }
            break;
        case 'triangles':
            if (typeof ChartPatterns !== 'undefined') {
                if (visible) {
                    const symbol = window.currentSymbol || 'BTCUSDT';
                    const timeframe = window.currentTimeframe || '1h';
                    await ChartPatterns.testContinuation(symbol, timeframe, ['ascending_triangle', 'descending_triangle', 'symmetrical_triangle']);
                } else {
                    ChartPatterns.clearPatternType('ascending_triangle');
                    ChartPatterns.clearPatternType('descending_triangle');
                    ChartPatterns.clearPatternType('symmetrical_triangle');
                }
            }
            break;
        case 'rectangle':
            if (typeof ChartPatterns !== 'undefined') {
                if (visible) {
                    const symbol = window.currentSymbol || 'BTCUSDT';
                    const timeframe = window.currentTimeframe || '1h';
                    await ChartPatterns.testContinuation(symbol, timeframe, ['rectangle']);
                } else {
                    ChartPatterns.clearPatternType('rectangle');
                }
            }
            break;
        default:
            console.warn(`[Layers] Unknown PA layer: ${layerName}`);
    }
}

/**
 * Toggle visibility of Core engine layers
 * Uses CoreEngine to toggle and render layers
 */
async function toggleCoreLayer(layerName, visible) {
    // Use CoreEngine if available (it handles data loading automatically now)
    if (typeof CoreEngine !== 'undefined' && CoreEngine.toggleLayer) {
        await CoreEngine.toggleLayer(layerName, visible);
    }

    // Map layer name to CSS class (handle underscores for hyphenated class names)
    const layerClass = layerName.replace('_', '-');
    const selector = `.core-layer-${layerClass}`;

    // Also toggle by selector for fallback
    const layers = document.querySelectorAll(selector);
    layers.forEach(layer => {
        layer.style.display = visible ? '' : 'none';
    });

    // Also check for D3 groups in the main chart
    if (typeof d3 !== 'undefined' && typeof g !== 'undefined') {
        const gSelection = g.select ? g : d3.select(g);
        gSelection.selectAll(selector).style('display', visible ? null : 'none');
    }
}

// Expose toggleCoreLayer globally
if (typeof window !== 'undefined') {
    window.toggleCoreLayer = toggleCoreLayer;
}

