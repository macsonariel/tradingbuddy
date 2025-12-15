/**
 * Real-time Candlestick Dashboard
 * Replicates Plotly Dash candlestick functionality using Plotly.js
 * Based on: https://github.com/ChadThackray/plotly-dash-candlesticks-2022
 * Uses Binance API for real-time data
 */

// Configuration
let currentSymbol = 'BTCUSDT';
let currentTimeframe = '1h';
let isRunning = false;
let updateInterval = null;
let websocket = null;

// Start date: No limit - fetch all available historical data
// const START_DATE = new Date('2025-12-01T00:00:00Z'); // Removed date limit
let chartData = {
    x: [], // Timestamps
    open: [],
    high: [],
    low: [],
    close: [],
    volume: []
};

// Store 1h supply/demand zones (persists across timeframe changes)
let stored1hZones = [];
let chartData1h = {
    x: [],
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

// Initialize chart
let chartLayout = {
    title: {
        text: `${currentSymbol} - ${currentTimeframe}`,
        font: { 
            size: 22, 
            color: '#1a1a1a',
            family: '-apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif'
        }
    },
    xaxis: {
        type: 'date',
        title: {
            text: 'Time',
            font: { size: 13, color: '#666' }
        },
        rangeslider: { visible: false },
        fixedrange: false, // Enable zoom/pan on x-axis
        showgrid: true,
        gridcolor: '#e5e7eb',
        gridwidth: 1,
        showline: true,
        linecolor: '#d1d5db',
        linewidth: 1,
        tickfont: { size: 11, color: '#6b7280' },
        tickformat: '%H:%M\n%b %d',
        range: null // No date restriction - show all available data
    },
    yaxis: {
        title: {
            text: 'Price (USDT)',
            font: { size: 13, color: '#666' }
        },
        side: 'right',
        fixedrange: false, // Enable zoom/pan on y-axis
        showgrid: true,
        gridcolor: '#e5e7eb',
        gridwidth: 1,
        showline: true,
        linecolor: '#d1d5db',
        linewidth: 1,
        tickfont: { size: 11, color: '#6b7280' },
        tickformat: '$,.2f'
    },
    plot_bgcolor: '#f9fafb',
    paper_bgcolor: '#ffffff',
    font: { 
        color: '#1a1a1a',
        family: '-apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif',
        size: 12
    },
    margin: { l: 60, r: 80, t: 70, b: 60 },
    showlegend: true,
    height: 600,
    dragmode: 'pan', // Enable drag to pan
    hovermode: 'x unified', // Show hover on x-axis
    hoverlabel: {
        bgcolor: 'rgba(17, 24, 39, 0.9)',
        bordercolor: 'transparent',
        font: { size: 12, color: '#fff', family: 'monospace' }
    },
    shapes: [] // Initialize shapes array
};

let chartConfig = {
    displayModeBar: true,
    displaylogo: false,
    modeBarButtonsToRemove: ['lasso2d', 'select2d'],
    responsive: true,
    doubleClick: 'reset', // Enable double-click to reset
    scrollZoom: true // Enable scroll zoom (horizontal on x-axis, vertical on y-axis)
};

// DOM Elements
const symbolSelect = document.getElementById('symbolSelect');
const timeframeSelect = document.getElementById('timeframeSelect');
const startStopBtn = document.getElementById('startStopBtn');
const resetBtn = document.getElementById('resetBtn');
const currentPriceEl = document.getElementById('currentPrice');
const priceChangeEl = document.getElementById('priceChange');
const volumeEl = document.getElementById('volume');
const statusEl = document.getElementById('status');

// Initialize
document.addEventListener('DOMContentLoaded', async () => {
    await initializeChart();
    setupEventListeners();
    adjustDragLayerSize();
    setupYAxisZoomControls();
    
    // Supply/demand zones disabled for now
    // await update1hSupplyDemandZones();
    // drawStored1hZones();
});

/**
 * Detect and draw swings on the chart
 */
async function detectAndDrawSwings() {
    // Check if swing detection API function is loaded
    if (typeof detectSwingStructure !== 'function') {
        console.error('Swing detection API not loaded. Make sure indicators-api.js is included.');
        return;
    }

    // Check if swing rendering module is loaded
    if (typeof renderSwings === 'undefined' && typeof SwingRenderer === 'undefined') {
        console.error('Swing rendering module not loaded. Make sure swing-detection.js is included.');
        return;
    }

    // Use SwingRenderer if available (global), otherwise use module export
    const swingRenderer = typeof SwingRenderer !== 'undefined' ? SwingRenderer : 
                         (typeof renderSwings !== 'undefined' ? { renderSwings } : null);

    if (!swingRenderer) {
        console.error('Swing rendering functions not available');
        return;
    }

    // Determine if current timeframe is higher TF (4h, 1d)
    const isHigherTF = currentTimeframe === '4h' || currentTimeframe === '1d';
    
    try {
        // Detect swings using Python backend API (swing_detection.py)
        detectedSwings = await detectSwingStructure(chartData, currentTimeframe, isHigherTF);
    } catch (error) {
        console.error('❌ Error in swing detection:', error);
        return;
    }
    
    if (detectedSwings.length === 0) {
        return;
    }

    // Render swings using the rendering module
    // This takes results from swing_detection.py and draws them on the chart
    const renderResult = swingRenderer.renderSwings(
        detectedSwings,
        chartLayout,
        {
            showLabels: true,
            showBOS: true,
            showCHOCH: true,
            showLines: true,
            clearExisting: true
        }
    );

    // Count BOS and CHOCH events
    const bosCount = detectedSwings.filter(s => s.bos).length;
    const chochCount = detectedSwings.filter(s => s.choch).length;
    
    console.log(`✅ Detected ${detectedSwings.length} swings`);
    if (bosCount > 0) {
        console.log(`📊 Found ${bosCount} Break of Structure (BOS) events`);
    }
    if (chochCount > 0) {
        console.log(`📊 Found ${chochCount} Change of Character (CHOCH) events`);
    }
    
    // Detect and draw market phases
    await detectAndDrawPhases();
    
    // Detect and draw momentum highlights
    // COMMENTED OUT: Momentum rectangles disabled
    // await detectAndDrawMomentum();
    
    // Detect and draw volume highlights
    // COMMENTED OUT: Volume labeling temporarily disabled
    // await detectAndDrawVolume();
    
    // Update chart if it exists
    const chartElement = document.getElementById('candlestickChart');
    if (chartElement && chartElement.data) {
        Plotly.relayout('candlestickChart', {
            annotations: chartLayout.annotations,
            shapes: chartLayout.shapes
        }).catch(err => {
            console.error('❌ Error updating swings:', err);
        });
    }
}

/**
 * Detect and draw volume highlights on the chart
 */
async function detectAndDrawVolume() {
    if (typeof detectVolume !== 'function') {
        console.error('Volume detection module not loaded');
        return;
    }

    if (!chartData || !chartData.close || chartData.close.length < 2 || !chartData.volume) {
        return;
    }

    try {
        // Detect volume using Python backend API
        const volumeData = await detectVolume(chartData, {
            lookback: 5,
            use_adaptive_thresholds: true,
            min_score: 0.3,  // Only highlight volume with score >= 0.3
            min_volume_ratio: 1.2  // Only highlight volume 20% above average
        });

        if (volumeData.length === 0) {
            return;
        }

        // Remove existing volume annotations
        if (!chartLayout.annotations) {
            chartLayout.annotations = [];
        }
        chartLayout.annotations = chartLayout.annotations.filter(ann => 
            !ann.name || !ann.name.startsWith('volume-')
        );

        // Calculate average volume for reference
        const volumes = chartData.volume.filter(v => v > 0);
        const avgVolume = volumes.length > 0 ? volumes.reduce((a, b) => a + b, 0) / volumes.length : 0;

        // Find max volume for scaling
        const maxVolume = Math.max(...volumes);

        // Draw volume annotations for high volume candles
        volumeData.forEach((volume, index) => {
            const candleIndex = volume.index;
            
            if (candleIndex < 0 || candleIndex >= chartData.x.length) {
                return;
            }

            const timestamp = new Date(chartData.x[candleIndex]);
            const high = chartData.high[candleIndex];
            const close = chartData.close[candleIndex];
            const volumeValue = volume.volume || chartData.volume[candleIndex] || 0;
            const volumeRatio = volume.volumeRatio || 1.0;
            const direction = volume.direction || 'neutral';
            
            if (!timestamp || isNaN(timestamp.getTime()) || !high || !close) {
                return;
            }

            // Position annotation above the candle
            const annotationY = high + (high * 0.01); // 1% above high

            // Format volume for display
            const volumeFormatted = volumeValue >= 1000000 
                ? (volumeValue / 1000000).toFixed(2) + 'M'
                : volumeValue >= 1000
                ? (volumeValue / 1000).toFixed(2) + 'K'
                : volumeValue.toFixed(0);

            // Color based on volume direction
            let bgColor = 'rgba(156, 163, 175, 0.8)'; // Gray for neutral
            let borderColor = 'rgba(156, 163, 175, 1.0)';
            
            if (direction === 'increasing') {
                bgColor = 'rgba(16, 185, 129, 0.8)'; // Green for increasing
                borderColor = 'rgba(16, 185, 129, 1.0)';
            } else if (direction === 'decreasing') {
                bgColor = 'rgba(239, 68, 68, 0.8)'; // Red for decreasing
                borderColor = 'rgba(239, 68, 68, 1.0)';
            }

            // Add volume annotation
            // COMMENTED OUT: Volume labeling temporarily disabled
            // chartLayout.annotations.push({
            //     x: timestamp,
            //     y: annotationY,
            //     text: `${volumeFormatted}<br>${(volumeRatio * 100).toFixed(0)}%`,
            //     showarrow: false,
            //     bgcolor: bgColor,
            //     bordercolor: borderColor,
            //     borderwidth: 2,
            //     font: {
            //         color: '#ffffff',
            //         size: 10,
            //         family: 'Arial, sans-serif',
            //         weight: 'bold'
            //     },
            //     name: `volume-${index}`,
            //     xref: 'x',
            //     yref: 'y'
            // });
        });

        console.log(`✅ Highlighted ${volumeData.length} high volume candlesticks (avg: ${avgVolume.toFixed(0)})`);
        
        // Update chart
        const chartElement = document.getElementById('candlestickChart');
        if (chartElement && chartElement.data) {
            Plotly.relayout('candlestickChart', {
                annotations: chartLayout.annotations
            }).catch(err => {
                console.error('❌ Error updating volume highlights:', err);
            });
        }
    } catch (error) {
        console.error('❌ Error in volume detection:', error);
    }
}

/**
 * Detect and draw momentum highlights on the chart
 * COMMENTED OUT: Momentum rectangles disabled
 */
async function detectAndDrawMomentum() {
    if (typeof detectMomentum !== 'function') {
        console.error('Momentum detection module not loaded');
        return;
    }

    if (!chartData || !chartData.close || chartData.close.length < 2) {
        return;
    }

    try {
        // Detect momentum using Python backend API
        const momentumData = await detectMomentum(chartData, {
            lookback: 5,
            use_adaptive_thresholds: true,
            min_score: 0.3  // Only highlight momentum with score >= 0.3
        });

        if (momentumData.length === 0) {
            return;
        }

        // Remove existing momentum rectangles
        if (!chartLayout.shapes) {
            chartLayout.shapes = [];
        }
        chartLayout.shapes = chartLayout.shapes.filter(shape => 
            !shape.name || !shape.name.startsWith('momentum-')
        );

        // Momentum colors based on direction
        const momentumColors = {
            'bullish': 'rgba(16, 185, 129, 0.25)',      // Green for bullish momentum
            'bearish': 'rgba(239, 68, 68, 0.25)',       // Red for bearish momentum
            'neutral': 'rgba(156, 163, 175, 0.15)'      // Gray for neutral
        };

        const momentumBorderColors = {
            'bullish': 'rgba(16, 185, 129, 0.6)',
            'bearish': 'rgba(239, 68, 68, 0.6)',
            'neutral': 'rgba(156, 163, 175, 0.4)'
        };

        // Calculate candle width based on timeframe
        const getCandleWidth = () => {
            const timeframeMinutes = {
                '1m': 1, '5m': 5, '15m': 15, '30m': 30,
                '1h': 60, '2h': 120, '4h': 240, '6h': 360, '8h': 480, '12h': 720,
                '1d': 1440, '3d': 4320, '1w': 10080
            };
            const minutes = timeframeMinutes[currentTimeframe] || 60;
            return minutes * 60 * 1000; // Convert to milliseconds
        };

        const candleWidth = getCandleWidth();

        // Draw rectangles for each momentum candle
        momentumData.forEach((momentum, index) => {
            const candleIndex = momentum.index;
            
            if (candleIndex < 0 || candleIndex >= chartData.x.length) {
                return;
            }

            const timestamp = new Date(chartData.x[candleIndex]);
            const high = chartData.high[candleIndex];
            const low = chartData.low[candleIndex];
            
            if (!timestamp || isNaN(timestamp.getTime()) || !high || !low) {
                return;
            }

            const direction = momentum.direction || 'neutral';
            const score = momentum.score || 0;
            
            // Calculate rectangle height with padding
            const candleRange = high - low;
            const padding = candleRange * 0.1 || (high * 0.01); // 10% padding or 1% of high
            const rectTop = high + padding;
            const rectBottom = low - padding;

            // Calculate rectangle width (candle width)
            const rectStart = new Date(timestamp.getTime() - candleWidth / 2);
            const rectEnd = new Date(timestamp.getTime() + candleWidth / 2);

            const color = momentumColors[direction] || momentumColors['neutral'];
            const borderColor = momentumBorderColors[direction] || momentumBorderColors['neutral'];

            // Add rectangle shape for momentum highlight
            chartLayout.shapes.push({
                type: 'rect',
                xref: 'x',
                yref: 'y',
                x0: rectStart,
                y0: rectBottom,
                x1: rectEnd,
                y1: rectTop,
                fillcolor: color,
                line: {
                    color: borderColor,
                    width: 2
                },
                layer: 'below',
                name: `momentum-${index}`,
                opacity: Math.max(0.2, Math.min(0.5, score))  // Opacity based on momentum strength (0.2-0.5)
            });
        });

        console.log(`✅ Highlighted ${momentumData.length} momentum candlesticks`);
        
        // Update chart
        const chartElement = document.getElementById('candlestickChart');
        if (chartElement && chartElement.data) {
            Plotly.relayout('candlestickChart', {
                shapes: chartLayout.shapes
            }).catch(err => {
                console.error('❌ Error updating momentum highlights:', err);
            });
        }
    } catch (error) {
        console.error('❌ Error in momentum detection:', error);
    }
}

/**
 * Detect and draw market phases on the chart
 */
async function detectAndDrawPhases() {
    // Check if phase rendering module is loaded
    if (typeof renderPhases === 'undefined' && typeof PhaseRenderer === 'undefined') {
        console.error('Phase rendering module not loaded. Make sure phase-detection.js is included.');
        return;
    }

    // Use PhaseRenderer if available (global), otherwise use module export
    const phaseRenderer = typeof PhaseRenderer !== 'undefined' ? PhaseRenderer : 
                         (typeof renderPhases !== 'undefined' ? { renderPhases } : null);

    if (!phaseRenderer) {
        console.error('Phase rendering functions not available');
        return;
    }

    if (!detectedSwings || detectedSwings.length < 3) {
        return;
    }

    // Prepare swings for phase detection (include all necessary fields)
    const swingsForPhaseDetection = detectedSwings.map((swing, idx) => ({
        index: swing.index !== undefined ? swing.index : idx,
        type: swing.type,
        price: swing.price,
        timestamp: swing.timestamp,
        volume: swing.volume || 0,
        bos: swing.bos || swing.BOS || false,
        BOS: swing.bos || swing.BOS || false,
        choch: swing.choch || false,
        structure: swing.structure || null,
        swingType: swing.swingType || null  // Include swingType for macro/micro detection
    }));

    // Debug: Check swing structure
    const microSwings = swingsForPhaseDetection.filter(s => s.swingType === 'micro');
    const macroSwings = swingsForPhaseDetection.filter(s => s.swingType === 'macro');
    console.log(`📊 Phase Detection - Total swings: ${swingsForPhaseDetection.length}, Micro: ${microSwings.length}, Macro: ${macroSwings.length}`);
    if (microSwings.length > 0) {
        console.log(`📊 Sample micro swings:`, microSwings.slice(0, 3).map(s => ({
            type: s.type,
            structure: s.structure,
            swingType: s.swingType
        })));
    }

    try {
        // Detect phases using Python backend API (pass chart data for volume/momentum calculation)
        // This calls phase_detection.py via the backend API
        detectedPhases = await detectMarketPhases(swingsForPhaseDetection, chartData);
    } catch (error) {
        console.error('❌ Error in phase detection:', error);
        return;
    }

    console.log(`📊 Detected ${detectedPhases.length} total phases`);
    if (detectedPhases.length === 0) {
        console.log('⚠️ No phases detected. Check if swings have enough HH/HL or LL/LH patterns.');
        return;
    }

            // Render phases using the rendering module
            // This takes results from phase_detection.py and draws them on the chart
            // Pass chartData for accurate price points in micro phases
            const renderResult = phaseRenderer.renderPhases(
                detectedPhases,
                detectedSwings,
                chartLayout,
                {
                    chartData: chartData, // Pass chart data for accurate micro phase price points
                    paddingPercent: 5,
                    borderWidth: 2,
                    opacity: 0.3,
                    fontSize: 12,
                    showConfidence: false,
                    clearExisting: true
                }
            );

    console.log(`✅ Rendered ${renderResult.count} market phases from Python backend`);
    console.log(`   Rectangles: ${renderResult.rectangles.length}, Labels: ${renderResult.labels.length}, Micro phases: ${renderResult.microCount || 0}`);
    detectedPhases.forEach((phase, index) => {
        console.log(`  Phase ${index + 1}: ${phase.type} (layer: ${phase.layer}, swings ${phase.startIndex}-${phase.endIndex}, confidence: ${(phase.confidence * 100).toFixed(0)}%)`);
    });
    
    // Update the chart to show the new rectangles
    if (renderResult.rectangles.length > 0) {
        Plotly.relayout('candlestickChart', {
            shapes: chartLayout.shapes
        }).catch(err => {
            console.error('❌ Error updating phase rectangles:', err);
        });
    }
}

/**
 * Draw stored 1h supply/demand zones on the chart
 * These zones persist across timeframe changes
 * DISABLED: Supply/demand zones are currently disabled
 */
function drawStored1hZones() {
    // Remove any existing supply/demand zones from chart
    if (chartLayout.shapes) {
        chartLayout.shapes = chartLayout.shapes.filter(shape => 
            !shape.name || (shape.name !== 'supply' && shape.name !== 'demand')
        );
        
        // Update chart to remove zones
        const chartElement = document.getElementById('candlestickChart');
        if (chartElement && chartElement.data) {
            Plotly.relayout('candlestickChart', { shapes: chartLayout.shapes }).catch(err => {
                console.error('❌ Error removing zones:', err);
            });
        }
    }
    return; // Disabled
}

/**
 * Add rectangle shape at the third candlestick from the last one, extending 100px
 */
function addRectangleAtThirdFromLast() {
    if (!chartData.x || chartData.x.length < 3) {
        console.warn('Not enough data to draw rectangle');
        return;
    }

    // Get the third candlestick from the last (index: length - 3)
    const thirdFromLastIndex = chartData.x.length - 3;
    const startTime = chartData.x[thirdFromLastIndex];
    
    // Calculate the time for 100px extension
    // We need to convert pixels to time based on chart dimensions
    // Get chart container dimensions
    const chartElement = document.getElementById('candlestickChart');
    if (!chartElement) {
        console.warn('Chart element not found');
        return;
    }
    
    // Calculate time extension based on visible range and chart width
    // Estimate chart plot area width (total width minus margins: 60px left + 80px right)
    const chartWidth = chartElement.offsetWidth || 1200; // Default fallback
    const plotWidth = chartWidth - 60 - 80; // Subtract left and right margins
    
    // Get visible time range (or use all data if range not available)
    let timeRange = 0;
    if (chartData.x.length >= 2) {
        const firstTime = new Date(chartData.x[0]);
        const lastTime = new Date(chartData.x[chartData.x.length - 1]);
        timeRange = lastTime - firstTime;
    }
    
    // Calculate pixels per millisecond
    const pixelsPerMs = plotWidth / timeRange;
    
    // Convert 100px to milliseconds
    const timeExtensionMs = 100 / pixelsPerMs;
    
    // Calculate end time
    const startTimeDate = new Date(startTime);
    const endTime = new Date(startTimeDate.getTime() + timeExtensionMs);

    // Get price range for the rectangle (from low to high of visible range)
    const prices = chartData.close;
    const minPrice = Math.min(...prices);
    const maxPrice = Math.max(...prices);
    const priceRange = maxPrice - minPrice;
    const padding = priceRange * 0.1; // 10% padding

    // Initialize shapes array if it doesn't exist
    if (!chartLayout.shapes) {
        chartLayout.shapes = [];
    } else {
        // Clear existing rectangles (optional - remove if you want to keep previous rectangles)
        chartLayout.shapes = chartLayout.shapes.filter(shape => shape.type !== 'rect');
    }

    // Add rectangle shape to chart layout
    chartLayout.shapes.push({
        type: 'rect',
        xref: 'x',
        yref: 'y',
        x0: startTime,
        y0: minPrice - padding,
        x1: endTime,
        y1: maxPrice + padding,
        fillcolor: 'rgba(255, 0, 0, 0.1)', // Semi-transparent red
        line: {
            color: 'rgba(255, 0, 0, 0.5)',
            width: 1
        },
        layer: 'below' // Draw behind the candlesticks
    });
}

/**
 * Fetch 1h data and detect supply/demand zones
 * These zones persist across timeframe changes
 */
async function update1hSupplyDemandZones() {
    try {
        // Always fetch 1h data for zone detection
        const candles = await fetchHistoricalData(currentSymbol, '1h', 5000);
        
        // Store 1h data
        chartData1h = {
            x: [],
            open: [],
            high: [],
            low: [],
            close: [],
            volume: []
        };
        
        candles.forEach(candle => {
            chartData1h.x.push(candle.timestamp);
            chartData1h.open.push(candle.open);
            chartData1h.high.push(candle.high);
            chartData1h.low.push(candle.low);
            chartData1h.close.push(candle.close);
            chartData1h.volume.push(candle.volume);
        });
        
        // Detect zones from 1h data
        if (typeof detectSupplyDemandZones === 'function') {
            stored1hZones = detectSupplyDemandZones(chartData1h);
            console.log(`✅ Detected ${stored1hZones.length} supply/demand zones from 1h data`);
        }
    } catch (error) {
        console.error('Error updating 1h supply/demand zones:', error);
    }
}

/**
 * Initialize the Plotly candlestick chart
 */
async function initializeChart() {
    const trace = {
        x: chartData.x,
        open: chartData.open,
        high: chartData.high,
        low: chartData.low,
        close: chartData.close,
        type: 'candlestick',
        xaxis: 'x',
        yaxis: 'y',
        name: currentSymbol,
        increasing: {
            line: { 
                color: '#10b981', // Modern green
                width: 2
            },
            fillcolor: '#10b981' // Solid fill for bullish
        },
        decreasing: {
            line: { 
                color: '#ef4444', // Modern red
                width: 2
            },
            fillcolor: '#ef4444' // Solid fill for bearish
        },
        whiskerwidth: 0, // Remove horizontal lines at end of wicks
        line: {
            width: 1 // Set wick width to 1px
        },
        hoverlabel: {
            bgcolor: 'rgba(17, 24, 39, 0.9)',
            bordercolor: 'transparent',
            font: { size: 12, color: '#fff', family: 'monospace' }
        },
        hovertemplate: '<b>%{fullData.name}</b><br>' +
                      'Time: %{x}<br>' +
                      'Open: $%{open:,.2f}<br>' +
                      'High: $%{high:,.2f}<br>' +
                      'Low: $%{low:,.2f}<br>' +
                      'Close: $%{close:,.2f}<br>' +
                      '<extra></extra>'
    };

    // Create traces array (no moving average)
    const traces = [trace];

    // Supply/demand zones disabled for now
    // drawStored1hZones();
    
    // Detect and draw swings
    await detectAndDrawSwings();

    Plotly.newPlot('candlestickChart', traces, chartLayout, chartConfig).then(() => {
        // Ensure shapes are applied after initial plot
        if (chartLayout.shapes && chartLayout.shapes.length > 0) {
            Plotly.relayout('candlestickChart', { shapes: chartLayout.shapes });
        }
        // Adjust draglayer after chart is rendered
        adjustDragLayerSize();
        
        // Also adjust on relayout events (when zooming/panning)
        const chartElement = document.getElementById('candlestickChart');
        if (chartElement) {
            chartElement.on('plotly_relayout', () => {
                setTimeout(adjustDragLayerSize, 50);
            });
        }
    });
}

/**
 * Setup event listeners
 */
function setupEventListeners() {
    symbolSelect.addEventListener('change', async (e) => {
        const wasRunning = isRunning;
        if (wasRunning) {
            stopUpdate();
        }
        currentSymbol = e.target.value;
        await resetChart();
        // Supply/demand zones disabled for now
        // await update1hSupplyDemandZones();
        // drawStored1hZones();
        if (wasRunning) {
            await startUpdate();
        }
    });

    timeframeSelect.addEventListener('change', async (e) => {
        const wasRunning = isRunning;
        if (wasRunning) {
            stopUpdate();
        }
        currentTimeframe = e.target.value;
        await resetChart();
        if (wasRunning) {
            await startUpdate();
        }
    });

    startStopBtn.addEventListener('click', toggleUpdate);
    resetBtn.addEventListener('click', resetChart);
}

/**
 * Fetch historical candlestick data from Binance
 */
async function fetchHistoricalData(symbol, interval, limit = 5000, startTime = null) {
    try {
        // Convert start date to milliseconds (Binance API expects Unix timestamp in ms)
        // If no startTime provided, don't set a limit (Binance will return most recent candles)
        const startTimeMs = startTime ? startTime.getTime() : null;
        // Build URL - only include startTime if provided
        let url = `${BINANCE_API_BASE}/klines?symbol=${symbol}&interval=${interval}&limit=${limit}`;
        if (startTimeMs) {
            url += `&startTime=${startTimeMs}`;
        }
        const response = await fetch(url);
        
        if (!response.ok) {
            throw new Error(`HTTP error! status: ${response.status}`);
        }
        
        const data = await response.json();
        
        // Convert Binance format to our format
        // Binance format: [Open time, Open, High, Low, Close, Volume, Close time, ...]
        let candles = data.map(kline => ({
            timestamp: new Date(kline[0]), // Open time
            open: parseFloat(kline[1]),
            high: parseFloat(kline[2]),
            low: parseFloat(kline[3]),
            close: parseFloat(kline[4]),
            volume: parseFloat(kline[5])
        }));
        
        // No date filter - show all fetched candles (removed December 1, 2025 limit)
        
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
    // Close existing connection if any
    if (websocket) {
        websocket.onclose = null; // Prevent reconnection trigger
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
    const reconnectDelay = 3000; // 3 seconds
    
    const connect = () => {
        try {
            websocket = new WebSocket(wsUrl);
            
            websocket.onopen = () => {
                console.log('WebSocket connected to Binance');
                reconnectAttempts = 0; // Reset reconnect attempts on successful connection
                statusEl.textContent = 'Connected';
                statusEl.className = 'status running';
                
                // Clear any pending reconnect
                if (reconnectTimeout) {
                    clearTimeout(reconnectTimeout);
                    reconnectTimeout = null;
                }
            };
            
            websocket.onmessage = async (event) => {
                try {
                    const data = JSON.parse(event.data);
                    
                    if (data.k) {
                        // k is the kline (candlestick) data
                        const kline = data.k;
                        
                        // Check if this is a closed candle (k.x === true)
                        if (kline.x) {
                            const candle = {
                                timestamp: new Date(kline.t), // Open time
                                open: parseFloat(kline.o),
                                high: parseFloat(kline.h),
                                low: parseFloat(kline.l),
                                close: parseFloat(kline.c),
                                volume: parseFloat(kline.v)
                            };
                            
                            await addCandleToChart(candle);
                        } else {
                            // Update current (open) candle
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
                // Don't update status here - let onclose handle it
            };
            
            websocket.onclose = (event) => {
                console.log('WebSocket disconnected', event.code, event.reason);
                
                // Only reconnect if we're still supposed to be running
                if (isRunning) {
                    // Check if it was a clean close (code 1000) or unexpected
                    if (event.code !== 1000 && reconnectAttempts < maxReconnectAttempts) {
                        reconnectAttempts++;
                        const delay = reconnectDelay * reconnectAttempts; // Exponential backoff
                        
                        statusEl.textContent = `Reconnecting... (${reconnectAttempts}/${maxReconnectAttempts})`;
                        statusEl.className = 'status stopped';
                        
                        console.log(`Attempting to reconnect in ${delay}ms (attempt ${reconnectAttempts})`);
                        
                        reconnectTimeout = setTimeout(() => {
                            if (isRunning) {
                                connect();
                            }
                        }, delay);
                    } else {
                        statusEl.textContent = 'Disconnected';
                        statusEl.className = 'status stopped';
                        console.log('Max reconnect attempts reached or clean close');
                    }
                } else {
                    // We're not running, so don't reconnect
                    websocket = null;
                }
            };
        } catch (error) {
            console.error('Error creating WebSocket:', error);
            statusEl.textContent = 'Connection Error';
            statusEl.className = 'status stopped';
            
            if (isRunning && reconnectAttempts < maxReconnectAttempts) {
                reconnectAttempts++;
                reconnectTimeout = setTimeout(() => {
                    if (isRunning) {
                        connect();
                    }
                }, reconnectDelay);
            }
        }
    };
    
    connect();
}

/**
 * Add a new closed candle to the chart
 */
async function addCandleToChart(candle) {
    // Add new data point
    chartData.x.push(candle.timestamp);
    chartData.open.push(candle.open);
    chartData.high.push(candle.high);
    chartData.low.push(candle.low);
    chartData.close.push(candle.close);
    chartData.volume.push(candle.volume);

    // Keep only last 5000 candles (increased for maximum visibility)
    const maxCandles = 5000;
    if (chartData.x.length > maxCandles) {
        chartData.x.shift();
        chartData.open.shift();
        chartData.high.shift();
        chartData.low.shift();
        chartData.close.shift();
        chartData.volume.shift();
    }

    // Update chart
    await updateChartDisplay();
    
    // Update info panel
    updateInfoPanel(candle);
}

/**
 * Update the current (open) candle
 */
async function updateCurrentCandle(candle) {
    // If we have data, update the last candle
    if (chartData.x.length > 0) {
        const lastIndex = chartData.x.length - 1;
        
        // Check if this is the same candle (same timestamp)
        const lastTimestamp = new Date(chartData.x[lastIndex]).getTime();
        const newTimestamp = candle.timestamp.getTime();
        
        if (lastTimestamp === newTimestamp) {
            // Update existing candle
            chartData.open[lastIndex] = candle.open;
            chartData.high[lastIndex] = candle.high;
            chartData.low[lastIndex] = candle.low;
            chartData.close[lastIndex] = candle.close;
            chartData.volume[lastIndex] = candle.volume;
        } else {
            // New candle, add it
            await addCandleToChart(candle);
            return;
        }
    } else {
        // No data yet, add first candle
        await addCandleToChart(candle);
        return;
    }

    // Update chart display
    await updateChartDisplay();
    
    // Update info panel
    updateInfoPanel(candle);
}

/**
 * Update the chart display
 */
async function updateChartDisplay() {
    // Check if we have data
    if (chartData.x.length === 0) {
        console.log('No data to display');
        return;
    }

    const trace = {
        x: chartData.x,
        open: chartData.open,
        high: chartData.high,
        low: chartData.low,
        close: chartData.close,
        type: 'candlestick',
        name: currentSymbol,
        increasing: {
            line: { 
                color: '#10b981', // Modern green
                width: 2
            },
            fillcolor: '#10b981' // Solid fill for bullish
        },
        decreasing: {
            line: { 
                color: '#ef4444', // Modern red
                width: 2
            },
            fillcolor: '#ef4444' // Solid fill for bearish
        },
        whiskerwidth: 0, // Remove horizontal lines at end of wicks
        line: {
            width: 1 // Set wick width to 1px
        },
        hoverlabel: {
            bgcolor: 'rgba(17, 24, 39, 0.9)',
            bordercolor: 'transparent',
            font: { size: 12, color: '#fff', family: 'monospace' }
        },
        hovertemplate: '<b>%{fullData.name}</b><br>' +
                      'Time: %{x}<br>' +
                      'Open: $%{open:,.2f}<br>' +
                      'High: $%{high:,.2f}<br>' +
                      'Low: $%{low:,.2f}<br>' +
                      'Close: $%{close:,.2f}<br>' +
                      '<extra></extra>'
    };

    chartLayout.title.text = `${currentSymbol} - ${currentTimeframe}`;

    // Create traces array (no moving average)
    const traces = [trace];

    // Draw stored 1h supply/demand zones
    drawStored1hZones();

    // Check if chart exists, if not initialize it
    const chartElement = document.getElementById('candlestickChart');
    if (!chartElement || !chartElement.data) {
        console.log('Chart not initialized, creating new chart');
        Plotly.newPlot('candlestickChart', traces, chartLayout, chartConfig).then(() => {
            adjustDragLayerSize();
        });
        return;
    }

    // Supply/demand zones disabled for now
    // drawStored1hZones();
    
    // Detect and draw swings
    await detectAndDrawSwings();

    // Use Plotly.react for better updates (recreates the chart efficiently)
    try {
        if (typeof Plotly.react === 'function') {
            Plotly.react('candlestickChart', traces, chartLayout, chartConfig).then(() => {
                adjustDragLayerSize();
                // Ensure shapes are applied after chart update
                if (chartLayout.shapes && chartLayout.shapes.length > 0) {
                    Plotly.relayout('candlestickChart', { shapes: chartLayout.shapes });
                }
            });
        } else {
            // Fallback: use Plotly.redraw or recreate chart
            // Plotly.update doesn't work well with candlestick charts
            Plotly.newPlot('candlestickChart', traces, chartLayout, chartConfig).then(() => {
                adjustDragLayerSize();
            });
        }
    } catch (error) {
        console.error('Error updating chart:', error);
        // Last resort: recreate the chart
        Plotly.newPlot('candlestickChart', traces, chartLayout, chartConfig).then(() => {
            adjustDragLayerSize();
        });
    }
}

/**
 * Update info panel with current data
 */
function updateInfoPanel(candle) {
    currentPriceEl.textContent = `$${candle.close.toLocaleString('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`;

    // Calculate 24h change (simulated)
    if (chartData.close.length > 1) {
        const firstPrice = chartData.close[0];
        const change = candle.close - firstPrice;
        const changePercent = ((change / firstPrice) * 100).toFixed(2);
        
        priceChangeEl.textContent = `${change >= 0 ? '+' : ''}${changePercent}%`;
        priceChangeEl.className = `change ${change >= 0 ? 'positive' : 'negative'}`;
    } else {
        priceChangeEl.textContent = '0.00%';
        priceChangeEl.className = 'change';
    }

    volumeEl.textContent = candle.volume.toLocaleString('en-US', { maximumFractionDigits: 0 });
}

/**
 * Toggle update (start/stop)
 */
function toggleUpdate() {
    if (isRunning) {
        stopUpdate();
    } else {
        startUpdate();
    }
}

/**
 * Start real-time updates
 */
async function startUpdate() {
    isRunning = true;
    startStopBtn.textContent = 'Stop';
    startStopBtn.classList.add('stop');
    statusEl.textContent = 'Connecting...';
    statusEl.className = 'status stopped';

    try {
        // Load historical data first
        const interval = timeframeMap[currentTimeframe] || '1h';
        const candles = await fetchHistoricalData(currentSymbol, interval, 5000);
        
        // Clear existing data
        chartData = {
            x: [],
            open: [],
            high: [],
            low: [],
            close: [],
            volume: []
        };
        
        // Add historical candles
        candles.forEach(candle => {
            chartData.x.push(candle.timestamp);
            chartData.open.push(candle.open);
            chartData.high.push(candle.high);
            chartData.low.push(candle.low);
            chartData.close.push(candle.close);
            chartData.volume.push(candle.volume);
        });
        
        // Update chart with historical data
        if (candles.length > 0) {
            await updateChartDisplay();
            
            // Update info panel with latest candle
            updateInfoPanel(candles[candles.length - 1]);
        } else {
            console.warn('No historical candles received');
        }
        
        // Supply/demand zones disabled for now
        // if (stored1hZones.length === 0 || chartData1h.x.length === 0) {
        //     await update1hSupplyDemandZones();
        // }
        // drawStored1hZones();
        
        // Initialize WebSocket for real-time updates
        initializeWebSocket();
        
    } catch (error) {
        console.error('Error starting updates:', error);
        statusEl.textContent = 'Error';
        statusEl.className = 'status stopped';
        alert('Failed to connect to Binance API. Please check your internet connection.');
        isRunning = false;
        startStopBtn.textContent = 'Start';
        startStopBtn.classList.remove('stop');
    }
}

/**
 * Stop real-time updates
 */
function stopUpdate() {
    isRunning = false;
    startStopBtn.textContent = 'Start';
    startStopBtn.classList.remove('stop');
    statusEl.textContent = 'Stopped';
    statusEl.className = 'status stopped';

    // Close WebSocket connection cleanly
    if (websocket) {
        // Remove event handlers to prevent reconnection
        websocket.onclose = null;
        websocket.onerror = null;
        websocket.onmessage = null;
        
        // Close with code 1000 (normal closure)
        if (websocket.readyState === WebSocket.OPEN) {
            websocket.close(1000, 'User stopped');
        }
        websocket = null;
    }

    // Clear any intervals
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
    
    // Clear data
    chartData = {
        x: [],
        open: [],
        high: [],
        low: [],
        close: [],
        volume: []
    };

    // Reset info panel
    currentPriceEl.textContent = '--';
    priceChangeEl.textContent = '--';
    priceChangeEl.className = 'change';
    volumeEl.textContent = '--';

    // Reinitialize chart
    initializeChart();
    
    // Optionally load historical data without starting real-time updates
    try {
        const interval = timeframeMap[currentTimeframe] || '1h';
        const candles = await fetchHistoricalData(currentSymbol, interval, 5000);
        
        candles.forEach(candle => {
            chartData.x.push(candle.timestamp);
            chartData.open.push(candle.open);
            chartData.high.push(candle.high);
            chartData.low.push(candle.low);
            chartData.close.push(candle.close);
            chartData.volume.push(candle.volume);
        });
        
        await updateChartDisplay();
        
        if (candles.length > 0) {
            updateInfoPanel(candles[candles.length - 1]);
        }
    } catch (error) {
        console.error('Error loading historical data on reset:', error);
    }
}

/**
 * Adjust draglayer size to match bglayer to prevent overlap with labels
 */
function adjustDragLayerSize() {
    const chartElement = document.getElementById('candlestickChart');
    if (!chartElement) {
        setTimeout(adjustDragLayerSize, 100);
        return;
    }

    // Wait a bit for Plotly to fully render
    setTimeout(() => {
        const draglayer = chartElement.querySelector('.draglayer');
        const bglayer = chartElement.querySelector('.bglayer');
        
        if (draglayer && bglayer) {
            // Get bglayer dimensions and position
            const bgRect = bglayer.getBoundingClientRect();
            const chartRect = chartElement.getBoundingClientRect();
            
            // Calculate offsets relative to chart container
            const leftOffset = bgRect.left - chartRect.left;
            const topOffset = bgRect.top - chartRect.top;
            const rightOffset = chartRect.right - bgRect.right;
            const bottomOffset = chartRect.bottom - bgRect.bottom;
            
            // Set draglayer to match bglayer size exactly
            draglayer.style.left = `${leftOffset}px`;
            draglayer.style.right = `${rightOffset}px`;
            draglayer.style.top = `${topOffset}px`;
            draglayer.style.bottom = `${bottomOffset}px`;
            draglayer.style.width = 'auto';
            draglayer.style.height = 'auto';
            draglayer.style.cursor = 'move';
            
            console.log('✅ Adjusted draglayer size to match bglayer', {
                left: leftOffset,
                right: rightOffset,
                top: topOffset,
                bottom: bottomOffset
            });
        } else {
            // Retry if elements not found yet
            if (!draglayer || !bglayer) {
                setTimeout(adjustDragLayerSize, 100);
            }
        }
    }, 100);
}

/**
 * Setup vertical zoom controls for the right Y-axis (price axis)
 * Mouse wheel and drag on the Y-axis labels will control vertical zoom
 */
function setupYAxisZoomControls() {
    const chartElement = document.getElementById('candlestickChart');
    if (!chartElement) {
        setTimeout(setupYAxisZoomControls, 500);
        return;
    }

    // Wait for Plotly to initialize
    setTimeout(() => {
        let isDraggingYAxis = false;
        let startY = 0;
        let startRange = null;
        let lastUpdateTime = 0;

        // Check if mouse is over the right Y-axis area
        function isOverRightYAxis(event) {
            const gd = document.getElementById('candlestickChart');
            if (!gd) return false;

            const rect = gd.getBoundingClientRect();
            const x = event.clientX - rect.left;
            const y = event.clientY - rect.top;

            // Right Y-axis is typically on the right side of the chart
            // Check if mouse is in the right margin area (where Y-axis labels are)
            // Adjust these values based on your chart's margin settings
            const rightMarginStart = rect.width - 80; // Right margin is typically 80px
            return x >= rightMarginStart && x <= rect.width;
        }

        // Mouse down on Y-axis - start vertical zoom drag
        chartElement.addEventListener('mousedown', (event) => {
            if (event.button !== 0) return; // Only left mouse button
            
            if (!isOverRightYAxis(event)) return;

            const gd = document.getElementById('candlestickChart');
            if (!gd || !gd.layout || !gd.layout.yaxis) return;

            isDraggingYAxis = true;
            startY = event.clientY;
            
            // Get current Y-axis range
            const yRange = gd.layout.yaxis.range;
            startRange = yRange ? [yRange[0], yRange[1]] : null;
            
            event.preventDefault();
            event.stopPropagation();
        });

        // Mouse move - handle vertical zoom drag
        document.addEventListener('mousemove', (event) => {
            if (!isDraggingYAxis || !startRange) return;

            const now = Date.now();
            if (now - lastUpdateTime < 16) return; // Throttle to ~60fps
            lastUpdateTime = now;

            const deltaY = event.clientY - startY;
            
            if (Math.abs(deltaY) > 3) { // Minimum drag threshold
                const gd = document.getElementById('candlestickChart');
                if (!gd || !gd.layout || !gd.layout.yaxis) return;

                const currentRange = gd.layout.yaxis.range;
                if (currentRange && currentRange[0] !== undefined && currentRange[1] !== undefined) {
                    const rangeSize = currentRange[1] - currentRange[0];
                    const center = (currentRange[0] + currentRange[1]) / 2;
                    
                    // Drag up = zoom in (smaller range), drag down = zoom out (larger range)
                    const zoomFactor = deltaY < 0 ? 0.98 : 1.02; // Up = zoom in, down = zoom out
                    const newRangeSize = rangeSize * zoomFactor;
                    
                    const update = {
                        'yaxis.range[0]': center - newRangeSize / 2,
                        'yaxis.range[1]': center + newRangeSize / 2
                    };
                    
                    Plotly.relayout('candlestickChart', update);
                    
                    // Update start position for continuous zoom
                    startY = event.clientY;
                }
            }
        });

        // Mouse up - end drag
        document.addEventListener('mouseup', () => {
            isDraggingYAxis = false;
            startRange = null;
        });

        // Mouse wheel on Y-axis - vertical zoom
        chartElement.addEventListener('wheel', (event) => {
            if (!isOverRightYAxis(event)) return;

            const gd = document.getElementById('candlestickChart');
            if (!gd || !gd.layout || !gd.layout.yaxis) return;

            event.preventDefault();
            event.stopPropagation();

            const deltaY = event.deltaY;
            const currentRange = gd.layout.yaxis.range;
            
            if (currentRange && currentRange[0] !== undefined && currentRange[1] !== undefined) {
                const rangeSize = currentRange[1] - currentRange[0];
                const center = (currentRange[0] + currentRange[1]) / 2;
                
                // Scroll up = zoom in, scroll down = zoom out
                const zoomFactor = deltaY < 0 ? 0.95 : 1.05;
                const newRangeSize = rangeSize * zoomFactor;
                
                // Ensure we don't zoom beyond reasonable bounds
                const minRange = rangeSize * 0.1; // Minimum 10% of current range
                const maxRange = rangeSize * 10; // Maximum 10x current range
                const clampedRange = Math.max(minRange, Math.min(maxRange, newRangeSize));
                
                const update = {
                    'yaxis.range[0]': center - clampedRange / 2,
                    'yaxis.range[1]': center + clampedRange / 2
                };
                
                Plotly.relayout('candlestickChart', update);
            }
        }, { passive: false });
    }, 1000);
}

// Handle window resize
window.addEventListener('resize', () => {
    if (document.getElementById('candlestickChart')) {
        Plotly.Plots.resize('candlestickChart');
    }
});

