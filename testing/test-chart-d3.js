/**
 * Real-time Candlestick Dashboard (D3.js Version)
 * Replicates Plotly Dash candlestick functionality using D3.js
 * Based on: https://github.com/ChadThackray/plotly-dash-candlesticks-2022
 * Uses Binance API for real-time data
 */

// Configuration
let currentSymbol = 'BTCUSDT';
let currentTimeframe = '1h';
let isRunning = false;
let updateInterval = null;
let websocket = null;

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

// Store detected phases
let detectedPhases = [];

// Algorithm render toggles - track which renders are enabled
const renderStates = {
    swings: false,
    macroSwings: false,
    microSwings: false,
    phases: false,
    keyLevels: true,  // Default enabled
    events: false,
    volatility: false,
    momentum: false,
    volume: false,
    emas: false,
    consolidation: false
};

// Binance API configuration
const BINANCE_API_BASE = 'https://api.binance.com/api/v3';
const BINANCE_WS_BASE = 'wss://stream.binance.com:9443/ws';

// Timeframe mapping to Binance intervals
const timeframeMap = {
    '1m': '1m',
    '5m': '5m',
    '15m': '15m',
    '1h': '1h',
    '4h': '4h',
    '1d': '1d'
};

// D3.js chart variables
let svg, g, xScale, yScale, xAxis, yAxis, zoomBehavior;
let baseXScale, baseYScale; // Base scales that never change (used for zoom rescaling)
let margin = { top: 70, right: 80, bottom: 60, left: 60 };
let width, height;
let chartWidth, chartHeight;
let currentZoomTransform = d3.zoomIdentity; // Track current zoom state

// DOM Elements
const symbolSelect = document.getElementById('symbolSelect');
const timeframeSelect = document.getElementById('timeframeSelect');
const currentPriceEl = document.getElementById('currentPrice');
const priceChangeEl = document.getElementById('priceChange');
const volumeEl = document.getElementById('volume');
const statusEl = document.getElementById('status');

// Initialize
document.addEventListener('DOMContentLoaded', async () => {
    await initializeChart();
    setupEventListeners();
    initializeRenderToggles();
});

/**
 * Initialize D3.js chart
 */
async function initializeChart() {
    // Get container dimensions
    const container = d3.select('#candlestickChart').node().parentElement;
    width = container.clientWidth;
    height = container.clientHeight;
    chartWidth = width - margin.left - margin.right;
    chartHeight = height - margin.top - margin.bottom;

    // Create SVG
    svg = d3.select('#candlestickChart')
        .attr('width', width)
        .attr('height', height);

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

    // Create zoom behavior
    zoomBehavior = d3.zoom()
        .scaleExtent([0.5, 20])
        .extent([[0, 0], [chartWidth, chartHeight]])
        .on('zoom', handleZoom);

    svg.call(zoomBehavior);

    // Create chart title
    svg.append('text')
        .attr('class', 'chart-title')
        .attr('x', width / 2)
        .attr('y', 30)
        .attr('text-anchor', 'middle')
        .style('font-size', '22px')
        .style('font-weight', '600')
        .style('fill', '#1a1a1a')
        .text(`${currentSymbol} - ${currentTimeframe}`);
    
    // Update title when symbol/timeframe changes
    const updateTitle = () => {
        svg.select('.chart-title').text(`${currentSymbol} - ${currentTimeframe}`);
    };
    
    // Store update function for later use
    window.updateChartTitle = updateTitle;

    // Create grid lines (will be updated in renderChart)
    // Grid lines are created dynamically in renderChart() to match current scale domains

    // Load initial data
    await loadHistoricalData();
}

/**
 * Load historical data and render chart
 */
