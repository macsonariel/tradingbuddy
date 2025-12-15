/**
 * Market Phase Rendering Module
 * Renders phase detection results from Python backend (phase_detection.py) on the chart
 * 
 * This module handles visualization only - all detection logic is in phase_detection.py
 * 
 * Phase Types:
 * - Accumulation: Forms after downtrend → sets stage for uptrend
 * - Mark-Up: Follows accumulation → strong upward price movement
 * - Distribution: Forms after uptrend → sets stage for downtrend
 * - Mark-Down: Follows distribution → strong downward movement
 */

/**
 * Phase color configuration
 * Colors with 30% opacity for background rectangles
 */
const PHASE_COLORS = {
    // Trend phases (EMA-based)
    'Uptrend': 'rgba(16, 185, 129, 0.30)',            // Green - price above both EMAs
    'Downtrend': 'rgba(239, 68, 68, 0.30)',          // Red - price below both EMAs
    'Pre-Uptrend': 'rgba(34, 197, 94, 0.25)',       // Light green - price above EMA A but below EMA B
    'Pre-Downtrend': 'rgba(248, 113, 113, 0.25)',    // Light red - price below EMA A but above EMA B
    'Range': 'rgba(147, 197, 253, 0.30)',            // Light blue - consolidation zone (structured range)
    'Indecision': 'rgba(156, 163, 175, 0.25)',      // Gray - fallback state
    // Legacy phases (for backward compatibility)
    'Accumulation': 'rgba(59, 130, 246, 0.30)',
    'Mark-Up': 'rgba(16, 185, 129, 0.30)',
    'Distribution': 'rgba(245, 158, 11, 0.30)',
    'Mark-Down': 'rgba(239, 68, 68, 0.30)',
    'Micro-Accumulation': 'rgba(59, 130, 246, 0.15)',
    'Micro-Distribution': 'rgba(245, 158, 11, 0.15)',
    'Advancing': 'rgba(16, 185, 129, 0.30)',
    'Declining': 'rgba(239, 68, 68, 0.30)'
};

/**
 * Phase border color configuration
 * Colors with 75% opacity for rectangle borders
 */
const PHASE_BORDER_COLORS = {
    // Trend phases (EMA-based)
    'Uptrend': 'rgba(16, 185, 129, 0.75)',
    'Downtrend': 'rgba(239, 68, 68, 0.75)',
    'Pre-Uptrend': 'rgba(34, 197, 94, 0.70)',      // Light green border
    'Pre-Downtrend': 'rgba(248, 113, 113, 0.70)',   // Light red border
    'Range': 'rgba(59, 130, 246, 0.75)',            // Blue border for consolidation range
    'Indecision': 'rgba(156, 163, 175, 0.60)',      // Gray border for fallback state
    // Legacy phases (for backward compatibility)
    'Accumulation': 'rgba(59, 130, 246, 0.75)',
    'Mark-Up': 'rgba(16, 185, 129, 0.75)',
    'Distribution': 'rgba(245, 158, 11, 0.75)',
    'Mark-Down': 'rgba(239, 68, 68, 0.75)',
    'Micro-Accumulation': 'rgba(59, 130, 246, 0.40)',
    'Micro-Distribution': 'rgba(245, 158, 11, 0.40)',
    'Advancing': 'rgba(16, 185, 129, 0.75)',
    'Declining': 'rgba(239, 68, 68, 0.75)'
};

/**
 * Calculate price range for a phase based on swing points
 * @param {Array} swings - Array of swing objects
 * @param {number} startIndex - Start swing index
 * @param {number} endIndex - End swing index
 * @param {number} paddingPercent - Padding percentage (default: 5%)
 * @returns {Object} { top, bottom, minPrice, maxPrice }
 */
function calculatePhasePriceRange(swings, startIndex, endIndex, paddingPercent = 5) {
    if (!swings || startIndex < 0 || endIndex >= swings.length || startIndex > endIndex) {
        return { top: 0, bottom: 0, minPrice: 0, maxPrice: 0 };
    }

    const phaseSwings = swings.slice(startIndex, endIndex + 1);
    const prices = phaseSwings.map(s => s.price).filter(p => p != null);
    
    if (prices.length === 0) {
        return { top: 0, bottom: 0, minPrice: 0, maxPrice: 0 };
    }

    const minPrice = Math.min(...prices);
    const maxPrice = Math.max(...prices);
    const priceRange = maxPrice - minPrice;
    
    // Add padding (default 5% above and below)
    const padding = priceRange * (paddingPercent / 100) || (maxPrice * 0.01); // Fallback to 1% of max if range is 0
    const rectTop = maxPrice + padding;
    const rectBottom = minPrice - padding;

    return { top: rectTop, bottom: rectBottom, minPrice, maxPrice };
}

