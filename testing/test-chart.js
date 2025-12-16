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
    autosize: true, // Use container size instead of fixed height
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
    initializeRenderToggles();  // Initialize render toggle buttons
    adjustDragLayerSize();
    setupYAxisZoomControls();
    
    // Supply/demand zones disabled for now
    // await update1hSupplyDemandZones();
    // drawStored1hZones();
});

/**
 * Detect and draw swings on the chart
 */
/**
 * Initialize render toggle buttons
 */
function initializeRenderToggles() {
    // Set initial button states
    updateToggleButtonStates();
    
    // Add event listeners to all toggle buttons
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
    
    // If disabling, clear the render from chart
    if (!renderStates[algoName]) {
        clearRender(algoName);
    } else {
        // If enabling, trigger a redraw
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
    if (!chartLayout.shapes) chartLayout.shapes = [];
    if (!chartLayout.annotations) chartLayout.annotations = [];
    
    // Special handling for phases - use the dedicated removePhaseDrawings function
    if (algoName === 'phases') {
        // Try multiple methods to clear phases
        let phasesCleared = false;
        
        // Method 1: Use PhaseRenderer.removePhaseDrawings if available
        if (typeof PhaseRenderer !== 'undefined' && PhaseRenderer.removePhaseDrawings) {
            PhaseRenderer.removePhaseDrawings(chartLayout);
            phasesCleared = true;
        }
        // Method 2: Use global removePhaseDrawings if available
        else if (typeof removePhaseDrawings === 'function') {
            removePhaseDrawings(chartLayout);
            phasesCleared = true;
        }
        
        // Always use fallback pattern matching to ensure all phases are removed
        // Filter shapes by name pattern (phases use names like "phase-0-uptrend")
        const originalShapeCount = chartLayout.shapes.length;
        chartLayout.shapes = chartLayout.shapes.filter(shape => {
            const name = shape.name || '';
            // Remove any shape that starts with "phase-" (phases use names like "phase-0-uptrend")
            return !name.startsWith('phase-');
        });
        const removedShapes = originalShapeCount - chartLayout.shapes.length;
        if (removedShapes > 0) {
            console.log(`Cleared ${removedShapes} phase shapes`);
        }
        
        // Filter annotations by name pattern (phases use names like "phase-label-0", "micro-phase-start-0")
        const originalAnnotationCount = chartLayout.annotations.length;
        chartLayout.annotations = chartLayout.annotations.filter(annotation => {
            const name = annotation.name || '';
            // Remove any annotation that starts with "phase-label-" or "micro-phase-"
            return !name.startsWith('phase-label-') && !name.startsWith('micro-phase-');
        });
        const removedAnnotations = originalAnnotationCount - chartLayout.annotations.length;
        if (removedAnnotations > 0) {
            console.log(`Cleared ${removedAnnotations} phase annotations`);
        }
    } else if (algoName === 'swings' || algoName === 'macroSwings' || algoName === 'microSwings') {
        // Special handling for swings - use the dedicated removeSwingDrawings function
        // Note: Since swing rendering doesn't distinguish macro/micro in names,
        // we clear all swings and then re-render based on current toggle states
        if (typeof SwingRenderer !== 'undefined' && SwingRenderer.removeSwingDrawings) {
            SwingRenderer.removeSwingDrawings(chartLayout);
        } else if (typeof removeSwingDrawings === 'function') {
            removeSwingDrawings(chartLayout);
        }
        
        // Always use fallback pattern matching to ensure all swings are removed
        const originalShapeCount = chartLayout.shapes.length;
        chartLayout.shapes = chartLayout.shapes.filter(shape => {
            const name = shape.name || '';
            // Remove any shape that starts with "swing-line-"
            return !name.startsWith('swing-line-');
        });
        const removedShapes = originalShapeCount - chartLayout.shapes.length;
        if (removedShapes > 0) {
            console.log(`Cleared ${removedShapes} swing line shapes`);
        }
        
        // Filter annotations by name pattern (swings use names like "swing-0", "bos-0", "choch-0")
        const originalAnnotationCount = chartLayout.annotations.length;
        chartLayout.annotations = chartLayout.annotations.filter(annotation => {
            const name = annotation.name || '';
            // Remove any annotation that starts with "swing-", "bos-", or "choch-"
            return !name.startsWith('swing-') && !name.startsWith('bos-') && !name.startsWith('choch-');
        });
        const removedAnnotations = originalAnnotationCount - chartLayout.annotations.length;
        if (removedAnnotations > 0) {
            console.log(`Cleared ${removedAnnotations} swing annotations`);
        }
        
        // If any swing toggle is still enabled, re-render with filtered swings
        if (renderStates.swings || renderStates.macroSwings || renderStates.microSwings) {
            // Trigger a redraw to show only the enabled swing types
            detectAndDrawSwings();
        }
    } else {
        // Remove shapes and annotations for other algorithms
        // We'll filter based on name patterns in shapes/annotations
        const algoPatterns = {
            'keyLevels': ['key-level', 'Key Level', 'resistance', 'support', 'structural'],
            'events': ['event', 'Event', 'BOS', 'CHOCH', 'MOMENTUM', 'RANGE BREAK'],
            'volatility': ['volatility', 'Volatility', 'vol'],
            'momentum': ['momentum', 'Momentum', 'MOM'],
            'volume': ['volume', 'Volume'],
            'emas': ['EMA', 'ema'],
            'consolidation': ['consolidation', 'Consolidation', 'Range', 'range']
        };
        
        const patterns = algoPatterns[algoName] || [];
        
        // Filter shapes
        chartLayout.shapes = chartLayout.shapes.filter(shape => {
            const name = shape.name || '';
            return !patterns.some(pattern => name.includes(pattern));
        });
        
        // Filter annotations
        chartLayout.annotations = chartLayout.annotations.filter(annotation => {
            const name = annotation.name || '';
            const text = annotation.text || '';
            return !patterns.some(pattern => name.includes(pattern) || text.includes(pattern));
        });
    }
    
    // Update chart - force a full relayout to ensure changes are applied
    const chartElement = document.getElementById('candlestickChart');
    if (chartElement && chartElement.data) {
        Plotly.relayout('candlestickChart', {
            shapes: chartLayout.shapes,
            annotations: chartLayout.annotations
        }).then(() => {
            console.log(`✅ Cleared ${algoName} renders from chart`);
        }).catch(err => {
            console.error(`❌ Error clearing ${algoName} renders:`, err);
        });
    }
}

async function detectAndDrawSwings() {
    // Check if any swing rendering is enabled
    if (!renderStates.swings && !renderStates.macroSwings && !renderStates.microSwings) {
        return;
    }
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
        // Detect swings with quality scores and price ranges using Python backend API
        // This uses the evaluation module which includes price ranges
        if (typeof evaluateSwingsWithQuality === 'function') {
            detectedSwings = await evaluateSwingsWithQuality(chartData, currentTimeframe, isHigherTF);
        } else {
            // Fallback to regular swing detection if evaluation function not available
            detectedSwings = await detectSwingStructure(chartData, currentTimeframe, isHigherTF);
        }
    } catch (error) {
        console.error('❌ Error in swing detection:', error);
        return;
    }
    
    if (detectedSwings.length === 0) {
        return;
    }

    // Filter swings based on render states
    let swingsToRender = detectedSwings;
    
    // If specific toggles are set, filter by swingType
    if (renderStates.macroSwings || renderStates.microSwings) {
        swingsToRender = detectedSwings.filter(swing => {
            const swingType = swing.swingType || (swing.isHigherTF ? 'macro' : 'micro');
            if (renderStates.macroSwings && swingType === 'macro') {
                return true;
            }
            if (renderStates.microSwings && swingType === 'micro') {
                return true;
            }
            return false;
        });
    }
    // If only the general "swings" toggle is on, render all swings
    else if (renderStates.swings) {
        swingsToRender = detectedSwings;
    } else {
        return; // No swing rendering enabled
    }
    
    if (swingsToRender.length === 0) {
        return;
    }

    // Render swings using the rendering module
    // This takes results from swing_detection.py and draws them on the chart
    const renderResult = swingRenderer.renderSwings(
        swingsToRender,
        chartLayout,
        {
            showLabels: true,
            showBOS: true,  // Enabled: BOS labels
            showCHOCH: true,  // Enabled: CHOCH labels
            showLines: true,
            showPriceRanges: false,  // Disabled: price range rectangles
            showQualityScores: true,  // Show quality scores on swings
            clearExisting: true
        }
    );

    // Count BOS and CHOCH events
    const bosCount = swingsToRender.filter(s => s.bos).length;
    const chochCount = swingsToRender.filter(s => s.choch).length;
    
    const macroCount = swingsToRender.filter(s => (s.swingType || (s.isHigherTF ? 'macro' : 'micro')) === 'macro').length;
    const microCount = swingsToRender.filter(s => (s.swingType || (s.isHigherTF ? 'macro' : 'micro')) === 'micro').length;
    
    console.log(`✅ Rendered ${swingsToRender.length} swings (${macroCount} macro, ${microCount} micro) out of ${detectedSwings.length} total`);
    if (bosCount > 0) {
        console.log(`📊 Found ${bosCount} Break of Structure (BOS) events`);
    }
    if (chochCount > 0) {
        console.log(`📊 Found ${chochCount} Change of Character (CHOCH) events`);
    }
    
    // DISABLED: All other drawings disabled for volatility testing
    // await detectAndDrawPhases();
    // await detectAndDrawEMAs();
    // await detectAndDrawConsolidationZones();
    
    // DISABLED: Volatility detection drawings
    // await detectAndDrawVolatility();
    
    // Detect and draw key levels
    await detectAndDrawKeyLevels();
    
    // Detect and draw events
    await detectAndDrawEvents();
    
    // DISABLED: Momentum and volume highlights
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
 * Detect and draw key price levels on the chart
 */
async function detectAndDrawKeyLevels() {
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
            timeframe: "1h",
            lookback_period: 50,
            consolidation_lookback: 20,
            min_touches: 2,
            price_tolerance: 0.002,
            structural_swing_sensitivity: 1.0,
            consolidation_distance_pct: 0.005  // 0.5% - consolidate levels within this distance
        });

        if (!keyLevelsData || !keyLevelsData.keyLevels) {
            console.log('No key levels data to display');
            return;
        }

        // Check if key levels rendering module is loaded
        if (typeof renderKeyLevels === 'undefined') {
            console.error('Key levels rendering module not loaded. Make sure key-levels-detection.js is included.');
            return;
        }

        // Remove existing key level shapes and annotations
        if (chartLayout.shapes) {
            chartLayout.shapes = chartLayout.shapes.filter(shape => 
                !shape.name || !shape.name.startsWith('key-level-')
            );
        }
        if (chartLayout.annotations) {
            chartLayout.annotations = chartLayout.annotations.filter(annotation => 
                !annotation.name || !annotation.name.startsWith('key-level-label-')
            );
        }

        // Render key levels using the rendering module
        const renderResult = renderKeyLevels(
            keyLevelsData,
            chartData,
            chartLayout,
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

        console.log(`\n✅ Key Levels Summary:`);
        console.log(`   • Total levels: ${renderResult.count}`);
        console.log(`   • Immediate Resistance: ${renderResult.immediateResistance}`);
        console.log(`   • Immediate Support: ${renderResult.immediateSupport}`);
        console.log(`   • Structural Highs: ${renderResult.structuralHigh}`);
        console.log(`   • Structural Lows: ${renderResult.structuralLow}`);
        console.log(`========================================\n`);

        // Update the chart to show the new shapes and annotations
        const updateData = {};
        if (renderResult.shapes.length > 0) {
            updateData.shapes = chartLayout.shapes;
        }
        if (renderResult.annotations.length > 0) {
            updateData.annotations = chartLayout.annotations;
        }
        
        if (Object.keys(updateData).length > 0) {
            Plotly.relayout('candlestickChart', updateData).catch(err => {
                console.error('❌ Error updating key levels:', err);
            });
        }
    } catch (error) {
        console.error('❌ Error in key levels detection:', error);
    }
}

