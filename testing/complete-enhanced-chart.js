/**
 * COMPLETE ENHANCED TRADING CHART
 * Combines original functionality with new TradingView features
 * This is a complete working implementation - copy-paste ready!
 */

// ============================================
// CONFIGURATION & STATE
// ============================================

const CONFIG = {
    BINANCE_API: 'https://api.binance.com/api/v3',
    BINANCE_WS: 'wss://stream.binance.com:9443/ws',
    VIEWPORT_MARGIN: 0.05,
    CANDLE_MIN_WIDTH: 2,
    CANDLE_MAX_WIDTH: 20
};

// Global state
let currentSymbol = 'BTCUSDT';
let currentTimeframe = '1h';
let isRunning = false;
let updateInterval = null;
let websocket = null;
let reconnectTimeout = null;

// Chart data
let chartData = {
    x: [],
    open: [],
    high: [],
    low: [],
    close: [],
    volume: []
};

// Algorithm data
let detectedSwings = [];
let detectedPhases = [];
let emaData = null;

// Render states
const renderStates = {
    swings: false,
    macroSwings: false,
    microSwings: false,
    phases: false,
    keyLevels: false,
    events: false,
    volatility: false,
    momentum: false,
    volume: false,
    emas: false,
    consolidation: false
};

// Drawing tools
let currentTool = 'cursor';
let drawings = [];
let drawingInProgress = null;

// Alerts
let alerts = [];

// Chart dimensions and scales
let margin = { top: 20, right: 80, bottom: 40, left: 60 };
let width, height, chartWidth, chartHeight;
let svg, g, chartGroup, overlayGroup, xAxisGroup, yAxisGroup;
let xScale, yScale, baseXScale, baseYScale;
let xAxis, yAxis, zoomBehavior;
let currentZoomTransform = d3.zoomIdentity;

// Crosshair elements
let crosshairGroup, vLine, hLine;
let crosshairEnabled = true;

// ============================================
// INITIALIZATION
// ============================================

document.addEventListener('DOMContentLoaded', function() {
    console.log('🚀 Starting Enhanced Chart...');
    
    // Initialize UI controls
    initializeControls();
    
    // Initialize chart
    initializeChart();
    
    // Load initial data
    loadHistoricalData().then(() => {
        console.log('✅ Initial data loaded');
        renderChart();
        hideLoading();
        
        // Initialize enhancements
        initializeEnhancements();
    }).catch(error => {
        console.error('❌ Failed to load data:', error);
        hideLoading();
        showToast('Failed to load chart data', 'error');
    });
});

function hideLoading() {
    const loading = document.getElementById('loadingOverlay');
    if (loading) loading.classList.add('hidden');
}

function showLoading() {
    const loading = document.getElementById('loadingOverlay');
    if (loading) loading.classList.remove('hidden');
}

// ============================================
// CHART INITIALIZATION
// ============================================

function initializeChart() {
    console.log('Initializing chart...');
    
    // Get dimensions
    const container = document.getElementById('chartCanvas');
    const rect = container.getBoundingClientRect();
    width = rect.width - margin.left - margin.right;
    height = rect.height - margin.top - margin.bottom;
    
    // Create SVG
    svg = d3.select('#candlestickChart')
        .attr('width', width + margin.left + margin.right)
        .attr('height', height + margin.top + margin.bottom);
    
    // Clear existing content
    svg.selectAll('*').remove();
    
    // Main group
    g = svg.append('g')
        .attr('transform', `translate(${margin.left},${margin.top})`);
    
    // Chart group for candles
    chartGroup = g.append('g').attr('class', 'chart-group');
    
    // Overlay group for indicators
    overlayGroup = g.append('g').attr('class', 'overlay-group');
    
    // Axis groups
    xAxisGroup = g.append('g')
        .attr('class', 'x-axis')
        .attr('transform', `translate(0,${height})`);
    
    yAxisGroup = g.append('g')
        .attr('class', 'y-axis')
        .attr('transform', `translate(${width},0)`);
    
    // Initialize scales
    baseXScale = d3.scaleTime().range([0, width]);
    baseYScale = d3.scaleLinear().range([height, 0]);
    
    xScale = baseXScale;
    yScale = baseYScale;
    
    // Create axes
    xAxis = d3.axisBottom(xScale).ticks(8);
    yAxis = d3.axisRight(yScale).ticks(10);
    
    // Setup zoom behavior
    zoomBehavior = d3.zoom()
        .scaleExtent([0.5, 20])
        .extent([[0, 0], [width, height]])
        .translateExtent([[-width * 2, -Infinity], [width * 3, Infinity]])
        .on('zoom', handleZoom);
    
    svg.call(zoomBehavior);
    
    // Initialize crosshair
    initializeCrosshair();
    
    // Initialize current price line
    initializeCurrentPriceLine();
    
    console.log('✅ Chart initialized');
}