/**
 * Create a rectangle shape for a phase
 * @param {Object} phase - Phase object with type, startIndex, endIndex, confidence
 * @param {Object} chartData - Chart data with x, high, low, close arrays (for candle-based phases)
 * @param {number} index - Phase index (for naming)
 * @param {Object} options - Rendering options
 * @returns {Object|null} Plotly rectangle shape or null if invalid
 */
function createPhaseRectangle(phase, chartData, index, options = {}) {
    const {
        paddingPercent = 5,
        borderWidth = 2,
        opacity = 0.3
    } = options;

    // For candle-based phases, use chartData directly
    const startIndex = phase.startIndex;
    const endIndex = phase.endIndex;
    
    if (!chartData || !chartData.x || startIndex < 0 || endIndex >= chartData.x.length || startIndex > endIndex) {
        return null;
    }

    // Get timestamps
    const startTime = new Date(chartData.x[startIndex]);
    const endTime = new Date(chartData.x[endIndex]);
    
    // Get price range from high/low of candles in this phase
    const phaseHighs = chartData.high.slice(startIndex, endIndex + 1).filter(h => h != null);
    const phaseLows = chartData.low.slice(startIndex, endIndex + 1).filter(l => l != null);
    
    if (phaseHighs.length === 0 || phaseLows.length === 0) {
        return null;
    }
    
    const minPrice = Math.min(...phaseLows);
    const maxPrice = Math.max(...phaseHighs);
    const priceRange = maxPrice - minPrice;
    
    // Add padding
    const padding = priceRange * (paddingPercent / 100) || (maxPrice * 0.01);
    const rectTop = maxPrice + padding;
    const rectBottom = minPrice - padding;

    // Get base colors
    let baseColor = PHASE_COLORS[phase.type] || 'rgba(128, 128, 128, 0.15)';
    let baseBorderColor = PHASE_BORDER_COLORS[phase.type] || 'rgba(128, 128, 128, 0.6)';
    
    // Adjust opacity based on confidence (lighter for low confidence)
    const confidence = phase.confidence != null ? phase.confidence : 1.0;
    const confidenceMultiplier = 0.3 + (confidence * 0.7); // Scale from 0.3 to 1.0 based on confidence
    
    // Adjust rgba opacity values based on confidence
    const adjustOpacity = (rgbaString, multiplier) => {
        const match = rgbaString.match(/rgba\((\d+),\s*(\d+),\s*(\d+),\s*([\d.]+)\)/);
        if (match) {
            const r = parseInt(match[1]);
            const g = parseInt(match[2]);
            const b = parseInt(match[3]);
            const originalOpacity = parseFloat(match[4]);
            const newOpacity = originalOpacity * multiplier;
            return `rgba(${r}, ${g}, ${b}, ${newOpacity.toFixed(2)})`;
        }
        return rgbaString;
    };
    
    baseColor = adjustOpacity(baseColor, confidenceMultiplier);
    baseBorderColor = adjustOpacity(baseBorderColor, confidenceMultiplier);

    return {
        type: 'rect',
        xref: 'x',
        yref: 'y',
        x0: startTime,
        y0: rectBottom,
        x1: endTime,
        y1: rectTop,
        fillcolor: baseColor,
        line: {
            color: baseBorderColor,
            width: borderWidth
        },
        layer: 'below',
        name: `phase-${index}-${phase.type.toLowerCase()}`,
        opacity: opacity * confidenceMultiplier
    };
}

/**
 * Create start and end point labels for micro phases
 * Shows timestamp and price at both start and end points
 * @param {Object} phase - Phase object with type, startIndex, endIndex
 * @param {Array} swings - Array of swing objects
 * @param {number} index - Phase index (for naming)
 * @param {Object} options - Rendering options
 * @param {Object} chartData - Chart data with x, high, low, close arrays (optional, for accurate price points)
 * @returns {Array} Array of Plotly annotations (start and end labels)
 */