/**
 * Detect and draw trading events on the chart
 */
async function detectAndDrawEvents() {
    // Check if rendering is enabled
    if (!renderStates.events) {
        return;
    }
    
    if (typeof detectEvents !== 'function') {
        console.error('Events detection function not loaded. Make sure indicators-api.js is included.');
        return;
    }

    if (!chartData || !chartData.close || chartData.close.length < 20) {
        return; // Need at least 20 candles for events analysis
    }

    try {
        // Detect events using Python backend API
        const eventsData = await detectEvents(chartData, {
            timeframe: "1h",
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

        // Check if events rendering module is loaded
        if (typeof renderEvents === 'undefined') {
            console.error('Events rendering module not loaded. Make sure events-detection.js is included.');
            return;
        }

        // Remove existing event shapes and annotations
        if (chartLayout.shapes) {
            chartLayout.shapes = chartLayout.shapes.filter(shape => 
                !shape.name || !shape.name.startsWith('event-')
            );
        }
        if (chartLayout.annotations) {
            chartLayout.annotations = chartLayout.annotations.filter(annotation => 
                !annotation.name || !annotation.name.startsWith('event-label-')
            );
        }

        // Render events using the rendering module
        const renderResult = renderEvents(
            eventsData,
            chartData,
            chartLayout,
            {
                showStructureBreaks: true,
                showRangeBreakAttempts: true,
                showMomentumShifts: true,
                showLabels: true,
                markerSize: 12,
                fontSize: 10
            }
        );

        console.log(`\n✅ Events Summary:`);
        console.log(`   • Total events: ${renderResult.count}`);
        console.log(`   • Structure Breaks: ${renderResult.structureBreaks} (BOS/CHOCH)`);
        console.log(`   • Range Break Attempts: ${renderResult.rangeBreakAttempts} (Up/Down)`);
        console.log(`   • Momentum Shifts: ${renderResult.momentumShifts} (Bullish/Bearish/Neutral)`);
        console.log(`   • Active Events: ${eventsData.events.structureBreak ? 'Structure Break ' : ''}${eventsData.events.rangeBreakAttempt ? 'Range Break ' : ''}${eventsData.events.momentumShift ? 'Momentum Shift' : ''}`);
        
        // Log detailed event breakdown
        if (eventsData.eventDetails) {
            if (eventsData.eventDetails.structureBreaks && eventsData.eventDetails.structureBreaks.length > 0) {
                console.log(`   • Structure Break Details:`);
                eventsData.eventDetails.structureBreaks.forEach(evt => {
                    console.log(`     - ${evt.subtype} at bar ${evt.index} (${evt.barsAgo} bars ago)`);
                });
            }
            if (eventsData.eventDetails.rangeBreakAttempts && eventsData.eventDetails.rangeBreakAttempts.length > 0) {
                console.log(`   • Range Break Details:`);
                eventsData.eventDetails.rangeBreakAttempts.forEach(evt => {
                    console.log(`     - ${evt.subtype} at bar ${evt.index} (${evt.barsAgo} bars ago)`);
                });
            }
            if (eventsData.eventDetails.momentumShifts && eventsData.eventDetails.momentumShifts.length > 0) {
                console.log(`   • Momentum Shift Details:`);
                eventsData.eventDetails.momentumShifts.forEach(evt => {
                    console.log(`     - ${evt.subtype} at bar ${evt.index} (${evt.barsAgo} bars ago)`);
                });
            }
        }
        console.log(`========================================\n`);

        // Update the chart to show the new shapes and annotations
        const updateData = {};
        if (renderResult.shapes.length > 0) {
            updateData.shapes = chartLayout.shapes;
        }
        if (renderResult.annotations.length > 0) {
            updateData.annotations = chartLayout.annotations;
        }
        
        if (Object.keys(updateData).length > 0) {
            Plotly.relayout('candlestickChart', updateData).catch(err => {
                console.error('❌ Error updating events:', err);
            });
        }
    } catch (error) {
        console.error('❌ Error in events detection:', error);
    }
}

/**
 * Detect and draw volatility analysis on the chart (DISABLED)
 */
async function detectAndDrawVolatility() {
    // Check if rendering is enabled
    if (!renderStates.volatility) {
        return;
    }
    
    if (typeof calculateVolatility !== 'function') {
        console.error('Volatility calculation function not loaded. Make sure indicators-api.js is included.');
        return;
    }

    if (!chartData || !chartData.close || chartData.close.length < 20) {
        return; // Need at least 20 candles for volatility analysis
    }

    try {
        // Calculate volatility using Python backend API
        const volatilityResults = await calculateVolatility(chartData, {
            vol_window: 20,
            atr_window: 14,
            regime_window: 100,
            compression_threshold: 0.6,
            expansion_threshold: 1.4,
            annualization_factor: 252.0
        });

        if (!volatilityResults || volatilityResults.length === 0) {
            console.log('No volatility results to display');
            return;
        }

        // Check if volatility rendering module is loaded
        if (typeof renderVolatility === 'undefined') {
            console.error('Volatility rendering module not loaded. Make sure volatility-detection.js is included.');
            return;
        }

        // Remove existing volatility shapes and annotations
        if (chartLayout.shapes) {
            chartLayout.shapes = chartLayout.shapes.filter(shape => 
                !shape.name || !shape.name.startsWith('volatility-')
            );
        }
        if (chartLayout.annotations) {
            chartLayout.annotations = chartLayout.annotations.filter(annotation => 
                !annotation.name || !annotation.name.startsWith('volatility-')
            );
        }

        // Render volatility using the rendering module
        const renderResult = renderVolatility(
            volatilityResults,
            chartData,
            chartLayout,
            {
                showRegimeHighlights: true,
                showCompression: true,
                showExpansion: true,
                showBreakout: true,
                showLabels: true,
                opacity: 0.3,
                paddingPercent: 2
            }
        );

        console.log(`\n✅ Volatility Analysis Summary:`);
        console.log(`   • Total highlights: ${renderResult.count}`);
        console.log(`   • Regimes: ${renderResult.regimeCount}`);
        console.log(`   • Compressions: ${renderResult.compressionCount}`);
        console.log(`   • Expansions: ${renderResult.expansionCount}`);
        console.log(`   • Breakouts: ${renderResult.breakoutCount}`);
        console.log(`========================================\n`);

        // Update the chart to show the new shapes and annotations
        const updateData = {};
        if (renderResult.shapes.length > 0) {
            updateData.shapes = chartLayout.shapes;
        }
        if (renderResult.annotations.length > 0) {
            updateData.annotations = chartLayout.annotations;
        }
        
        if (Object.keys(updateData).length > 0) {
            Plotly.relayout('candlestickChart', updateData).catch(err => {
                console.error('❌ Error updating volatility highlights:', err);
            });
        }
    } catch (error) {
        console.error('❌ Error in volatility detection:', error);
    }
}

/**
 * Detect and draw volume highlights on the chart
 */
async function detectAndDrawVolume() {
    // Check if rendering is enabled
    if (!renderStates.volume) {
        return;
    }
    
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
            chartLayout.annotations.push({
                x: timestamp,
                y: annotationY,
                text: `${volumeFormatted}<br>${(volumeRatio * 100).toFixed(0)}%`,
                showarrow: false,
                bgcolor: bgColor,
                bordercolor: borderColor,
                borderwidth: 2,
                font: {
                    color: '#ffffff',
                    size: 10,
                    family: 'Arial, sans-serif',
                    weight: 'bold'
                },
                name: `volume-${index}`,
                xref: 'x',
                yref: 'y'
            });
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
    // Check if rendering is enabled
    if (!renderStates.momentum) {
        return;
    }
    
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
 * DISABLED: Phase detection is currently disabled
 */
// Store EMA and consolidation zone data for phase detection
let storedEMAData = null;
let storedConsolidationZones = null;

async function detectAndDrawPhases() {
    // Check if rendering is enabled
    if (!renderStates.phases) {
        return;
    }
    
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

    if (!chartData || !chartData.close || chartData.close.length < 5) {
        console.warn('⚠️ Not enough chart data for phase detection');
        return;
    }

    // Fetch EMA data if not already stored
    if (!storedEMAData) {
        try {
            if (typeof calculateEMA === 'function') {
                storedEMAData = await calculateEMA(chartData, {
                    length1: 25,
                    length2: 30,
                    source: "close",
                    offset1: 0,
                    offset2: 0
                });
            }
        } catch (error) {
            console.warn('⚠️ Could not fetch EMA data for phase detection:', error);
        }
    }

    // Fetch consolidation zones if not already stored
    if (!storedConsolidationZones) {
        try {
            if (typeof calculateConsolidationZones === 'function') {
                storedConsolidationZones = await calculateConsolidationZones(chartData, {
                    loopback_period: 14,
                    min_consolidation_length: 5,
                    max_bars_back: 1100
                });
            }
        } catch (error) {
            console.warn('⚠️ Could not fetch consolidation zones for phase detection:', error);
        }
    }

    try {
        // Detect phases using Python backend API with EMA and consolidation zone data
        detectedPhases = await detectMarketPhases(
            chartData,
            storedEMAData,
            storedConsolidationZones,
            {
                verbose: false,
                smoothing_period: 5,
                min_phase_length: 3
            }
        );
    } catch (error) {
        console.error('❌ Error in phase detection:', error);
        return;
    }

    // Log phase detection summary
    console.log(`\n📊 ===== PHASE DETECTION SUMMARY =====`);
    console.log(`Total phases detected: ${detectedPhases.length}`);
    
    if (detectedPhases.length === 0) {
        console.log('⚠️ No phases detected.');
        return;
    }

    // Count phases by type
    const phaseCounts = {};
    detectedPhases.forEach(phase => {
        const phaseType = phase.type || 'Unknown';
        phaseCounts[phaseType] = (phaseCounts[phaseType] || 0) + 1;
    });

    // Log phase type breakdown
    console.log(`\n📋 Phase Types Detected:`);
    Object.entries(phaseCounts).forEach(([phaseType, count]) => {
        console.log(`   • ${phaseType}: ${count} phase${count > 1 ? 's' : ''}`);
    });

    // Log detailed phase information
    console.log(`\n📝 Detailed Phase Information:`);
    detectedPhases.forEach((phase, index) => {
        const phaseType = phase.type || 'Unknown';
        const confidence = phase.confidence != null ? `${(phase.confidence * 100).toFixed(0)}%` : 'N/A';
        console.log(`   ${index + 1}. ${phaseType} - Candles: ${phase.startIndex} to ${phase.endIndex}, Confidence: ${confidence}`);
    });

    // Render phases using the rendering module
    // This takes results from phase_detection.py and draws them on the chart
    const renderResult = phaseRenderer.renderPhases(
        detectedPhases,
        chartData,
        chartLayout,
        {
            paddingPercent: 5,
            borderWidth: 2,
            opacity: 0.3,
            clearExisting: true,
            showLabels: true,
            showConfidence: false,
            fontSize: 14
        }
    );

    console.log(`\n✅ Rendering Summary:`);
    console.log(`   • Total rendered: ${renderResult.count}`);
    console.log(`   • Rectangles: ${renderResult.rectangles.length}`);
    console.log(`   • Labels: ${renderResult.labels.length}`);
    console.log(`========================================\n`);
    
    // Update the chart to show the new rectangles and labels
    if (renderResult.rectangles.length > 0 || renderResult.labels.length > 0) {
        const updateData = {};
        if (renderResult.rectangles.length > 0) {
            updateData.shapes = chartLayout.shapes;
        }
        if (renderResult.labels.length > 0) {
            updateData.annotations = chartLayout.annotations;
        }
        Plotly.relayout('candlestickChart', updateData).catch(err => {
            console.error('❌ Error updating phase rectangles and labels:', err);
        });
    }
}

// Track if EMA update is in progress to prevent duplicate calls
let emaUpdateInProgress = false;

/**
 * Detect and draw EMA indicators on the chart
 */
async function detectAndDrawEMAs() {
    // Check if rendering is enabled
    if (!renderStates.emas) {
        return;
    }
    
    if (typeof calculateEMA !== 'function') {
        console.error('EMA calculation function not loaded. Make sure indicators-api.js is included.');
        return;
    }

    // Get EMA lengths to determine minimum candles needed
    const emaALength = parseInt(document.getElementById('emaALength')?.value || 26, 10);
    const emaBLength = parseInt(document.getElementById('emaBLength')?.value || 15, 10);
    const minCandles = Math.max(emaALength, emaALength + emaBLength - 1);
    
    if (!chartData || !chartData.close || chartData.close.length < minCandles) {
        return; // Need enough candles for both EMAs
    }

    // Prevent duplicate updates
    if (emaUpdateInProgress) {
        return;
    }
    
    emaUpdateInProgress = true;

    try {
        // Get EMA lengths from controls
        const emaALength = parseInt(document.getElementById('emaALength')?.value || 26, 10);
        const emaBLength = parseInt(document.getElementById('emaBLength')?.value || 15, 10);
        
        // Calculate EMAs using Python backend API
        const emaData = await calculateEMA(chartData, {
            length1: emaALength,
            length2: emaBLength,
            source: "close",
            offset1: 0,
            offset2: 0
        });

        if (!emaData || !emaData.ema1 || !emaData.ema2) {
            console.warn('⚠️ No EMA data returned from backend');
            return;
        }

        // Get chart element
        const chartElement = document.getElementById('candlestickChart');
        if (!chartElement || !chartElement.data) {
            return;
        }

        // Filter out None/null values and create valid data arrays
        const ema1Data = [];
        const ema2Data = [];
        const ema1X = [];
        const ema2X = [];

        for (let i = 0; i < chartData.x.length; i++) {
            if (emaData.ema1[i] != null && !isNaN(emaData.ema1[i])) {
                ema1X.push(chartData.x[i]);
                ema1Data.push(emaData.ema1[i]);
            }
            if (emaData.ema2[i] != null && !isNaN(emaData.ema2[i])) {
                ema2X.push(chartData.x[i]);
                ema2Data.push(emaData.ema2[i]);
            }
        }

        // Check if EMA traces already exist
        let ema1TraceIndex = -1;
        let ema2TraceIndex = -1;
        
        chartElement.data.forEach((trace, index) => {
            if (trace.name === 'A') {
                ema1TraceIndex = index;
            }
            if (trace.name === 'B') {
                ema2TraceIndex = index;
            }
        });

        // Create or update EMA traces
        const ema1Trace = {
            x: ema1X,
            y: ema1Data,
            type: 'scatter',
            mode: 'lines',
            name: 'A',
            line: {
                color: '#3b82f6', // Blue
                width: 2
            },
            xaxis: 'x',
            yaxis: 'y'
        };

        const ema2Trace = {
            x: ema2X,
            y: ema2Data,
            type: 'scatter',
            mode: 'lines',
            name: 'B',
            line: {
                color: '#f59e0b', // Orange/Amber
                width: 2
            },
            xaxis: 'x',
            yaxis: 'y'
        };

        // Get visibility from checkboxes
        const showEMA_A = document.getElementById('showEMA_A')?.checked !== false;
        const showEMA_B = document.getElementById('showEMA_B')?.checked !== false;
        
        // Update or add traces
        if (ema1TraceIndex >= 0) {
            // Update existing trace
            Plotly.restyle('candlestickChart', {
                x: [ema1Trace.x],
                y: [ema1Trace.y],
                visible: showEMA_A
            }, ema1TraceIndex);
        } else {
            // Add new trace with visibility
            ema1Trace.visible = showEMA_A;
            Plotly.addTraces('candlestickChart', ema1Trace);
        }

        if (ema2TraceIndex >= 0) {
            // Update existing trace
            Plotly.restyle('candlestickChart', {
                x: [ema2Trace.x],
                y: [ema2Trace.y],
                visible: showEMA_B
            }, ema2TraceIndex);
        } else {
            // Add new trace with visibility
            ema2Trace.visible = showEMA_B;
            Plotly.addTraces('candlestickChart', ema2Trace);
        }

        console.log(`✅ EMA indicators calculated and rendered`);
        console.log(`   A (EMA ${emaALength}): ${ema1Data.length} points`);
        console.log(`   B (EMA ${emaBLength} of EMA ${emaALength}): ${ema2Data.length} points`);
    } catch (error) {
        console.error('❌ Error in EMA calculation:', error);
    } finally {
        emaUpdateInProgress = false;
    }
}

/**
 * Toggle EMA visibility on the chart
 * @param {string} emaName - 'A' or 'B'
 * @param {boolean} visible - Whether to show or hide the EMA
 */
function toggleEMAVisibility(emaName, visible) {
    const chartElement = document.getElementById('candlestickChart');
    if (!chartElement || !chartElement.data) {
        return;
    }
    
    // Find the EMA trace
    const traceIndex = chartElement.data.findIndex(trace => trace.name === emaName);
    
    if (traceIndex >= 0) {
        // Update visibility
        Plotly.restyle('candlestickChart', {
            visible: visible
        }, traceIndex);
    }
}

/**
 * Detect and draw consolidation zones on the chart
 */
async function detectAndDrawConsolidationZones() {
    // Check if rendering is enabled
    if (!renderStates.consolidation) {
        return;
    }
    
    if (typeof calculateConsolidationZones !== 'function') {
        console.error('Consolidation zones calculation function not loaded. Make sure indicators-api.js is included.');
        return;
    }

    if (!chartData || !chartData.close || chartData.close.length < 20) {
        return; // Need at least 20 candles for consolidation zones
    }

    try {
        // Calculate consolidation zones using Python backend API
        const zonesData = await calculateConsolidationZones(chartData, {
            loopback_period: 14,
            min_consolidation_length: 5,
            max_bars_back: 1100
        });

        if (!zonesData || !zonesData.zones || zonesData.zones.length === 0) {
            return;
        }

        // Get chart element
        const chartElement = document.getElementById('candlestickChart');
        if (!chartElement || !chartLayout) {
            return;
        }

        // Remove existing consolidation zone shapes and annotations
        if (chartLayout.shapes) {
            chartLayout.shapes = chartLayout.shapes.filter(shape => 
                !shape.name || !shape.name.startsWith('consolidation-')
            );
        }
        if (chartLayout.annotations) {
            chartLayout.annotations = chartLayout.annotations.filter(annotation => 
                !annotation.name || !annotation.name.startsWith('consolidation-label-')
            );
        }

        // Draw consolidation zones as rectangles
        zonesData.zones.forEach((zone, index) => {
            const startIndex = zone.startIndex;
            const endIndex = zone.endIndex;
            
            if (startIndex < 0 || endIndex < 0 || 
                startIndex >= chartData.x.length || endIndex >= chartData.x.length ||
                startIndex > endIndex) {
                return;
            }

            const startTime = new Date(chartData.x[startIndex]);
            const endTime = new Date(chartData.x[endIndex]);
            const zoneHigh = zone.high;
            const zoneLow = zone.low;

            // Determine color based on breakout
            let fillColor = 'rgba(59, 130, 246, 0.15)'; // Blue (default)
            let borderColor = 'rgba(59, 130, 246, 0.6)';
            
            if (zone.breakoutUp) {
                fillColor = 'rgba(16, 185, 129, 0.15)'; // Green for upward breakout
                borderColor = 'rgba(16, 185, 129, 0.6)';
            } else if (zone.breakoutDown) {
                fillColor = 'rgba(239, 68, 68, 0.15)'; // Red for downward breakout
                borderColor = 'rgba(239, 68, 68, 0.6)';
            }

            // Add rectangle shape for consolidation zone
            chartLayout.shapes.push({
                type: 'rect',
                xref: 'x',
                yref: 'y',
                x0: startTime,
                y0: zoneLow,
                x1: endTime,
                y1: zoneHigh,
                fillcolor: fillColor,
                line: {
                    color: borderColor,
                    width: 2,
                    dash: 'dash' // Dashed line like the Pine Script
                },
                layer: 'below',
                name: `consolidation-${index}`,
                opacity: 0.3
            });

            // Add text label "Range" for consolidation zone
            // Position label at the middle of the zone, at the top
            const midTime = new Date((startTime.getTime() + endTime.getTime()) / 2);
            const labelY = zoneHigh + (zoneHigh - zoneLow) * 0.05; // Slightly above the zone
            
            if (!chartLayout.annotations) {
                chartLayout.annotations = [];
            }
            
            chartLayout.annotations.push({
                x: midTime,
                y: labelY,
                text: 'Range',
                showarrow: false,
                xref: 'x',
                yref: 'y',
                xanchor: 'center',
                yanchor: 'bottom',
                font: {
                    color: borderColor,
                    size: 12,
                    family: 'Arial, sans-serif',
                    weight: 'bold'
                },
                bgcolor: 'rgba(255, 255, 255, 0.8)',
                bordercolor: borderColor,
                borderwidth: 1,
                borderpad: 4,
                name: `consolidation-label-${index}`
            });
        });

        // Update chart with consolidation zones (shapes and annotations)
        const updateData = {};
        if (chartLayout.shapes && chartLayout.shapes.length > 0) {
            updateData.shapes = chartLayout.shapes;
        }
        if (chartLayout.annotations && chartLayout.annotations.length > 0) {
            updateData.annotations = chartLayout.annotations;
        }
        
        if (Object.keys(updateData).length > 0) {
            Plotly.relayout('candlestickChart', updateData).catch(err => {
                console.error('❌ Error updating consolidation zones:', err);
            });
        }

        console.log(`✅ Consolidation zones calculated and rendered: ${zonesData.zones.length} zones`);
    } catch (error) {
        console.error('❌ Error in consolidation zones calculation:', error);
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
    
    // DISABLED: All other drawings disabled for volatility testing
    // await detectAndDrawSwings();

    // Calculate dynamic height based on viewport
    const chartElement = document.getElementById('candlestickChart');
    if (chartElement) {
        // Use container's available height (viewport height minus header and info panel)
        const headerHeight = document.querySelector('header')?.offsetHeight || 100;
        const infoPanelHeight = document.querySelector('.info-panel')?.offsetHeight || 100;
        const availableHeight = window.innerHeight - headerHeight - infoPanelHeight - 40; // 40px for padding
        chartLayout.height = Math.max(400, availableHeight); // Minimum 400px
    }
    
    Plotly.newPlot('candlestickChart', traces, chartLayout, chartConfig).then(async () => {
        // Ensure shapes are applied after initial plot
        if (chartLayout.shapes && chartLayout.shapes.length > 0) {
            Plotly.relayout('candlestickChart', { shapes: chartLayout.shapes });
        }
        // Adjust draglayer after chart is rendered
        adjustDragLayerSize();
        
        // DISABLED: All other drawings disabled for volatility testing
        // await detectAndDrawEMAs();
        // await detectAndDrawConsolidationZones();
        
        // Draw volatility detection after chart is created
        // DISABLED: Volatility detection
        // await detectAndDrawVolatility();
        
        // Draw key levels after chart update
        await detectAndDrawKeyLevels();
        
        // Draw events after chart is created
        await detectAndDrawEvents();
        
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
    
    // EMA controls event listeners
    const emaALengthInput = document.getElementById('emaALength');
    const emaBLengthInput = document.getElementById('emaBLength');
    const showEMA_A = document.getElementById('showEMA_A');
    const showEMA_B = document.getElementById('showEMA_B');
    
    // Update EMAs when length changes
    emaALengthInput.addEventListener('change', async () => {
        if (chartData && chartData.close.length > 0) {
            await detectAndDrawEMAs();
        }
    });
    
    emaBLengthInput.addEventListener('change', async () => {
        if (chartData && chartData.close.length > 0) {
            await detectAndDrawEMAs();
        }
    });
    
    // Toggle EMA visibility
    showEMA_A.addEventListener('change', () => {
        toggleEMAVisibility('A', showEMA_A.checked);
    });
    
    showEMA_B.addEventListener('change', () => {
        toggleEMAVisibility('B', showEMA_B.checked);
    });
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
        Plotly.newPlot('candlestickChart', traces, chartLayout, chartConfig).then(async () => {
            adjustDragLayerSize();
            // DISABLED: All other drawings disabled for volatility testing
            // detectAndDrawEMAs();
            
            // Draw volatility detection after chart is created
            // DISABLED: Volatility detection
        // await detectAndDrawVolatility();
        
        // Draw algorithms based on render states
        await detectAndDrawSwings();
        await detectAndDrawPhases();
        await detectAndDrawKeyLevels();
        await detectAndDrawEvents();
        await detectAndDrawVolatility();
        await detectAndDrawMomentum();
        await detectAndDrawVolume();
        await detectAndDrawEMAs();
        await detectAndDrawConsolidationZones();
        });
        return;
    }

    // Supply/demand zones disabled for now
    // drawStored1hZones();
    
    // DISABLED: All other drawings disabled for volatility testing
    // await detectAndDrawSwings();
    
    // Use Plotly.react for better updates (recreates the chart efficiently)
    try {
        if (typeof Plotly.react === 'function') {
            Plotly.react('candlestickChart', traces, chartLayout, chartConfig).then(async () => {
                adjustDragLayerSize();
                // Ensure shapes are applied after chart update
                if (chartLayout.shapes && chartLayout.shapes.length > 0) {
                    Plotly.relayout('candlestickChart', { shapes: chartLayout.shapes });
                }
                // DISABLED: All other drawings disabled for volatility testing
                // await detectAndDrawEMAs();
                // await detectAndDrawConsolidationZones();
                // await detectAndDrawPhases();
                
                // Draw algorithms based on render states
                await detectAndDrawSwings();
                await detectAndDrawPhases();
                await detectAndDrawKeyLevels();
                await detectAndDrawEvents();
                await detectAndDrawVolatility();
                await detectAndDrawMomentum();
                await detectAndDrawVolume();
                await detectAndDrawEMAs();
                await detectAndDrawConsolidationZones();
            });
        } else {
            // Fallback: use Plotly.redraw or recreate chart
            // Plotly.update doesn't work well with candlestick charts
            Plotly.newPlot('candlestickChart', traces, chartLayout, chartConfig).then(async () => {
                adjustDragLayerSize();
                // DISABLED: All other drawings disabled for volatility testing
                // await detectAndDrawEMAs();
                // await detectAndDrawConsolidationZones();
                // await detectAndDrawPhases();
                
                // Draw algorithms based on render states
                await detectAndDrawSwings();
                await detectAndDrawPhases();
                await detectAndDrawKeyLevels();
                await detectAndDrawEvents();
                await detectAndDrawVolatility();
                await detectAndDrawMomentum();
                await detectAndDrawVolume();
                await detectAndDrawEMAs();
                await detectAndDrawConsolidationZones();
            });
        }
    } catch (error) {
        console.error('Error updating chart:', error);
        // Last resort: recreate the chart
        Plotly.newPlot('candlestickChart', traces, chartLayout, chartConfig).then(async () => {
            adjustDragLayerSize();
            // DISABLED: All other drawings disabled for volatility testing
            // await detectAndDrawEMAs();
            // await detectAndDrawConsolidationZones();
            // await detectAndDrawPhases();
            
            // Draw algorithms based on render states
            await detectAndDrawSwings();
            await detectAndDrawPhases();
            await detectAndDrawKeyLevels();
            await detectAndDrawEvents();
            await detectAndDrawVolatility();
            await detectAndDrawMomentum();
            await detectAndDrawVolume();
            await detectAndDrawEMAs();
            await detectAndDrawConsolidationZones();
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
    const chartElement = document.getElementById('candlestickChart');
    if (chartElement) {
        // Recalculate height on resize
        const headerHeight = document.querySelector('header')?.offsetHeight || 100;
        const infoPanelHeight = document.querySelector('.info-panel')?.offsetHeight || 100;
        const availableHeight = window.innerHeight - headerHeight - infoPanelHeight - 40;
        chartLayout.height = Math.max(400, availableHeight);
        
        Plotly.Plots.resize('candlestickChart');
        Plotly.relayout('candlestickChart', { height: chartLayout.height });
    }
});

