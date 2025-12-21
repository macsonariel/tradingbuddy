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
        init: async () => {},
        enable: () => {},
        disable: () => {},
        isEnabled: () => false,
        loadAnalysis: async () => {},
        updateScales: () => {},
    };
}

// Configuration
let currentSymbol = 'BTCUSDT';
let currentTimeframe = '1h';
let isRunning = false;
let updateInterval = null;
let websocket = null;
let reconnectTimeout = null; // Store reconnect timeout so it can be cleared in stopUpdate()

// Universal Market Analyzer (UMA) lookback configuration
// This is how many candles per timeframe the analyzer looks back.
// We'll visualize this on the chart as a shaded region.
const UMA_LOOKBACK_PERIODS = 500;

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

// Store detected swings
let detectedSwings = [];
let detectedMacroSwings = [];

// Store detected phases
let detectedPhases = [];

// Store Universal Structure Pipeline data
let universalStructureData = null;

// Algorithm render toggles - track which renders are enabled
const renderStates = {
    narrator: false,  // Narrator toggle
    swings: false,
    macroSwings: false,
    microSwings: false,
    phases: false,
    keyLevels: false,  // Disabled by default
    events: false,
    volatility: false,
    momentum: false,
    volume: false,
    universalStructure: true,  // Enable universal structure by default
    emas: false,
    consolidation: false
};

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

// Macro swing timeframe mapping (current TF → higher TF for macro swings)
const macroSwingTimeframeMap = {
    '5m': '15m',
    '15m': '1h',
    '1h': '4h',
    '4h': '1d',
    '1d': '1w',
    '1w': '1M'
};

/**
 * Get the higher timeframe for macro swing detection
 * @param {string} currentTF - Current timeframe
 * @returns {string|null} Higher timeframe or null if none
 */
function getMacroSwingTimeframe(currentTF) {
    return macroSwingTimeframeMap[currentTF] || null;
}

// D3.js chart variables
let svg, g, xScale, yScale, xAxis, yAxis, zoomBehavior;
let baseXScale, baseYScale; // Base scales that never change (used for zoom rescaling)
let chartNarrator = null; // Narrator instance for visual analysis
let margin = { top: 0, right: 80, bottom: 60, left: 0 };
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

// Store drag start position for y-axis zoom
let yAxisDragStartY = null;
let yAxisDragStartDomain = null;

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
        root.removeAttribute('data-theme');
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

/**
 * Wait for indicators-api.js functions to be available
 * @returns {Promise<void>}
 */