async function loadHistoricalData() {
    try {
        const interval = timeframeMap[currentTimeframe] || '1h';
        const candles = await fetchHistoricalData(currentSymbol, interval, 5000);
        
        // Convert to chart data format
        chartData = {
            x: candles.map(c => c.timestamp),
            open: candles.map(c => c.open),
            high: candles.map(c => c.high),
            low: candles.map(c => c.low),
            close: candles.map(c => c.close),
            volume: candles.map(c => c.volume)
        };

        // Update price display
        if (chartData.close.length > 0) {
            const lastPrice = chartData.close[chartData.close.length - 1];
            currentPriceEl.textContent = `$${lastPrice.toFixed(2)}`;
            
            if (chartData.close.length > 1) {
                const prevPrice = chartData.close[chartData.close.length - 2];
                const change = ((lastPrice - prevPrice) / prevPrice) * 100;
                priceChangeEl.textContent = `${change >= 0 ? '+' : ''}${change.toFixed(2)}%`;
                priceChangeEl.className = change >= 0 ? 'change positive' : 'change negative';
            }
            
            const lastVolume = chartData.volume[chartData.volume.length - 1];
            volumeEl.textContent = lastVolume.toFixed(2);
        }

        // Render chart
        renderChart();
        
        // Draw algorithm renders if enabled
        await updateChartDisplay();
    } catch (error) {
        console.error('Error loading historical data:', error);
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

    // Update base scales domains (these are the source of truth)
    // For x-axis: use full extent
    baseXScale.domain(d3.extent(data, d => d.timestamp));
    
    // For y-axis: add padding to prevent overflow, but don't extend beyond chart bounds
    const minPrice = d3.min(data, d => d.low);
    const maxPrice = d3.max(data, d => d.high);
    const priceRange = maxPrice - minPrice;
    const padding = priceRange * 0.02; // 2% padding
    
    baseYScale.domain([
        Math.max(0, minPrice - padding), // Don't go below 0 for price
        maxPrice + padding
    ]);
    
    // Apply current zoom transform to base scales to get working scales
    xScale = currentZoomTransform.rescaleX(baseXScale);
    yScale = currentZoomTransform.rescaleY(baseYScale);

    // Update axes
    xAxis.call(d3.axisBottom(xScale)
        .tickFormat(d3.timeFormat('%H:%M\n%b %d')));
    
    yAxis.call(d3.axisRight(yScale)
        .tickFormat(d => `$${d.toFixed(2)}`));

    // Update grid
    g.selectAll('.grid').remove();
    
    // Horizontal grid lines
    const xGrid = g.append('g')
        .attr('class', 'grid')
        .attr('transform', `translate(0,${chartHeight})`)
        .call(d3.axisBottom(xScale).tickSize(-chartHeight).tickFormat(''));
    
    // Style the grid lines
    xGrid.selectAll('line')
        .style('stroke-dasharray', '3,3')
        .style('opacity', 0.3)
        .style('stroke', '#e5e7eb');
    
    // Vertical grid lines
    const yGrid = g.append('g')
        .attr('class', 'grid')
        .call(d3.axisLeft(yScale).tickSize(-chartWidth).tickFormat(''));
    
    // Style the grid lines
    yGrid.selectAll('line')
        .style('stroke-dasharray', '3,3')
        .style('opacity', 0.3)
        .style('stroke', '#e5e7eb');

    // Remove existing candlesticks and container
    g.selectAll('.candlestick-container').remove();
    g.selectAll('.candlestick').remove();
    
    // Remove any existing tooltip elements
    d3.select('body').selectAll('.tooltip').remove();

    // Create candlestick container with clipping to prevent overflow
    const candlestickContainer = g.append('g')
        .attr('class', 'candlestick-container')
        .attr('clip-path', 'url(#chart-clip)');

    // Draw candlesticks
    const candlesticks = candlestickContainer.selectAll('.candlestick')
        .data(data)
        .enter()
        .append('g')
        .attr('class', 'candlestick')
        .attr('transform', d => `translate(${xScale(d.timestamp)},0)`);

    // Draw wicks
    candlesticks.append('line')
        .attr('class', 'wick')
        .attr('y1', d => yScale(Math.max(d.open, d.close)))
        .attr('y2', d => yScale(d.high))
        .attr('stroke', d => d.close >= d.open ? '#10b981' : '#ef4444')
        .attr('stroke-width', 1);

    candlesticks.append('line')
        .attr('class', 'wick')
        .attr('y1', d => yScale(Math.min(d.open, d.close)))
        .attr('y2', d => yScale(d.low))
        .attr('stroke', d => d.close >= d.open ? '#10b981' : '#ef4444')
        .attr('stroke-width', 1);

    // Draw bodies
    // Calculate body width based on visible candle spacing
    // The spacing already accounts for zoom (via xScale), so we just need to use a percentage
    let bodyWidth;
    if (data.length > 1) {
        // Calculate average spacing between consecutive visible candles
        // Sample a few candles to get accurate spacing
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
        
        // Body width is 60-80% of spacing (scales smoothly with zoom)
        // Use a dynamic percentage that increases slightly with zoom for better visibility
        const zoomScale = currentZoomTransform ? currentZoomTransform.k : 1;
        const widthPercentage = 0.6 + (Math.min(zoomScale, 5) - 1) * 0.05; // 60% to 80% based on zoom
        bodyWidth = Math.max(1, Math.min(50, avgSpacing * widthPercentage));
    } else {
        // Fallback for single candle or very few candles
        const zoomScale = currentZoomTransform ? currentZoomTransform.k : 1;
        bodyWidth = Math.max(2, Math.min(50, (chartWidth / Math.max(data.length, 10)) * 0.6 * zoomScale));
    }
    
    candlesticks.append('rect')
        .attr('class', 'body')
        .attr('x', -bodyWidth / 2)
        .attr('y', d => yScale(Math.max(d.open, d.close)))
        .attr('width', bodyWidth)
        .attr('height', d => Math.abs(yScale(d.close) - yScale(d.open)) || 1)
        .attr('fill', d => d.close >= d.open ? '#10b981' : '#ef4444')
        .attr('stroke', d => d.close >= d.open ? '#10b981' : '#ef4444')
        .attr('stroke-width', 1);

    // Add pointer cursor on hover (no tooltip)
    candlesticks.style('cursor', 'pointer');
    
    // Apply cursor to all candlestick elements (body and wicks)
    candlesticks.selectAll('rect, line')
        .style('cursor', 'pointer');
}

/**
 * Handle zoom event
 */
function handleZoom(event) {
    // Store current transform
    currentZoomTransform = event.transform;
    
    // Rescale from base scales (not from already-transformed scales)
    xScale = event.transform.rescaleX(baseXScale);
    yScale = event.transform.rescaleY(baseYScale);
    
    // Re-render chart
    renderChart();
    
    // Re-render algorithm overlays
    updateChartDisplay();
}

/**
 * Zoom in on the chart
 */
function zoomIn() {
    if (!svg || !zoomBehavior || !chartData || chartData.x.length === 0) return;
    
    // Get current transform or use identity
    const currentTransform = currentZoomTransform || d3.zoomIdentity;
    
    // Zoom in by 1.5x
    const newScale = currentTransform.k * 1.5;
    
    // Clamp to max zoom
    const maxZoom = 20;
    const clampedScale = Math.min(newScale, maxZoom);
    
    // Create new transform
    const newTransform = d3.zoomIdentity
        .translate(currentTransform.x, currentTransform.y)
        .scale(clampedScale);
    
    // Apply transform with smooth transition
    svg.transition()
        .duration(300)
        .call(zoomBehavior.transform, newTransform);
}

/**
 * Zoom out on the chart
 */
function zoomOut() {
    if (!svg || !zoomBehavior || !chartData || chartData.x.length === 0) return;
    
    // Get current transform or use identity
    const currentTransform = currentZoomTransform || d3.zoomIdentity;
    
    // Calculate center of current view
    const centerX = chartWidth / 2;
    const centerY = chartHeight / 2;
    
    // Zoom out by 1/1.5
    const newScale = currentTransform.k / 1.5;
    
    // Clamp to min zoom
    const minZoom = 0.5;
    const clampedScale = Math.max(newScale, minZoom);
    
    // Calculate new translate to keep center point fixed
    const scaleDiff = clampedScale / currentTransform.k;
    const newX = centerX - (centerX - currentTransform.x) * scaleDiff;
    const newY = centerY - (centerY - currentTransform.y) * scaleDiff;
    
    // Create new transform
    const newTransform = d3.zoomIdentity
        .translate(newX, newY)
        .scale(clampedScale);
    
    // Apply transform with smooth transition
    svg.transition()
        .duration(300)
        .call(zoomBehavior.transform, newTransform);
}

/**
 * Reset zoom to default
 */
function resetZoom() {
    if (!svg || !zoomBehavior) return;
    
    // Reset to identity transform
    currentZoomTransform = d3.zoomIdentity;
    
    // Apply with smooth transition
    svg.transition()
        .duration(300)
        .call(zoomBehavior.transform, d3.zoomIdentity);
    
    // Re-render chart
    if (chartData && chartData.x.length > 0) {
        renderChart();
        updateChartDisplay();
    }
}

/**
 * Initialize render toggle buttons
 */
function initializeRenderToggles() {
    updateToggleButtonStates();
    
    document.getElementById('toggleSwings').addEventListener('click', () => toggleRender('swings'));
    document.getElementById('toggleMacroSwings').addEventListener('click', () => toggleRender('macroSwings'));
    document.getElementById('toggleMicroSwings').addEventListener('click', () => toggleRender('microSwings'));
    document.getElementById('togglePhases').addEventListener('click', () => toggleRender('phases'));
    document.getElementById('toggleKeyLevels').addEventListener('click', () => toggleRender('keyLevels'));
    document.getElementById('toggleEvents').addEventListener('click', () => toggleRender('events'));
    document.getElementById('toggleVolatility').addEventListener('click', () => toggleRender('volatility'));
    document.getElementById('toggleMomentum').addEventListener('click', () => toggleRender('momentum'));
    document.getElementById('toggleVolume').addEventListener('click', () => toggleRender('volume'));
    document.getElementById('toggleEMAs').addEventListener('click', () => toggleRender('emas'));
    document.getElementById('toggleConsolidation').addEventListener('click', () => toggleRender('consolidation'));
}

/**
 * Toggle render state for an algorithm
 */
function toggleRender(algoName) {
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
    
    // Re-render chart
    renderChart();
}

/**
 * Update chart display with all enabled algorithm renders
 */
async function updateChartDisplay() {
    if (!chartData || chartData.x.length === 0) return;

    // Clear all algorithm overlays first
    g.selectAll('.algorithm-overlay').remove();

    // Create overlay group for algorithm renders
    const overlay = g.append('g').attr('class', 'algorithm-overlay');

    // Call detection functions based on render states
    if (renderStates.swings || renderStates.macroSwings || renderStates.microSwings) {
        await detectAndDrawSwings(overlay);
    }
    
    if (renderStates.phases) {
        await detectAndDrawPhases(overlay);
    }
    
    if (renderStates.keyLevels) {
        await detectAndDrawKeyLevels(overlay);
    }
    
    if (renderStates.events) {
        await detectAndDrawEvents(overlay);
    }
    
    if (renderStates.volatility) {
        await detectAndDrawVolatility(overlay);
    }
    
    if (renderStates.momentum) {
        await detectAndDrawMomentum(overlay);
    }
    
    if (renderStates.volume) {
        await detectAndDrawVolume(overlay);
    }
    
    if (renderStates.emas) {
        await detectAndDrawEMAs(overlay);
    }
    
    if (renderStates.consolidation) {
        await detectAndDrawConsolidation(overlay);
    }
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

    // Start/Stop, Reset, and Zoom buttons removed from UI
    // Zoom still works via mouse wheel/gestures
}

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
        const response = await fetch(url);
        
        if (!response.ok) {
            throw new Error(`HTTP error! status: ${response.status}`);
        }
        
        const data = await response.json();
        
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
    
    let reconnectTimeout = null;
    let reconnectAttempts = 0;
    const maxReconnectAttempts = 5;
    const reconnectDelay = 3000;
    
    const connect = () => {
        try {
            websocket = new WebSocket(wsUrl);
            
            websocket.onopen = () => {
                console.log('WebSocket connected to Binance');
                reconnectAttempts = 0;
                statusEl.textContent = 'Connected';
                statusEl.className = 'status running';
                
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
                        
                        if (kline.x) {
                            const candle = {
                                timestamp: new Date(kline.t),
                                open: parseFloat(kline.o),
                                high: parseFloat(kline.h),
                                low: parseFloat(kline.l),
                                close: parseFloat(kline.c),
                                volume: parseFloat(kline.v)
                            };
                            
                            await addCandleToChart(candle);
                        } else {
                            const currentCandle = {
                                timestamp: new Date(kline.t),
                                open: parseFloat(kline.o),
                                high: parseFloat(kline.h),
                                low: parseFloat(kline.l),
                                close: parseFloat(kline.c),
                                volume: parseFloat(kline.v)
                            };
                            
                            await updateCurrentCandle(currentCandle);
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
                        
                        statusEl.textContent = `Reconnecting... (${reconnectAttempts}/${maxReconnectAttempts})`;
                        statusEl.className = 'status stopped';
                        
                        reconnectTimeout = setTimeout(() => {
                            if (isRunning) {
                                connect();
                            }
                        }, delay);
                    } else {
                        statusEl.textContent = 'Disconnected';
                        statusEl.className = 'status stopped';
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
    currentPriceEl.textContent = `$${lastPrice.toFixed(2)}`;
    
    if (chartData.close.length > 1) {
        const prevPrice = chartData.close[chartData.close.length - 2];
        const change = ((lastPrice - prevPrice) / prevPrice) * 100;
        priceChangeEl.textContent = `${change >= 0 ? '+' : ''}${change.toFixed(2)}%`;
        priceChangeEl.className = change >= 0 ? 'change positive' : 'change negative';
    }
    
    const lastVolume = chartData.volume[chartData.volume.length - 1];
    volumeEl.textContent = lastVolume.toFixed(2);
    
    // Re-render chart
    renderChart();
    await updateChartDisplay();
}

/**
 * Update current (open) candle
 */
async function updateCurrentCandle(candle) {
    const lastIndex = chartData.x.length - 1;
    
    if (lastIndex >= 0) {
        const lastTimestamp = chartData.x[lastIndex];
        
        // Check if this is the current candle
        if (lastTimestamp.getTime() === candle.timestamp.getTime()) {
            chartData.high[lastIndex] = Math.max(chartData.high[lastIndex], candle.high);
            chartData.low[lastIndex] = Math.min(chartData.low[lastIndex], candle.low);
            chartData.close[lastIndex] = candle.close;
            chartData.volume[lastIndex] = candle.volume;
            
            // Update price display
            const lastPrice = chartData.close[lastIndex];
            currentPriceEl.textContent = `$${lastPrice.toFixed(2)}`;
            
            // Re-render chart
            renderChart();
        }
    }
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
        statusEl.textContent = 'Starting...';
        statusEl.className = 'status running';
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
    
    if (websocket) {
        websocket.onclose = null;
        websocket.close();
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
    
    // Reset zoom
    if (svg && zoomBehavior) {
        currentZoomTransform = d3.zoomIdentity;
        svg.transition().call(zoomBehavior.transform, d3.zoomIdentity);
    }
    
    await loadHistoricalData();
}

// Placeholder functions for algorithm detection (to be implemented)
async function detectAndDrawSwings(overlay) {
    if (!renderStates.swings && !renderStates.macroSwings && !renderStates.microSwings) {
        return;
    }
    
    if (typeof detectSwingStructure !== 'function' && typeof evaluateSwingsWithQuality !== 'function') {
        console.error('Swing detection API not loaded.');
        return;
    }

    const isHigherTF = currentTimeframe === '4h' || currentTimeframe === '1d';
    
    try {
        if (typeof evaluateSwingsWithQuality === 'function') {
            detectedSwings = await evaluateSwingsWithQuality(chartData, currentTimeframe, isHigherTF);
        } else {
            detectedSwings = await detectSwingStructure(chartData, currentTimeframe, isHigherTF);
        }
    } catch (error) {
        console.error('Error in swing detection:', error);
        return;
    }
    
    if (detectedSwings.length === 0) return;

    // Filter swings
    let swingsToRender = detectedSwings;
    if (!renderStates.swings) {
        swingsToRender = [];
        if (renderStates.macroSwings) {
            swingsToRender.push(...detectedSwings.filter(s => s.swingType === 'macro'));
        }
        if (renderStates.microSwings) {
            swingsToRender.push(...detectedSwings.filter(s => s.swingType === 'micro'));
        }
    }

    if (swingsToRender.length === 0) return;

    if (typeof renderSwingsD3 === 'function') {
        renderSwingsD3(swingsToRender, overlay, xScale, yScale, {
            showLabels: true,
            showBOS: true,
            showCHOCH: true,
            showLines: true,
            showQualityScores: true
        });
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
            console.error('D3.js key levels rendering function not loaded. Make sure key-levels-detection-d3.js is included.');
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
            lookback_period: 50
        });
        
        if (!eventsData || !eventsData.events || eventsData.events.length === 0) return;
        
        if (typeof renderEventsD3 === 'function') {
            renderEventsD3(eventsData, chartData, overlay, xScale, yScale, {
                showLabels: true
            });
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
            lookback: 14, smoothing_period: 3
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
    
    if (typeof detectVolume !== 'function') {
        console.error('Volume detection function not loaded.');
        return;
    }

    if (!chartData || chartData.close.length < 2 || !chartData.volume) return;

    try {
        const volumeData = await detectVolume(chartData, {
            lookback: 5, use_adaptive_thresholds: true, min_score: 0.3, min_volume_ratio: 1.2
        });
        
        if (!volumeData || volumeData.length === 0) return;
        
        if (typeof renderVolumeD3 === 'function') {
            renderVolumeD3(volumeData, chartData, overlay, xScale, yScale, {
                showLabels: true
            });
        }
    } catch (error) {
        console.error('Error in volume detection:', error);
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