function handleZoom(event) {
    currentZoomTransform = event.transform;
    
    // Update scales
    xScale = currentZoomTransform.rescaleX(baseXScale);
    
    // Update axes
    xAxisGroup.call(xAxis.scale(xScale));
    
    // Re-render chart
    renderChart();
    
    // Update status
    updateZoomLevel();
}

function updateZoomLevel() {
    const zoomLevel = currentZoomTransform.k.toFixed(1);
    const zoomEl = document.getElementById('zoomLevel');
    if (zoomEl) zoomEl.textContent = zoomLevel + 'x';
}

// ============================================
// DATA LOADING
// ============================================

async function loadHistoricalData() {
    console.log(`Loading ${currentSymbol} ${currentTimeframe} data...`);
    showLoading();
    
    try {
        const timeframeMap = {
            '1m': '1m', '5m': '5m', '15m': '15m',
            '1h': '1h', '4h': '4h', '1d': '1d'
        };
        
        const interval = timeframeMap[currentTimeframe];
        const limit = 500;
        
        const url = `${CONFIG.BINANCE_API}/klines?symbol=${currentSymbol}&interval=${interval}&limit=${limit}`;
        
        const response = await fetch(url);
        if (!response.ok) throw new Error('Failed to fetch data');
        
        const data = await response.json();
        
        // Parse data
        chartData = {
            x: data.map(d => new Date(d[0])),
            open: data.map(d => parseFloat(d[1])),
            high: data.map(d => parseFloat(d[2])),
            low: data.map(d => parseFloat(d[3])),
            close: data.map(d => parseFloat(d[4])),
            volume: data.map(d => parseFloat(d[5]))
        };
        
        console.log(`✅ Loaded ${chartData.x.length} candles`);
        
        // Update scales
        updateScales();
        
        // Run algorithms if enabled
        await runAlgorithms();
        
        return chartData;
        
    } catch (error) {
        console.error('Error loading data:', error);
        throw error;
    }
}

function updateScales() {
    if (chartData.x.length === 0) return;
    
    // X scale domain
    const xDomain = [chartData.x[0], chartData.x[chartData.x.length - 1]];
    baseXScale.domain(xDomain);
    xScale = currentZoomTransform.rescaleX(baseXScale);
    
    // Y scale domain
    const yMin = d3.min(chartData.low);
    const yMax = d3.max(chartData.high);
    const yPadding = (yMax - yMin) * 0.1;
    baseYScale.domain([yMin - yPadding, yMax + yPadding]);
    yScale = baseYScale;
    
    // Update axes
    xAxisGroup.call(xAxis.scale(xScale));
    yAxisGroup.call(yAxis.scale(yScale));
}

async function runAlgorithms() {
    console.log('Running algorithms...');
    
    try {
        // Call your indicator API
        if (typeof detectAlgorithms === 'function') {
            const results = await detectAlgorithms(chartData, currentTimeframe);
            
            if (results.swings) detectedSwings = results.swings;
            if (results.phases) detectedPhases = results.phases;
            if (results.emas) emaData = results.emas;
            
            console.log('✅ Algorithms complete');
        }
    } catch (error) {
        console.error('Algorithm error:', error);
    }
}

// ============================================
// CHART RENDERING WITH VIEWPORT CULLING
// ============================================