function createMicroPhaseStartEndLabels(phase, swings, index, options = {}, chartData = null) {
    const {
        fontSize = 12,
        fontFamily = 'Arial, sans-serif',
        fontColor = '#ffffff',
        showConfidence = false
    } = options;

    // Micro phases use candle indices, so prefer chartData if available
    let startTimestamp, endTimestamp, startPrice, endPrice;
    
    if (chartData && chartData.x && chartData.close) {
        // Use chartData for accurate candle-based prices
        const startCandleIdx = phase.startIndex;
        const endCandleIdx = phase.endIndex;
        
        if (startCandleIdx >= 0 && startCandleIdx < chartData.x.length &&
            endCandleIdx >= 0 && endCandleIdx < chartData.x.length) {
            startTimestamp = chartData.x[startCandleIdx];
            endTimestamp = chartData.x[endCandleIdx];
            // Use close price for both start and end
            startPrice = chartData.close[startCandleIdx];
            endPrice = chartData.close[endCandleIdx];
        } else {
            return []; // Invalid indices
        }
    } else {
        // Fallback to swings (for swing-based indices)
        const startSwing = swings[phase.startIndex];
        const endSwing = swings[phase.endIndex];

        if (!startSwing || !endSwing || !startSwing.timestamp || !endSwing.timestamp) {
            return [];
        }
        
        startTimestamp = startSwing.timestamp;
        endTimestamp = endSwing.timestamp;
        startPrice = startSwing.price;
        endPrice = endSwing.price;
    }

    const phaseType = phase.type || 'Micro-Phase';
    const phaseColor = PHASE_BORDER_COLORS[phase.type] || PHASE_BORDER_COLORS['Micro-Accumulation'] || 'rgba(59, 130, 246, 0.8)';
    
    // Format timestamp for display
    const formatTimestamp = (timestamp) => {
        if (typeof timestamp === 'string') {
            return timestamp;
        }
        const date = new Date(timestamp);
        return date.toLocaleString('en-US', { 
            month: 'short', 
            day: 'numeric', 
            hour: '2-digit', 
            minute: '2-digit' 
        });
    };

    // Format price for display
    const formatPrice = (price) => {
        if (price == null) return 'N/A';
        return typeof price === 'number' ? price.toFixed(2) : price.toString();
    };

    const startTimestampFormatted = formatTimestamp(startTimestamp);
    const endTimestampFormatted = formatTimestamp(endTimestamp);
    const startPriceFormatted = formatPrice(startPrice);
    const endPriceFormatted = formatPrice(endPrice);

    const confidenceText = showConfidence && phase.confidence != null 
        ? ` (${(phase.confidence * 100).toFixed(0)}%)` 
        : '';

    // Start point label
    const startLabel = {
        x: startTimestamp,
        y: startPrice,
        text: `${phaseType} START<br>${startTimestampFormatted}<br>Price: ${startPriceFormatted}${confidenceText}`,
        showarrow: true,
        arrowhead: 2,
        arrowsize: 1.5,
        arrowwidth: 2,
        arrowcolor: phaseColor,
        ax: 0,
        ay: -40,
        bgcolor: phaseColor,
        bordercolor: phaseColor,
        borderwidth: 2,
        borderpad: 4,
        font: {
            color: fontColor,
            size: fontSize,
            family: fontFamily,
            weight: 'bold'
        },
        name: `micro-phase-start-${index}`,
        xref: 'x',
        yref: 'y',
        xanchor: 'center',
        yanchor: 'bottom'
    };

    // End point label
    const endLabel = {
        x: endTimestamp,
        y: endPrice,
        text: `${phaseType} END<br>${endTimestampFormatted}<br>Price: ${endPriceFormatted}${confidenceText}`,
        showarrow: true,
        arrowhead: 2,
        arrowsize: 1.5,
        arrowwidth: 2,
        arrowcolor: phaseColor,
        ax: 0,
        ay: 40,
        bgcolor: phaseColor,
        bordercolor: phaseColor,
        borderwidth: 2,
        borderpad: 4,
        font: {
            color: fontColor,
            size: fontSize,
            family: fontFamily,
            weight: 'bold'
        },
        name: `micro-phase-end-${index}`,
        xref: 'x',
        yref: 'y',
        xanchor: 'center',
        yanchor: 'top'
    };

    return [startLabel, endLabel];
}

/**
 * Create a label annotation for a phase (candle-based)
 * @param {Object} phase - Phase object with type, startIndex, endIndex
 * @param {Object} chartData - Chart data with x, high, low, close arrays
 * @param {number} index - Phase index (for naming)
 * @param {Object} options - Rendering options
 * @returns {Object|null} Plotly annotation or null if invalid
 */