async function waitForIndicatorsAPI(timeout = 5000) {
    const startTime = Date.now();
    while (typeof runUniversalMarketAnalysis !== 'function') {
        if (Date.now() - startTime > timeout) {
            console.warn('⚠️ Timeout waiting for indicators-api.js - some features may not work');
            return;
        }
        await new Promise(resolve => setTimeout(resolve, 100));
    }
    console.log('✅ indicators-api.js loaded, Universal Market Analyzer available');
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
        initializeRenderToggles();
            // Collect and export swings for multiple timeframes when chart loads
            try {
                collectAndExportSwings();
            } catch (e) {
                console.warn('collectAndExportSwings failed at init:', e);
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
        .attr('transform', `translate(${chartWidth},0)`);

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
        .style('cursor', 'grab') // Show grab cursor
        .on('mousedown', function(event) {
            // Store initial state when drag starts
            // Get mouse position relative to the SVG
            const svgRect = svg.node().getBoundingClientRect();
            chartDragStartX = event.clientX - svgRect.left - margin.left;
            chartDragStartY = event.clientY - svgRect.top - margin.top;
            chartDragStartXDomain = baseXScale.domain().slice(); // Copy array
            chartDragStartYDomain = baseYScale.domain().slice(); // Copy array
            zoomPanelArea.style('cursor', 'grabbing'); // Change cursor during drag
        })
        .on('mousemove', function(event) {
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
            } else {
                // Hide if outside chart bounds
                crosshairVertical.style('display', 'none');
                crosshairHorizontal.style('display', 'none');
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
                        
                        // Update narrator scales after pan
                        if (chartNarrator && xUpdated) {
                            chartNarrator.updateScales(xScale, yScale);
                        }
                    });
                }
            }
            // Crosshair is updated at the beginning of this handler, so it moves with the chart during panning
        })
        .on('mouseup', function(event) {
            // Reset drag state
            chartDragStartX = null;
            chartDragStartY = null;
            chartDragStartXDomain = null;
            chartDragStartYDomain = null;
            zoomPanelArea.style('cursor', 'grab'); // Reset cursor
        })
        .on('mouseleave', function(event) {
            // Reset drag state if mouse leaves area
            chartDragStartX = null;
            chartDragStartY = null;
            chartDragStartXDomain = null;
            chartDragStartYDomain = null;
            zoomPanelArea.style('cursor', 'grab'); // Reset cursor
        })
        .on('wheel', function(event) {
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
                    
                    // Update narrator scales after zoom
                    if (chartNarrator) {
                        chartNarrator.updateScales(xScale, yScale);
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
        .on('wheel', function(event) {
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

    // X-axis zoom is now handled by main chart zoom (removed separate x-axis zoom area)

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
    
    // Crosshair is handled within the main mousemove handler (see zoomPanelArea.on('mousemove'))
    // This avoids conflicts with panning functionality
    
    // Create current price line container
    const currentPriceLineContainer = g.append('g')
        .attr('class', 'current-price-line-container')
        .style('pointer-events', 'none'); // Don't interfere with interactions
    
    // Create current price line (initially hidden)
    currentPriceLine = currentPriceLineContainer.append('line')
        .attr('class', 'current-price-line')
        .style('stroke', '#007bff') // Blue color
        .style('stroke-width', '1px')
        .style('stroke-dasharray', '4,4') // Dashed line
        .style('shape-rendering', 'crispEdges') // Crisp lines
        .style('display', 'none');
    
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
        console.log(`Fetching historical data for ${currentSymbol} (${interval})...`);
        const candles = await fetchHistoricalData(currentSymbol, interval, 5000);
        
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
        
        // Draw algorithm renders if enabled
        await updateChartDisplay();
        
        // Run Universal Structure Pipeline automatically
        try {
            if (typeof runUniversalStructurePipeline === 'function') {
                console.log(`\n🔧 Auto-running Universal Structure Pipeline for ${currentSymbol} @ ${currentTimeframe}...`);
                const result = await runUniversalStructurePipeline({
                    symbol: currentSymbol,
                    current_timeframe: currentTimeframe,
                    periods: UMA_LOOKBACK_PERIODS
                });
                
                // Store pipeline data globally
                universalStructureData = result;
                
                console.log('\n' + '='.repeat(80));
                console.log('🎯 UNIVERSAL STRUCTURE PIPELINE RESULTS');
                console.log('='.repeat(80));
                console.log(`📊 Symbol: ${currentSymbol}`);
                console.log(`⏱️  Timeframes: ${result.timeframes_analyzed.join(', ')}`);
                
                // Stage 1: Swings
                console.log('\n[STAGE 1] SWING SCANNER');
                Object.entries(result.swings_by_timeframe).forEach(([tf, count]) => {
                    console.log(`  ${tf}: ${count} swings detected`);
                });
                
                // Stage 2: Events  
                console.log('\n[STAGE 2] EVENT SCANNER');
                console.log(`  Total events: ${result.events.length}`);
                result.events.forEach((event, i) => {
                    console.log(`  ${i + 1}. [${event.timeframe}] ${event.type} ${event.direction} @ ${event.price.toFixed(2)}`);
                });
                
                // Stage 3: Phases
                console.log('\n[STAGE 3] PHASE ANALYZER');
                Object.entries(result.phases_by_timeframe).forEach(([tf, phases]) => {
                    console.log(`  [${tf}] ${phases.length} phase(s)`);
                    phases.forEach((phase, i) => {
                        console.log(`    ${i + 1}. ${phase.phase} (conf: ${phase.confidence.toFixed(2)}) - Bull: ${phase.bullish_events} | Bear: ${phase.bearish_events}`);
                    });
                });
                
                console.log('\n📦 Full pipeline result:', result);
                console.log('='.repeat(80) + '\n');
                
                // Render visualization if enabled
                if (renderStates.universalStructure && typeof renderUniversalStructure === 'function') {
                    console.log('🎨 Universal Structure data stored; scheduling redraw for visualization...');
                    // Trigger a chart redraw so the universal structure renderer runs inside the overlay group
                    try {
                        await updateChartDisplay();
                    } catch (e) {
                        console.warn('Failed to trigger redraw for Universal Structure visualization:', e);
                    }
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
        // Only hide loading overlay on success (error shows custom message)
        if (chartData.x && chartData.x.length > 0) {
            hideLoadingOverlay();
        }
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

    // Update axes and grid (separate function for performance)
    updateAxesAndGrid();
    
    // Update candlesticks (separate function for performance)
    updateCandlesticks();
}

/**
 * Reset chart to default state (reset pan/zoom to initial view)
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
    
    // Reset base scales to default view (1.5x zoom with 10% right margin)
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
    
    // Update y-axis to show only visible candles (90% of chart height)
    updateYAxisFromVisibleCandles(data);
    
    // Update scales
    xScale = baseXScale;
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
    // Vertical grid lines (from x-axis ticks) - quadrupled count (4x more grid lines)
    const defaultXTicks = xScale.ticks();
    const xTickCount = defaultXTicks.length * 4; // Quadruple the default count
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
        .style('stroke', 'rgba(0, 0, 0, 0.05)') // Black with 5% opacity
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
        .attr('y', chartHeight + 5) // Position below the chart
        .attr('text-anchor', 'middle')
        .attr('dominant-baseline', 'hanging')
        .style('font-size', '10px')
        .style('fill', 'rgba(0, 0, 0, 0.5)')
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
    
    // Horizontal grid lines (from y-axis ticks) - doubled count (more grid lines)
    const defaultYTicks = yScale.ticks();
    const yTickCount = defaultYTicks.length * 2; // Double the default count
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
        .style('stroke', 'rgba(0, 0, 0, 0.05)') // Black with 5% opacity
        .style('stroke-width', '1px')
        .style('shape-rendering', 'crispEdges') // Crisp grid lines
        .style('pointer-events', 'none');
    
    gridY.exit().remove();
    
    // Update current price line
    updateCurrentPriceLine();
}

/**
 * Update the current price line position
 */
function updateCurrentPriceLine() {
    if (!currentPriceLine || !yScale || !chartData.close || chartData.close.length === 0) return;
    
    const currentPrice = chartData.close[chartData.close.length - 1];
    const yPosition = yScale(currentPrice);
    
    // Update line position with half-pixel alignment for crisp rendering
    currentPriceLine
        .attr('x1', 0)
        .attr('x2', chartWidth)
        .attr('y1', Math.round(yPosition) + 0.5) // Half-pixel alignment
        .attr('y2', Math.round(yPosition) + 0.5) // Half-pixel alignment
        .style('display', 'block');
}

/**
 * Update candlesticks (optimized, uses data join pattern)
 */
function updateCandlesticks() {
    if (!chartData.x || chartData.x.length === 0 || !candlestickContainer) return;

    // Prepare data
    const data = chartData.x.map((timestamp, i) => ({
        timestamp,
        open: chartData.open[i],
        high: chartData.high[i],
        low: chartData.low[i],
        close: chartData.close[i],
        volume: chartData.volume[i]
    }));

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

// X-axis zoom functionality removed - now handled by main chart zoom with x-axis zoom logic

// Main chart zoom functions removed - zoom functionality disabled for main chart panel

/**
 * Initialize render toggle buttons
 */
function initializeRenderToggles() {
    updateToggleButtonStates();
    
    document.getElementById('toggleSwings').addEventListener('click', (e) => { e.preventDefault(); toggleRender('swings'); });
    document.getElementById('toggleMacroSwings').addEventListener('click', async (e) => { e.preventDefault(); await toggleRender('macroSwings'); });
    document.getElementById('toggleMicroSwings').addEventListener('click', (e) => { e.preventDefault(); toggleRender('microSwings'); });
    document.getElementById('togglePhases').addEventListener('click', (e) => { e.preventDefault(); toggleRender('phases'); });
    document.getElementById('toggleKeyLevels').addEventListener('click', (e) => { e.preventDefault(); toggleRender('keyLevels'); });
    document.getElementById('toggleEvents').addEventListener('click', (e) => { e.preventDefault(); toggleRender('events'); });
    document.getElementById('toggleVolatility').addEventListener('click', (e) => { e.preventDefault(); toggleRender('volatility'); });
    document.getElementById('toggleMomentum').addEventListener('click', (e) => { e.preventDefault(); toggleRender('momentum'); });
    document.getElementById('toggleVolume').addEventListener('click', (e) => { e.preventDefault(); toggleRender('volume'); });
    document.getElementById('toggleEMAs').addEventListener('click', (e) => { e.preventDefault(); toggleRender('emas'); });
    document.getElementById('toggleConsolidation').addEventListener('click', (e) => { e.preventDefault(); toggleRender('consolidation'); });
    
    // Reset chart button
    document.getElementById('resetChartBtn').addEventListener('click', resetChartToDefault);
    
    // Swing sensitivity slider
    const sensitivitySlider = document.getElementById('swingSensitivitySlider');
    const sensitivityValue = document.getElementById('swingSensitivityValue');
    
    if (sensitivitySlider && sensitivityValue) {
        // Set initial slider value to match the variable
        sensitivitySlider.value = swingSensitivity.toString();
        // Update display value
        sensitivityValue.textContent = swingSensitivity.toFixed(1);
        
        // Handle slider change
        sensitivitySlider.addEventListener('input', (e) => {
            const newValue = parseFloat(e.target.value);
            if (!isNaN(newValue) && newValue !== swingSensitivity) {
                swingSensitivity = newValue;
                sensitivityValue.textContent = swingSensitivity.toFixed(1);
                
                // Always refresh swing detection when slider changes
                // This ensures the chart updates even if swings aren't currently visible
                // The detectAndDrawSwings function will check render states internally
                if (chartData && chartData.x.length > 0) {
                    updateChartDisplay();
                }
            }
        });
        
        // Also handle on change event as backup
        sensitivitySlider.addEventListener('change', (e) => {
            const newValue = parseFloat(e.target.value);
            if (!isNaN(newValue)) {
                swingSensitivity = newValue;
                sensitivityValue.textContent = swingSensitivity.toFixed(1);
                if (chartData && chartData.x.length > 0) {
                    updateChartDisplay();
                }
            }
        });
    } else {
        console.warn('Swing sensitivity slider elements not found:', {
            slider: !!sensitivitySlider,
            value: !!sensitivityValue
        });
    }
}

function formatTFKey(tf) {
    // Keep minute 'm' lowercase to avoid confusion with monthly 'M'
    if (tf.endsWith('m') && tf !== '1M') return tf;
    return tf.toUpperCase();
}

async function collectAndExportSwings() {
    const tfs = ['1m','5m','15m','30m','1h','4h','1d','1w','1M'];

    const chartPayload = {
        x: chartData.x,
        open: chartData.open,
        high: chartData.high,
        low: chartData.low,
        close: chartData.close,
        volume: chartData.volume || []
    };

    const swingsByTF = {};

    for (const tf of tfs) {
        try {
            const body = JSON.stringify({ chartData: chartPayload, timeframe: tf, sensitivityFactor: 1.0 });
            const resp = await fetch(`${BACKEND_API_BASE}/api/indicators/swing-detection`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body
            });
            if (!resp.ok) {
                console.warn('Swing detection failed for', tf, resp.statusText);
                continue;
            }
            const data = await resp.json();
            const key = formatTFKey(tf);
            // Backend already provides id, timestamp, type, price - just pass through
            swingsByTF[key] = data || [];
        } catch (e) {
            console.error('Error collecting swings for', tf, e);
        }
    }

    try {
        const resp = await fetch(`${BACKEND_API_BASE}/api/indicators/export-swings`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ swings: swingsByTF })
        });
        if (!resp.ok) {
            console.warn('Export swings failed:', await resp.text());
        } else {
            const result = await resp.json();
            console.log('Swings exported:', result);
        }
    } catch (e) {
        console.error('Export swings request failed:', e);
    }
}

/**
 * Toggle render state for an algorithm
 */
async function toggleRender(algoName) {
    renderStates[algoName] = !renderStates[algoName];
    updateToggleButtonStates();
    
    if (!renderStates[algoName]) {
        clearRender(algoName);
    } else {
        updateChartDisplay();
    }
}


/**
 * Update toggle button visual states
 */
function updateToggleButtonStates() {
    const buttonMap = {
        'swings': 'toggleSwings',
        'macroSwings': 'toggleMacroSwings',
        'microSwings': 'toggleMicroSwings',
        'phases': 'togglePhases',
        'keyLevels': 'toggleKeyLevels',
        'events': 'toggleEvents',
        'volatility': 'toggleVolatility',
        'momentum': 'toggleMomentum',
        'volume': 'toggleVolume',
        'emas': 'toggleEMAs',
        'consolidation': 'toggleConsolidation'
    };
    
    for (const [algo, buttonId] of Object.entries(buttonMap)) {
        const button = document.getElementById(buttonId);
        if (button) {
            if (renderStates[algo]) {
                button.classList.add('active');
            } else {
                button.classList.remove('active');
            }
        }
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
    } else if (algoName === 'swings' || algoName === 'macroSwings' || algoName === 'microSwings') {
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

    // Clear all algorithm overlays first
    g.selectAll('.algorithm-overlay').remove();

    // Create overlay group for algorithm renders
    const overlay = g.append('g').attr('class', 'algorithm-overlay');

    // Call detection functions based on render states (in parallel where possible)
    const promises = [];
    
    if (renderStates.swings || renderStates.macroSwings || renderStates.microSwings) {
        promises.push(detectAndDrawSwings(overlay));
    }
    
    if (renderStates.phases) {
        promises.push(detectAndDrawPhases(overlay));
    }

    if (renderStates.universalStructure) {
        promises.push(detectAndDrawUniversalStructure(overlay));
    }
    
    if (renderStates.keyLevels) {
        promises.push(detectAndDrawKeyLevels(overlay));
    }
    
    if (renderStates.events) {
        promises.push(detectAndDrawEvents(overlay));
    }
    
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
        .style('pointer-events', 'none');

    // Ensure the highlight sits behind candles and overlays
    if (typeof rect.lower === 'function') {
        rect.lower();
    }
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
    symbolSelect.addEventListener('change', async (e) => {
        const wasRunning = isRunning;
        if (wasRunning) stopUpdate();
        currentSymbol = e.target.value;
        if (window.updateChartTitle) window.updateChartTitle();
        await resetChart();
        if (wasRunning) await startUpdate();
    });

    timeframeSelect.addEventListener('change', async (e) => {
        const wasRunning = isRunning;
        if (wasRunning) stopUpdate();
        currentTimeframe = e.target.value;
        if (window.updateChartTitle) window.updateChartTitle();
        await resetChart();
        if (wasRunning) await startUpdate();
    });

    // Narrator toggle
    const narratorToggleBtn = document.getElementById('narratorToggle');
    console.log('🔍 Narrator button found:', narratorToggleBtn);
    if (narratorToggleBtn) {
        narratorToggleBtn.addEventListener('click', async () => {
            console.log('🎯 Narrator button clicked! Current state:', renderStates.narrator);
            console.log('🔍 chartNarrator exists:', !!chartNarrator);
            
            renderStates.narrator = !renderStates.narrator;
            narratorToggleBtn.classList.toggle('active', renderStates.narrator);
            
            if (renderStates.narrator && chartNarrator) {
                // Update narrator's references to current chart state
                chartNarrator.chartData = chartData;
                chartNarrator.xScale = xScale;
                chartNarrator.yScale = yScale;
                console.log('📊 Updated narrator with current chart state');
                
                // Enable macro swings when narrator is activated
                if (!renderStates.macroSwings) {
                    console.log('📊 Enabling macro swings for narrator...');
                    renderStates.macroSwings = true;
                    updateToggleButtonStates();
                    await updateChartDisplay();
                }
                
                // Load narrator analysis
                console.log(`📖 Loading narrator analysis for ${currentSymbol} @ ${currentTimeframe}...`);
                try {
                    const result = await chartNarrator.loadAnalysis(currentSymbol, currentTimeframe, { swingOnly: true });
                    console.log('✅ Narrator activated successfully');
                    console.log('📊 Narrator result:', result);
                    // Trigger server-side scanner summary generation
                    try {
                        console.log('🔁 Requesting server scanner summary...');
                        // Call backend API (not the static live-server)
                        const backendBase = window.__BACKEND_BASE__ || 'http://localhost:8000';
                        const resp = await fetch(`${backendBase}/api/summarize-scanners`, { method: 'POST' });
                        const json = await (resp.ok ? resp.json() : Promise.resolve({ status: 'error', http: resp.status }));
                        console.log('📄 Summarize scanners response:', json);
                        if (json && json.status === 'ok') {
                            // Optionally fetch the generated summary and log first lines
                            try {
                                const sumResp = await fetch(`${backendBase}/backend/chart/summary/sum.txt`);
                                if (sumResp.ok) {
                                    const txt = await sumResp.text();
                                    console.log('📄 sum.txt (head):', txt.split('\n').slice(0,20).join('\n'));
                                } else {
                                    console.warn('Could not fetch sum.txt from server');
                                }
                            } catch (err) {
                                console.warn('Error fetching sum.txt:', err);
                            }
                        }
                    } catch (err) {
                        console.warn('Failed to request scanner summary:', err);
                    }
                } catch (error) {
                    console.error('❌ Failed to activate narrator:', error);
                    console.error('Error stack:', error.stack);
                }
            } else if (!renderStates.narrator && chartNarrator) {
                // Hide narrator UI
                console.log('🚫 Hiding narrator...');
                chartNarrator.hide();
                console.log('Narrator deactivated');
            } else if (!chartNarrator) {
                console.error('❌ chartNarrator is not initialized!');
            }
        });
        console.log('✅ Narrator button event listener attached');
    } else {
        console.error('❌ Narrator button not found in DOM!');
    }

    // Theme toggle
    if (themeToggleBtn) {
        themeToggleBtn.addEventListener('click', toggleTheme);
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
}

/**
 * Listen for narrator events to highlight swings
 */
window.addEventListener('narrator-highlight-swings', (event) => {
    const { indices, timestamps, step, stepIndex } = event.detail;
    console.log(`📍 Narrator event received for step ${stepIndex}:`, step.title);
    console.log('  Indices to highlight:', indices);
    console.log('  Timestamps to highlight (ms):', timestamps);
    console.log('  macroSwings enabled:', renderStates.macroSwings);
    console.log('  detectedMacroSwings available:', !!detectedMacroSwings, 'count:', detectedMacroSwings?.length);
    
    // Make sure macro swings are visible
    if (!renderStates.macroSwings) {
        console.log('  ⚠️ Macro swings not enabled, skipping highlight');
        return;
    }
    
    // Get current macro swings from detected data
    if (!detectedMacroSwings || detectedMacroSwings.length === 0) {
        console.log('  ⚠️ No macro swings available');
        return;
    }
    
    // Ensure g is a d3 selection
    const gSelection = g.select ? g : d3.select(g);
    console.log('  Using d3 selection:', gSelection);
    
    // Call highlight function
    if (typeof window.highlightSwingPoints === 'function') {
        console.log('  ✅ Calling highlightSwingPoints with', detectedMacroSwings.length, 'macro swings...');
        window.highlightSwingPoints(indices, timestamps || [], gSelection, xScale, yScale, chartData, detectedMacroSwings);
    } else {
        console.error('  ❌ highlightSwingPoints function not found on window object');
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
 * Fetch historical candlestick data from Binance
 */
async function fetchHistoricalData(symbol, interval, limit = 5000, startTime = null) {
    try {
        const startTimeMs = startTime ? startTime.getTime() : null;
        let url = `${BINANCE_API_BASE}/klines?symbol=${symbol}&interval=${interval}&limit=${limit}`;
        if (startTimeMs) {
            url += `&startTime=${startTimeMs}`;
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
 * Initialize WebSocket connection for real-time updates
 */
function initializeWebSocket() {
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
    const maxReconnectAttempts = 5;
    const reconnectDelay = 3000;
    
    const connect = () => {
        try {
            websocket = new WebSocket(wsUrl);
            
            websocket.onopen = () => {
                console.log('WebSocket connected to Binance');
                reconnectAttempts = 0;
                if (statusEl) {
                    statusEl.textContent = 'Connected';
                    statusEl.className = 'status running';
                }
                
                if (reconnectTimeout) {
                    clearTimeout(reconnectTimeout);
                    reconnectTimeout = null;
                }
            };
            
            websocket.onmessage = async (event) => {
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
                console.log('WebSocket disconnected', event.code, event.reason);
                
                if (isRunning) {
                    if (event.code !== 1000 && reconnectAttempts < maxReconnectAttempts) {
                        reconnectAttempts++;
                        const delay = reconnectDelay * reconnectAttempts;
                        
                        if (statusEl) {
                            statusEl.textContent = `Reconnecting... (${reconnectAttempts}/${maxReconnectAttempts})`;
                            statusEl.className = 'status stopped';
                        }
                        
                        reconnectTimeout = setTimeout(() => {
                            if (isRunning) {
                                connect();
                            }
                        }, delay);
                    } else {
                        if (statusEl) {
                            statusEl.textContent = 'Disconnected';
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
            const lastCandle = candlestickContainer.selectAll('.candlestick')
                .filter((d, i) => i === lastIndex);
            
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
                console.warn('Last candlestick not found, re-rendering chart');
                // If candlestick not found, do a full render
                renderChart();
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
                const lastCandle = candlestickContainer.selectAll('.candlestick')
                    .filter((d, i) => i === lastIndex);
                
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
    // Handle macro swings separately using macro swing scanner
    // Macro swings use swing points from the next higher timeframe
    if (renderStates.macroSwings) {
        if (typeof detectMacroSwingStructure !== 'function') {
            console.error('Macro swing detection API not loaded.');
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
                
                // Detect macro swings on the higher timeframe data
                const macroSwings = await detectMacroSwingStructure(
                    macroChartData,
                    macroTimeframe,
                    false, // Not a higher TF from the macro TF's perspective
                    swingSensitivity
                );
                
                // Store macro swings for narrator to access
                detectedMacroSwings = macroSwings;
                console.log(`📊 Stored ${detectedMacroSwings.length} macro swings for narrator`);
                
                if (macroSwings.length > 0) {
                    // Use new modular render architecture with orchestrators
                    const orchestrator = isUserRenderMode ? userOrchestrator : adminOrchestrator;

                    if (orchestrator) {
                        console.log(`Rendering macro swings in ${isUserRenderMode ? 'User' : 'Admin'} mode...`);

                        // Render using orchestrator
                        await orchestrator.renderAll({
                            'macro-swings': macroSwings
                        }, {
                            overlay: overlay,
                            xScale: xScale,
                            yScale: yScale,
                            chartData: chartData
                        });

                        console.log(`✅ Macro swings rendered (${macroSwings.length} swings)`);
                    } else {
                        // Fallback to legacy renderers if orchestrators not initialized
                        console.warn('Orchestrators not initialized, falling back to legacy render');
                        if (typeof renderMacroSwingsD3 === 'function') {
                            renderMacroSwingsD3(macroSwings, overlay, xScale, yScale, {
                                showLabels: true,
                                showBOS: true,
                                showCHOCH: true,
                                showLines: true,
                                chartData: chartData
                            });
                        }
                    }
                }
            } catch (error) {
                console.error('Error in macro swing detection:', error);
            }
        }
    }
    
    // Handle micro swings separately using micro swing scanner
    if (renderStates.microSwings) {
        if (typeof detectMicroSwingStructure !== 'function') {
            console.error('Micro swing detection API not loaded.');
        } else {
            try {
                // Detect micro swings on current timeframe data
                const microSwings = await detectMicroSwingStructure(
                    chartData,
                    currentTimeframe,
                    false, // Not a higher TF
                    swingSensitivity
                );
                
                if (microSwings.length > 0) {
                    // Use micro swing renderer if available, otherwise fall back to regular renderer
                    if (typeof renderMicroSwingsD3 === 'function') {
                        renderMicroSwingsD3(microSwings, overlay, xScale, yScale, {
                            showLabels: true,
                            showBOS: true,
                            showCHOCH: true,
                            showLines: true,
                            chartData: chartData // Pass current chart data for rendering alignment
                        });
                    } else if (typeof renderSwingsD3 === 'function') {
                        // Fallback to regular renderer
                        renderSwingsD3(microSwings, overlay, xScale, yScale, {
                            showLabels: true,
                            showBOS: true,
                            showCHOCH: true,
                            showLines: true,
                            chartData: chartData
                        });
                    }
                }
            } catch (error) {
                console.error('Error in micro swing detection:', error);
            }
        }
    }
    
    // Handle regular swings using original scanner
    if (renderStates.swings) {
        if (typeof detectSwingStructure !== 'function' && typeof evaluateSwingsWithQuality !== 'function') {
            console.error('Swing detection API not loaded.');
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
            console.error('Error in swing detection:', error);
            return;
        }
        
        if (detectedSwings.length === 0) return;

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

async function detectAndDrawPhases(overlay) {
    if (!renderStates.phases) return;
    
    if (typeof detectMarketPhases !== 'function') {
        console.error('Phase detection function not loaded.');
        return;
    }

    if (!chartData || chartData.close.length < 5) return;

    try {
        // Fetch EMA and consolidation data if needed
        let storedEMAData = null;
        let storedConsolidationZones = null;
        
        if (typeof calculateEMA === 'function') {
            storedEMAData = await calculateEMA(chartData, {
                length1: 25, length2: 30, source: "close", offset1: 0, offset2: 0
            });
        }
        
        if (typeof calculateConsolidationZones === 'function') {
            storedConsolidationZones = await calculateConsolidationZones(chartData, {
                loopback_period: 14, min_consolidation_length: 5, max_bars_back: 1100
            });
        }
        
        detectedPhases = await detectMarketPhases(chartData, storedEMAData, storedConsolidationZones, {
            verbose: false, smoothing_period: 5, min_phase_length: 3
        });
        
        if (detectedPhases.length === 0) return;
        
        if (typeof renderPhasesD3 === 'function') {
            renderPhasesD3(detectedPhases, chartData, overlay, xScale, yScale, {
                showLabels: true
            });
        }
    } catch (error) {
        console.error('Error in phase detection:', error);
    }
}

async function detectAndDrawUniversalStructure(overlay) {
    if (!renderStates.universalStructure) return;

    if (!universalStructureData) return;

    try {
        // Render phases and events from the stored pipeline data
        if (typeof renderUniversalStructure === 'function') {
            renderUniversalStructure(universalStructureData, chartData, overlay, xScale, yScale, {
                selectedTimeframe: currentTimeframe,
                showSwings: true,
                showEvents: false,
                showPhases: false,
                clearExisting: true
            });
        }
    } catch (err) {
        console.error('Error rendering universal structure:', err);
    }
}

async function detectAndDrawKeyLevels(overlay) {
    // Check if rendering is enabled
    if (!renderStates.keyLevels) {
        return;
    }
    
    if (typeof detectKeyLevels !== 'function') {
        console.error('Key levels detection function not loaded. Make sure indicators-api.js is included.');
        return;
    }

    if (!chartData || !chartData.close || chartData.close.length < 20) {
        return; // Need at least 20 candles for key levels analysis
    }

    try {
        // Detect key levels using Python backend API
        const keyLevelsData = await detectKeyLevels(chartData, {
            timeframe: currentTimeframe || "1h",
            lookback_period: 50,
            consolidation_lookback: 20,
            min_touches: 2,
            price_tolerance: 0.002,
            structural_swing_sensitivity: 1.0,
            consolidation_distance_pct: 0.005
        });

        if (!keyLevelsData || !keyLevelsData.keyLevels) {
            console.log('No key levels data to display');
            return;
        }

        // Check if D3.js key levels rendering function is available
        if (typeof renderKeyLevelsD3 === 'undefined') {
            console.error('D3.js key levels rendering function not loaded. Make sure key-levels-render.js is included.');
            return;
        }

        // Render key levels using D3.js renderer
        const renderResult = renderKeyLevelsD3(
            keyLevelsData,
            chartData,
            overlay,
            xScale,
            yScale,
            {
                showImmediateResistance: true,
                showImmediateSupport: true,
                showStructuralHigh: true,
                showStructuralLow: true,
                showLabels: true,
                lineWidth: 2,
                fontSize: 11
            }
        );

        console.log(`✅ Rendered ${renderResult.count} key levels (Resistance: ${renderResult.immediateResistance}, Support: ${renderResult.immediateSupport}, High: ${renderResult.structuralHigh}, Low: ${renderResult.structuralLow})`);
    } catch (error) {
        console.error('❌ Error detecting/drawing key levels:', error);
    }
}

async function detectAndDrawEvents(overlay) {
    if (!renderStates.events) return;
    
    if (typeof detectEvents !== 'function') {
        console.error('Events detection function not loaded.');
        return;
    }

    if (!chartData || chartData.close.length < 20) return;

    try {
        const eventsData = await detectEvents(chartData, {
            timeframe: currentTimeframe || "1h",
            swing_sensitivity: 1.0,
            structure_break_lookback: 10,
            range_break_attempt_lookback: 5,
            momentum_shift_lookback: 5,
            momentum_threshold: 0.02,
            consolidation_lookback: 20,
            min_consolidation_length: 5,
            price_tolerance: 0.002,
            detect_multiple_range_attempts: false,
            recent_threshold: 3,
            use_volume_for_range_confidence: false
        });
        
        if (!eventsData || !eventsData.eventDetails) {
            console.log('No events data to display');
            return;
        }
        
        if (typeof renderEventsD3 === 'function') {
            const renderResult = renderEventsD3(eventsData, chartData, overlay, xScale, yScale, {
                showStructureBreaks: true,
                showRangeBreakAttempts: true,
                showMomentumShifts: true,
                showLabels: true
            });
            
            console.log(`✅ Rendered ${renderResult.count} events (Structure Breaks: ${renderResult.structureBreaks}, Range Breaks: ${renderResult.rangeBreakAttempts}, Momentum Shifts: ${renderResult.momentumShifts})`);
        }
    } catch (error) {
        console.error('Error in events detection:', error);
    }
}

async function detectAndDrawVolatility(overlay) {
    if (!renderStates.volatility) return;
    
    if (typeof calculateVolatility !== 'function') {
        console.error('Volatility calculation function not loaded.');
        return;
    }

    if (!chartData || chartData.close.length < 20) return;

    try {
        const volatilityResults = await calculateVolatility(chartData, {
            vol_window: 20, atr_window: 14, regime_window: 100,
            compression_threshold: 0.6, expansion_threshold: 1.4, annualization_factor: 252.0
        });
        
        if (!volatilityResults || volatilityResults.length === 0) return;
        
        if (typeof renderVolatilityD3 === 'function') {
            renderVolatilityD3(volatilityResults, chartData, overlay, xScale, yScale);
        }
    } catch (error) {
        console.error('Error in volatility detection:', error);
    }
}

async function detectAndDrawMomentum(overlay) {
    if (!renderStates.momentum) return;
    
    if (typeof calculateMomentum !== 'function') {
        console.error('Momentum calculation function not loaded.');
        return;
    }

    if (!chartData || chartData.close.length < 2) return;

    try {
        const momentumData = await calculateMomentum(chartData, {
            timeframe: currentTimeframe,
            lookback: null  // null = use adaptive lookback based on timeframe
        });
        
        if (!momentumData || momentumData.length === 0) return;
        
        if (typeof renderMomentumD3 === 'function') {
            renderMomentumD3(momentumData, chartData, overlay, xScale, yScale);
        }
    } catch (error) {
        console.error('Error in momentum detection:', error);
    }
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

async function detectAndDrawEMAs(overlay) {
    if (!renderStates.emas) return;
    
    if (typeof calculateEMA !== 'function') {
        console.error('EMA calculation function not loaded.');
        return;
    }

    if (!chartData || chartData.close.length < 2) return;

    try {
        const emaALength = parseInt(document.getElementById('emaALength')?.value || 26);
        const emaBLength = parseInt(document.getElementById('emaBLength')?.value || 15);
        const showEMA_A = document.getElementById('showEMA_A')?.checked !== false;
        const showEMA_B = document.getElementById('showEMA_B')?.checked !== false;
        
        const emaData = await calculateEMA(chartData, {
            length1: emaALength, length2: emaBLength, source: "close", offset1: 0, offset2: 0
        });
        
        if (!emaData || (!emaData.ema1 && !emaData.ema2)) return;
        
        if (typeof renderEMAsD3 === 'function') {
            renderEMAsD3(emaData, chartData, overlay, xScale, yScale, {
                showEMA_A, showEMA_B
            });
        }
    } catch (error) {
        console.error('Error in EMA detection:', error);
    }
}

async function detectAndDrawConsolidation(overlay) {
    if (!renderStates.consolidation) return;

    if (typeof calculateConsolidationZones !== 'function') {
        console.error('Consolidation zones calculation function not loaded.');
        return;
    }

    if (!chartData || chartData.close.length < 5) return;

    try {
        const zonesData = await calculateConsolidationZones(chartData, {
            loopback_period: 14, min_consolidation_length: 5, max_bars_back: 1100
        });

        if (!zonesData || !zonesData.zones || zonesData.zones.length === 0) return;

        if (typeof renderConsolidationD3 === 'function') {
            renderConsolidationD3(zonesData, chartData, overlay, xScale, yScale);
        }
    } catch (error) {
        console.error('Error in consolidation detection:', error);
    }
}

/**
 * Initialize render orchestrators (Admin and User)
 */
function initializeRenderOrchestrators() {
    // No-op: render orchestrators removed from repository.
    adminOrchestrator = null;
    userOrchestrator = null;
}

/**
 * Initialize render mode toggle
 */
function initializeRenderModeToggle() {
    const toggle = document.getElementById('userRenderMode');
    if (!toggle) {
        console.warn('User render mode toggle not found');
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

// Profile Dropdown Toggle for Chart
function initializeProfileDropdown() {
    const profileToggleChart = document.getElementById('profileToggleChart');
    const profileDropdownChart = document.getElementById('profileDropdownChart');
    const profileDropdownContainer = profileToggleChart ? profileToggleChart.closest('.profile-dropdown') : null;

    if (profileToggleChart && profileDropdownChart) {
        profileToggleChart.addEventListener('click', function(e) {
            e.stopPropagation();
            if (profileDropdownContainer) {
                profileDropdownContainer.classList.toggle('active');
            }
        });

        // Close dropdown when clicking outside
        document.addEventListener('click', function(event) {
            if (profileDropdownContainer && !profileDropdownContainer.contains(event.target)) {
                profileDropdownContainer.classList.remove('active');
            }
        });
    }
}

// Initialize orchestrators and toggle when DOM is ready
if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', () => {
        initializeProfileDropdown();
        initializeRenderOrchestrators();
        initializeRenderModeToggle();
    });
} else {
    // DOM already loaded
    initializeProfileDropdown();
    initializeRenderOrchestrators();
    initializeRenderModeToggle();
}