function renderChart() {
    if (chartData.x.length === 0) return;
    
    // Clear chart
    chartGroup.selectAll('*').remove();
    overlayGroup.selectAll('.drawing').remove();
    
    // Get visible candles (VIEWPORT CULLING!)
    const visibleIndices = getVisibleCandleIndices();
    
    console.log(`Rendering ${visibleIndices.length} of ${chartData.x.length} candles`);
    
    // Update status
    const candleCount = document.getElementById('candleCount');
    const visibleCount = document.getElementById('visibleCount');
    if (candleCount) candleCount.textContent = chartData.x.length;
    if (visibleCount) visibleCount.textContent = visibleIndices.length;
    
    // Render candles (only visible ones!)
    visibleIndices.forEach(i => drawCandle(i));
    
    // Render indicators
    renderIndicators();
    
    // Render drawings
    renderDrawings();
    
    // Update current price line
    updateCurrentPriceLine();
    
    // Update timestamp
    const lastUpdate = document.getElementById('lastUpdate');
    if (lastUpdate) {
        const now = new Date();
        lastUpdate.textContent = now.toLocaleTimeString();
    }
}

function getVisibleCandleIndices() {
    const xDomain = xScale.domain();
    const margin = CONFIG.VIEWPORT_MARGIN;
    
    const timeRange = xDomain[1].getTime() - xDomain[0].getTime();
    const xMin = new Date(xDomain[0].getTime() - timeRange * margin);
    const xMax = new Date(xDomain[1].getTime() + timeRange * margin);
    
    const indices = [];
    for (let i = 0; i < chartData.x.length; i++) {
        const timestamp = chartData.x[i];
        if (timestamp >= xMin && timestamp <= xMax) {
            indices.push(i);
        }
    }
    
    return indices;
}

function drawCandle(index) {
    const timestamp = chartData.x[index];
    const open = chartData.open[index];
    const high = chartData.high[index];
    const low = chartData.low[index];
    const close = chartData.close[index];
    
    const x = xScale(timestamp);
    const isUp = close >= open;
    
    // Calculate candle width
    const nextTimestamp = index < chartData.x.length - 1 
        ? chartData.x[index + 1] 
        : new Date(timestamp.getTime() + 3600000);
    
    const candleWidth = Math.max(
        CONFIG.CANDLE_MIN_WIDTH,
        Math.min(CONFIG.CANDLE_MAX_WIDTH, Math.abs(xScale(nextTimestamp) - x) * 0.8)
    );
    
    const candleGroup = chartGroup.append('g')
        .attr('class', 'candle-group')
        .attr('data-index', index);
    
    // Get colors from CSS variables
    const upColor = getComputedStyle(document.documentElement).getPropertyValue('--candle-up').trim() || '#089981';
    const downColor = getComputedStyle(document.documentElement).getPropertyValue('--candle-down').trim() || '#f23645';
    const color = isUp ? upColor : downColor;
    
    // Wick
    candleGroup.append('line')
        .attr('class', 'candle-wick')
        .attr('x1', x)
        .attr('x2', x)
        .attr('y1', yScale(high))
        .attr('y2', yScale(low))
        .attr('stroke', color)
        .attr('stroke-width', Math.max(1, candleWidth * 0.1));
    
    // Body
    const bodyTop = Math.min(yScale(open), yScale(close));
    const bodyHeight = Math.abs(yScale(close) - yScale(open));
    
    candleGroup.append('rect')
        .attr('class', 'candle-body')
        .attr('x', x - candleWidth / 2)
        .attr('y', bodyTop)
        .attr('width', candleWidth)
        .attr('height', Math.max(1, bodyHeight))
        .attr('fill', isUp ? color : 'transparent')
        .attr('stroke', color)
        .attr('stroke-width', 1);
}

// ============================================
// INDICATOR RENDERING
// ============================================

function renderIndicators() {
    // Render EMAs
    if (renderStates.emas && emaData) {
        if (typeof renderEMAsD3 === 'function') {
            renderEMAsD3(emaData, chartData, overlayGroup, xScale, yScale);
        }
    }
    
    // Render Swings
    if (renderStates.swings && detectedSwings.length > 0) {
        if (typeof renderSwingsD3Enhanced === 'function') {
            renderSwingsD3Enhanced(detectedSwings, chartData, overlayGroup, xScale, yScale);
        }
    }
    
    // Render Phases
    if (renderStates.phases && detectedPhases.length > 0) {
        if (typeof renderPhasesD3 === 'function') {
            renderPhasesD3(detectedPhases, chartData, overlayGroup, xScale, yScale);
        }
    }
    
    // Add more indicator renders as needed
}

// ============================================
// CROSSHAIR
// ============================================