function createPhaseLabel(phase, chartData, index, options = {}) {
    const {
        paddingPercent = 5,
        fontSize = 14,
        fontFamily = 'Arial, sans-serif',
        fontColor = '#ffffff',
        showConfidence = false
    } = options;

    const startIndex = phase.startIndex;
    const endIndex = phase.endIndex;
    
    if (!chartData || !chartData.x || startIndex < 0 || endIndex >= chartData.x.length || startIndex > endIndex) {
        return null;
    }

    // Get timestamps
    const startTime = new Date(chartData.x[startIndex]);
    const endTime = new Date(chartData.x[endIndex]);
    
    // Get price range from high/low of candles in this phase
    const phaseHighs = chartData.high.slice(startIndex, endIndex + 1).filter(h => h != null);
    const phaseLows = chartData.low.slice(startIndex, endIndex + 1).filter(l => l != null);
    
    if (phaseHighs.length === 0 || phaseLows.length === 0) {
        return null;
    }
    
    const minPrice = Math.min(...phaseLows);
    const maxPrice = Math.max(...phaseHighs);
    const priceRange = maxPrice - minPrice;
    
    // Add padding
    const padding = priceRange * (paddingPercent / 100) || (maxPrice * 0.01);
    const rectTop = maxPrice + padding;
    const rectBottom = minPrice - padding;

    // Calculate midpoint timestamp and price
    const midTimestamp = new Date(
        (startTime.getTime() + endTime.getTime()) / 2
    );
    const midPrice = (rectTop + rectBottom) / 2;

    // Build label text
    let labelText = phase.type;
    if (showConfidence && phase.confidence != null) {
        labelText += ` (${(phase.confidence * 100).toFixed(0)}%)`;
    }

    const borderColor = PHASE_BORDER_COLORS[phase.type] || 'rgba(128, 128, 128, 0.6)';
    // Make background more opaque for better visibility
    // Extract RGB values and create a more opaque background
    let bgColor = borderColor;
    if (borderColor.startsWith('rgba')) {
        // Extract RGB values and set alpha to 0.9
        const match = borderColor.match(/rgba\((\d+),\s*(\d+),\s*(\d+),\s*[\d.]+\)/);
        if (match) {
            bgColor = `rgba(${match[1]}, ${match[2]}, ${match[3]}, 0.9)`;
        }
    } else if (borderColor.startsWith('rgb')) {
        // Convert rgb to rgba with 0.9 opacity
        const match = borderColor.match(/rgb\((\d+),\s*(\d+),\s*(\d+)\)/);
        if (match) {
            bgColor = `rgba(${match[1]}, ${match[2]}, ${match[3]}, 0.9)`;
        }
    }

    return {
        x: midTimestamp,
        y: midPrice,
        text: labelText,
        showarrow: false,
        bgcolor: bgColor,
        bordercolor: borderColor,
        borderwidth: 2,
        borderpad: 4,
        font: {
            color: fontColor,
            size: fontSize,
            family: fontFamily,
            weight: 'bold'
        },
        name: `phase-label-${index}`,
        xref: 'x',
        yref: 'y',
        xanchor: 'center',
        yanchor: 'middle'
    };
}

/**
 * Remove existing phase drawings from chart layout
 * @param {Object} chartLayout - Plotly chart layout object
 */
function removePhaseDrawings(chartLayout) {
    if (!chartLayout) return;

    // Remove phase rectangles
    if (chartLayout.shapes) {
        chartLayout.shapes = chartLayout.shapes.filter(shape => 
            !shape.name || !shape.name.startsWith('phase-')
        );
    }

    // Remove phase labels (both old style and micro phase start/end labels)
    if (chartLayout.annotations) {
        chartLayout.annotations = chartLayout.annotations.filter(ann => 
            !ann.name || (!ann.name.startsWith('phase-label-') && !ann.name.startsWith('micro-phase-'))
        );
    }
}

/**
 * Render phases on the chart
 * Takes phase results from Python backend (phase_detection.py) and renders them
 * 
 * @param {Array} phases - Array of phase objects from Python backend
 *   Format: [{type: "Uptrend", startIndex: 2, endIndex: 5, confidence: 0.7, layer: "candle"}, ...]
 * @param {Object} chartData - Chart data with x, high, low, close arrays (required for candle-based phases)
 * @param {Object} chartLayout - Plotly chart layout object to modify
 * @param {Object} options - Rendering options
 * @param {number} options.paddingPercent - Padding percentage for rectangles (default: 5)
 * @param {number} options.borderWidth - Border width for rectangles (default: 2)
 * @param {number} options.opacity - Rectangle opacity (default: 0.3)
 * @param {boolean} options.clearExisting - Clear existing phase drawings first (default: true)
 * 
 * @returns {Object} { rectangles: Array, labels: Array, count: number }
 */