function initializeCrosshair() {
    crosshairGroup = overlayGroup.append('g')
        .attr('class', 'crosshair')
        .style('display', 'none');
    
    vLine = crosshairGroup.append('line')
        .attr('class', 'crosshair-line')
        .attr('y1', 0)
        .attr('y2', height);
    
    hLine = crosshairGroup.append('line')
        .attr('class', 'crosshair-line')
        .attr('x1', 0)
        .attr('x2', width);
    
    svg.on('mousemove', handleCrosshairMove);
    svg.on('mouseleave', handleCrosshairLeave);
}

function handleCrosshairMove(event) {
    if (!crosshairEnabled) return;
    
    const [mx, my] = d3.pointer(event, g.node());
    
    // Check if mouse is within chart bounds
    if (mx < 0 || mx > width || my < 0 || my > height) {
        handleCrosshairLeave();
        return;
    }
    
    vLine.attr('x1', mx).attr('x2', mx);
    hLine.attr('y1', my).attr('y2', my);
    
    const timestamp = xScale.invert(mx);
    const nearestCandle = findNearestCandle(timestamp);
    
    if (nearestCandle) {
        updateCrosshairInfo(nearestCandle);
        document.getElementById('crosshairInfo').classList.add('visible');
    }
    
    crosshairGroup.style('display', null);
}

function handleCrosshairLeave() {
    crosshairGroup.style('display', 'none');
    document.getElementById('crosshairInfo').classList.remove('visible');
}

function findNearestCandle(timestamp) {
    let nearestIndex = 0;
    let minDiff = Infinity;
    
    for (let i = 0; i < chartData.x.length; i++) {
        const diff = Math.abs(chartData.x[i] - timestamp);
        if (diff < minDiff) {
            minDiff = diff;
            nearestIndex = i;
        }
    }
    
    if (nearestIndex >= 0 && nearestIndex < chartData.x.length) {
        return {
            index: nearestIndex,
            timestamp: chartData.x[nearestIndex],
            open: chartData.open[nearestIndex],
            high: chartData.high[nearestIndex],
            low: chartData.low[nearestIndex],
            close: chartData.close[nearestIndex],
            volume: chartData.volume[nearestIndex]
        };
    }
    
    return null;
}

function updateCrosshairInfo(candle) {
    const change = candle.close - candle.open;
    const changePercent = (change / candle.open * 100).toFixed(2);
    const isPositive = change >= 0;
    
    document.getElementById('crosshairTime').textContent = formatTime(candle.timestamp);
    document.getElementById('crosshairOpen').textContent = candle.open.toFixed(2);
    document.getElementById('crosshairHigh').textContent = candle.high.toFixed(2);
    document.getElementById('crosshairLow').textContent = candle.low.toFixed(2);
    document.getElementById('crosshairClose').textContent = candle.close.toFixed(2);
    document.getElementById('crosshairVolume').textContent = formatVolume(candle.volume);
    
    const changeEl = document.getElementById('crosshairChange');
    changeEl.textContent = `${isPositive ? '+' : ''}${change.toFixed(2)} (${changePercent}%)`;
    changeEl.style.color = isPositive ? 'var(--candle-up)' : 'var(--candle-down)';
}

function formatTime(date) {
    const hours = date.getHours().toString().padStart(2, '0');
    const minutes = date.getMinutes().toString().padStart(2, '0');
    const month = (date.getMonth() + 1).toString().padStart(2, '0');
    const day = date.getDate().toString().padStart(2, '0');
    return `${month}/${day} ${hours}:${minutes}`;
}

function formatVolume(volume) {
    if (volume >= 1e9) return (volume / 1e9).toFixed(2) + 'B';
    if (volume >= 1e6) return (volume / 1e6).toFixed(2) + 'M';
    if (volume >= 1e3) return (volume / 1e3).toFixed(2) + 'K';
    return volume.toFixed(0);
}

// ============================================
// CURRENT PRICE LINE
// ============================================

let currentPriceLineGroup;

function initializeCurrentPriceLine() {
    currentPriceLineGroup = overlayGroup.append('g')
        .attr('class', 'current-price-group');
    
    currentPriceLineGroup.append('line')
        .attr('class', 'current-price-line')
        .attr('x1', 0)
        .attr('x2', width);
    
    const labelGroup = currentPriceLineGroup.append('g')
        .attr('class', 'price-label-group');
    
    labelGroup.append('rect')
        .attr('class', 'price-label-bg')
        .attr('width', 70)
        .attr('height', 20)
        .attr('rx', 3)
        .attr('fill', 'var(--blue)');
    
    labelGroup.append('text')
        .attr('class', 'price-label')
        .attr('x', 35)
        .attr('y', 13)
        .attr('text-anchor', 'middle')
        .attr('fill', 'white')
        .attr('font-size', '11px')
        .attr('font-weight', 'bold');
}

function updateCurrentPriceLine() {
    if (chartData.close.length === 0) return;
    
    const currentPrice = chartData.close[chartData.close.length - 1];
    const y = yScale(currentPrice);
    
    currentPriceLineGroup.select('.current-price-line')
        .attr('y1', y)
        .attr('y2', y);
    
    currentPriceLineGroup.select('.price-label-group')
        .attr('transform', `translate(${width - 75}, ${y - 10})`);
    
    currentPriceLineGroup.select('.price-label')
        .text(currentPrice.toFixed(2));
    
    // Update header
    const priceEl = document.getElementById('currentPrice');
    if (priceEl) priceEl.textContent = '$' + currentPrice.toFixed(2);
    
    // Update change
    if (chartData.close.length >= 2) {
        const prevPrice = chartData.close[chartData.close.length - 2];
        const change = currentPrice - prevPrice;
        const changePercent = (change / prevPrice * 100).toFixed(2);
        const isPositive = change >= 0;
        
        const changeEl = document.getElementById('priceChange');
        if (changeEl) {
            changeEl.textContent = `${isPositive ? '+' : ''}${changePercent}%`;
            changeEl.className = `price-change ${isPositive ? 'positive' : 'negative'}`;
        }
    }
}

// ============================================
// UI CONTROLS
// ============================================

function initializeControls() {
    console.log('Initializing controls...');
    
    // Symbol selector
    const symbolSelect = document.getElementById('symbolSelect');
    if (symbolSelect) {
        symbolSelect.value = currentSymbol;
        symbolSelect.addEventListener('change', (e) => {
            currentSymbol = e.target.value;
            document.getElementById('symbolDisplay').textContent = currentSymbol;
            loadHistoricalData().then(() => renderChart());
        });
    }
    
    // Timeframe selector
    const timeframeSelect = document.getElementById('timeframeSelect');
    if (timeframeSelect) {
        timeframeSelect.value = currentTimeframe;
        timeframeSelect.addEventListener('change', (e) => {
            currentTimeframe = e.target.value;
            loadHistoricalData().then(() => renderChart());
        });
    }
    
    // Zoom controls
    document.getElementById('zoomInBtn')?.addEventListener('click', zoomIn);
    document.getElementById('zoomOutBtn')?.addEventListener('click', zoomOut);
    document.getElementById('resetZoomBtn')?.addEventListener('click', resetZoom);
    
    // Algorithm toggles
    document.querySelectorAll('[data-algo]').forEach(btn => {
        btn.addEventListener('click', () => {
            const algo = btn.getAttribute('data-algo');
            renderStates[algo] = !renderStates[algo];
            btn.classList.toggle('active');
            renderChart();
        });
    });
    
    // Theme toggle
    document.getElementById('themeToggle')?.addEventListener('click', toggleTheme);
    
    // Crosshair toggle
    document.getElementById('crosshairEnabled')?.addEventListener('change', (e) => {
        crosshairEnabled = e.target.checked;
        if (!crosshairEnabled) {
            crosshairGroup.style('display', 'none');
            document.getElementById('crosshairInfo').classList.remove('visible');
        }
    });
    
    // Drawing tools
    document.querySelectorAll('.tool-btn').forEach(btn => {
        btn.addEventListener('click', () => {
            const tool = btn.getAttribute('data-tool');
            setDrawingTool(tool);
        });
    });
    
    document.getElementById('clearDrawings')?.addEventListener('click', clearAllDrawings);
    
    // Export
    document.getElementById('exportPNG')?.addEventListener('click', () => exportChart('png'));
    document.getElementById('exportCSV')?.addEventListener('click', () => exportChart('csv'));
    
    // Dropdown toggle
    document.getElementById('moreActions')?.addEventListener('click', () => {
        document.getElementById('actionsMenu')?.classList.toggle('show');
    });
    
    // Close dropdown when clicking outside
    document.addEventListener('click', (e) => {
        if (!e.target.closest('.dropdown-toggle')) {
            document.querySelectorAll('.dropdown-menu').forEach(menu => {
                menu.classList.remove('show');
            });
        }
    });
    
    // Keyboard shortcuts
    document.addEventListener('keydown', handleKeyPress);
    
    console.log('✅ Controls initialized');
}