function renderPhases(phases, chartData, chartLayout, options = {}) {
    if (!phases || !Array.isArray(phases) || phases.length === 0) {
        return { rectangles: [], labels: [], count: 0 };
    }

    if (!chartData || !chartData.x || !chartData.high || !chartData.low) {
        console.warn('Cannot render phases: no chart data provided');
        return { rectangles: [], labels: [], count: 0 };
    }

    if (!chartLayout) {
        console.warn('Cannot render phases: no chart layout provided');
        return { rectangles: [], labels: [], count: 0 };
    }

    const {
        clearExisting = true,
        showLabels = true,
        showConfidence = false,
        fontSize = 14,
        ...renderOptions
    } = options;

    // Clear existing phase drawings if requested
    if (clearExisting) {
        removePhaseDrawings(chartLayout);
    }

    // Initialize shapes and annotations arrays if they don't exist
    if (!chartLayout.shapes) {
        chartLayout.shapes = [];
    }
    if (!chartLayout.annotations) {
        chartLayout.annotations = [];
    }

    const rectangles = [];
    const labels = [];

    // Render all phases (candle-based detection)
    phases.forEach((phase, index) => {
        // Validate phase object
        if (!phase.type || phase.startIndex == null || phase.endIndex == null) {
            console.warn(`Skipping invalid phase at index ${index}:`, phase);
            return;
        }

        // Validate candle indices
        if (phase.startIndex < 0 || phase.startIndex >= chartData.x.length ||
            phase.endIndex < 0 || phase.endIndex >= chartData.x.length ||
            phase.startIndex > phase.endIndex) {
            console.warn(`Skipping phase ${index} with invalid candle indices: ${phase.startIndex}-${phase.endIndex}`);
            return;
        }

        // Create rectangle for phase
        const rectangle = createPhaseRectangle(phase, chartData, index, renderOptions);
        if (rectangle) {
            chartLayout.shapes.push(rectangle);
            rectangles.push(rectangle);
            console.log(`  ✅ Created rectangle for ${phase.type} phase: candles ${phase.startIndex}-${phase.endIndex}`);
        } else {
            console.warn(`  ⚠️ Failed to create rectangle for phase ${index}:`, phase);
        }

        // Create label for phase if enabled
        if (showLabels) {
            const label = createPhaseLabel(phase, chartData, index, {
                ...renderOptions,
                showConfidence: showConfidence,
                fontSize: fontSize
            });
            if (label) {
                chartLayout.annotations.push(label);
                labels.push(label);
                console.log(`  ✅ Created label for ${phase.type} phase`);
            }
        }
    });

    return {
        rectangles,
        labels,
        count: rectangles.length + labels.length
    };
}

/**
 * Get phase color for a phase type
 * @param {string} phaseType - Phase type (Accumulation, Mark-Up, Distribution, Mark-Down)
 * @returns {string} Color string
 */
function getPhaseColor(phaseType) {
    return PHASE_COLORS[phaseType] || 'rgba(128, 128, 128, 0.15)';
}

/**
 * Get phase border color for a phase type
 * @param {string} phaseType - Phase type
 * @returns {string} Border color string
 */
function getPhaseBorderColor(phaseType) {
    return PHASE_BORDER_COLORS[phaseType] || 'rgba(128, 128, 128, 0.6)';
}

// Export functions
if (typeof module !== 'undefined' && module.exports) {
    module.exports = {
        renderPhases,
        removePhaseDrawings,
        createPhaseRectangle,
        createPhaseLabel,
        createMicroPhaseStartEndLabels,
        calculatePhasePriceRange,
        getPhaseColor,
        getPhaseBorderColor,
        PHASE_COLORS,
        PHASE_BORDER_COLORS
    };
}

// Also make available globally if not using modules
if (typeof window !== 'undefined') {
    window.PhaseRenderer = {
        renderPhases,
        removePhaseDrawings,
        createPhaseRectangle,
        createPhaseLabel,
        createMicroPhaseStartEndLabels,
        calculatePhasePriceRange,
        getPhaseColor,
        getPhaseBorderColor,
        PHASE_COLORS,
        PHASE_BORDER_COLORS
    };
}