function zoomIn() {
    svg.transition().duration(300).call(zoomBehavior.scaleBy, 1.5);
}

function zoomOut() {
    svg.transition().duration(300).call(zoomBehavior.scaleBy, 0.67);
}

function resetZoom() {
    svg.transition().duration(300).call(zoomBehavior.transform, d3.zoomIdentity);
}

function toggleTheme() {
    const currentTheme = document.documentElement.getAttribute('data-theme') || 'light';
    const newTheme = currentTheme === 'light' ? 'dark' : 'light';
    document.documentElement.setAttribute('data-theme', newTheme);
    localStorage.setItem('chartTheme', newTheme);
    renderChart();
}

function handleKeyPress(e) {
    if (e.target.tagName === 'INPUT' || e.target.tagName === 'TEXTAREA') return;
    
    const shortcuts = {
        'Escape': () => setDrawingTool('cursor'),
        'l': () => setDrawingTool('line'),
        'h': () => setDrawingTool('horizontal'),
        'v': () => setDrawingTool('vertical'),
        'r': () => setDrawingTool('rectangle'),
        '+': () => zoomIn(),
        '=': () => zoomIn(),
        '-': () => zoomOut(),
        '0': () => resetZoom(),
        'c': () => {
            crosshairEnabled = !crosshairEnabled;
            document.getElementById('crosshairEnabled').checked = crosshairEnabled;
        }
    };
    
    const handler = shortcuts[e.key.toLowerCase()] || shortcuts[e.key];
    if (handler) {
        e.preventDefault();
        handler();
    }
}

// ============================================
// DRAWING TOOLS
// ============================================

function setDrawingTool(tool) {
    currentTool = tool;
    
    document.querySelectorAll('.tool-btn').forEach(btn => {
        btn.classList.toggle('active', btn.getAttribute('data-tool') === tool);
    });
    
    if (tool === 'cursor') {
        svg.style('cursor', 'default');
        svg.on('click.drawing', null);
    } else {
        svg.style('cursor', 'crosshair');
        svg.on('click.drawing', handleDrawingClick);
    }
}

function handleDrawingClick(event) {
    const [x, y] = d3.pointer(event, g.node());
    
    if (!drawingInProgress) {
        drawingInProgress = {
            tool: currentTool,
            startX: x,
            startY: y,
            startTime: xScale.invert(x),
            startPrice: yScale.invert(y)
        };
    } else {
        const drawing = {
            ...drawingInProgress,
            endX: x,
            endY: y,
            endTime: xScale.invert(x),
            endPrice: yScale.invert(y),
            id: Date.now()
        };
        
        drawings.push(drawing);
        drawingInProgress = null;
        
        renderChart();
        setDrawingTool('cursor');
        showToast('Drawing added', 'success');
    }
}

function renderDrawings() {
    overlayGroup.selectAll('.drawing').remove();
    
    drawings.forEach(drawing => {
        const x1 = xScale(drawing.startTime);
        const y1 = yScale(drawing.startPrice);
        const x2 = xScale(drawing.endTime);
        const y2 = yScale(drawing.endPrice);
        
        if (drawing.tool === 'line') {
            overlayGroup.append('line')
                .attr('class', 'drawing drawing-line')
                .attr('x1', x1).attr('y1', y1)
                .attr('x2', x2).attr('y2', y2);
        } else if (drawing.tool === 'horizontal') {
            overlayGroup.append('line')
                .attr('class', 'drawing drawing-line')
                .attr('x1', 0).attr('y1', y1)
                .attr('x2', width).attr('y2', y1);
        } else if (drawing.tool === 'vertical') {
            overlayGroup.append('line')
                .attr('class', 'drawing drawing-line')
                .attr('x1', x1).attr('y1', 0)
                .attr('x2', x1).attr('y2', height);
        } else if (drawing.tool === 'rectangle') {
            overlayGroup.append('rect')
                .attr('class', 'drawing')
                .attr('x', Math.min(x1, x2))
                .attr('y', Math.min(y1, y2))
                .attr('width', Math.abs(x2 - x1))
                .attr('height', Math.abs(y2 - y1))
                .attr('fill', 'rgba(41, 98, 255, 0.1)')
                .attr('stroke', 'var(--blue)')
                .attr('stroke-width', 2);
        }
    });
}

function clearAllDrawings() {
    if (confirm('Clear all drawings?')) {
        drawings = [];
        renderChart();
        showToast('Drawings cleared', 'info');
    }
}

// ============================================
// EXPORT
// ============================================

function exportChart(format) {
    if (format === 'png') {
        exportAsPNG();
    } else if (format === 'csv') {
        exportAsCSV();
    }
}

function exportAsPNG() {
    const svgElement = document.querySelector('#candlestickChart');
    const svgData = new XMLSerializer().serializeToString(svgElement);
    const canvas = document.createElement('canvas');
    const ctx = canvas.getContext('2d');
    const img = new Image();
    
    canvas.width = width + margin.left + margin.right;
    canvas.height = height + margin.top + margin.bottom;
    
    img.onload = () => {
        ctx.fillStyle = 'white';
        ctx.fillRect(0, 0, canvas.width, canvas.height);
        ctx.drawImage(img, 0, 0);
        
        canvas.toBlob(blob => {
            const url = URL.createObjectURL(blob);
            const a = document.createElement('a');
            a.href = url;
            a.download = `${currentSymbol}_${currentTimeframe}_${Date.now()}.png`;
            a.click();
            URL.revokeObjectURL(url);
            showToast('Chart exported as PNG', 'success');
        });
    };
    
    img.src = 'data:image/svg+xml;base64,' + btoa(unescape(encodeURIComponent(svgData)));
}

function exportAsCSV() {
    let csv = 'Timestamp,Open,High,Low,Close,Volume\n';
    
    for (let i = 0; i < chartData.x.length; i++) {
        csv += `${chartData.x[i].toISOString()},${chartData.open[i]},${chartData.high[i]},${chartData.low[i]},${chartData.close[i]},${chartData.volume[i]}\n`;
    }
    
    const blob = new Blob([csv], { type: 'text/csv' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `${currentSymbol}_${currentTimeframe}_${Date.now()}.csv`;
    a.click();
    URL.revokeObjectURL(url);
    showToast('Data exported as CSV', 'success');
}

// ============================================
// NOTIFICATIONS
// ============================================

function showToast(message, type = 'info') {
    const container = document.getElementById('toastContainer');
    if (!container) return;
    
    const toast = document.createElement('div');
    toast.className = `toast ${type}`;
    toast.innerHTML = `
        <span class="toast-message">${message}</span>
        <button class="toast-close">&times;</button>
    `;
    
    container.appendChild(toast);
    
    toast.querySelector('.toast-close').addEventListener('click', () => {
        toast.remove();
    });
    
    setTimeout(() => toast.remove(), 3000);
}

// ============================================
// ENHANCEMENTS INITIALIZATION
// ============================================

function initializeEnhancements() {
    console.log('✅ Enhanced features active');
    
    // Load saved theme
    const savedTheme = localStorage.getItem('chartTheme') || 'light';
    document.documentElement.setAttribute('data-theme', savedTheme);
    
    // Connection status
    updateConnectionStatus('Connected');
}

function updateConnectionStatus(status) {
    const statusEl = document.getElementById('connectionStatus');
    if (statusEl) {
        statusEl.textContent = status;
        statusEl.style.color = status === 'Connected' ? 'var(--green)' : 'var(--red)';
    }
}

// ============================================
// WINDOW RESIZE
// ============================================

window.addEventListener('resize', () => {
    const container = document.getElementById('chartCanvas');
    const rect = container.getBoundingClientRect();
    const newWidth = rect.width - margin.left - margin.right;
    const newHeight = rect.height - margin.top - margin.bottom;
    
    if (newWidth !== width || newHeight !== height) {
        width = newWidth;
        height = newHeight;
        
        svg.attr('width', width + margin.left + margin.right)
           .attr('height', height + margin.top + margin.bottom);
        
        baseXScale.range([0, width]);
        baseYScale.range([height, 0]);
        
        xAxisGroup.attr('transform', `translate(0,${height})`);
        yAxisGroup.attr('transform', `translate(${width},0)`);
        
        renderChart();
    }
});

console.log('✅ Enhanced Chart Loaded - Ready to use!');
