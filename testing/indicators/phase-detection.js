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
 * Colors with 30% opacity for background rectangles (Macro phases)
 * Colors with 15% opacity for micro phases (lighter, more subtle)
 */
const PHASE_COLORS = {
    // Basic trend phases
    'Uptrend': 'rgba(16, 185, 129, 0.30)',            // Green - uptrend (HH and HL)
    'Downtrend': 'rgba(239, 68, 68, 0.30)',          // Red - downtrend (LL and LH)
    // Macro phases (Wyckoff-based) - for future use
    'Accumulation': 'rgba(59, 130, 246, 0.30)',      // Blue - accumulation (after downtrend)
    'Mark-Up': 'rgba(16, 185, 129, 0.30)',            // Green - mark-up (follows accumulation)
    'Distribution': 'rgba(245, 158, 11, 0.30)',       // Orange - distribution (after uptrend)
    'Mark-Down': 'rgba(239, 68, 68, 0.30)',          // Red - mark-down (follows distribution)
    // Micro phases (Behavioral, short-term) - lighter opacity
    'Micro-Accumulation': 'rgba(59, 130, 246, 0.15)',  // Light blue - micro accumulation
    'Micro-Distribution': 'rgba(245, 158, 11, 0.15)',  // Light orange - micro distribution
    // Legacy support
    'Advancing': 'rgba(16, 185, 129, 0.30)',
    'Declining': 'rgba(239, 68, 68, 0.30)'
};

/**
 * Phase border color configuration
 * Colors with 75% opacity for rectangle borders (Macro phases)
 * Colors with 40% opacity for micro phases (thinner, more subtle)
 */
const PHASE_BORDER_COLORS = {
    // Basic trend phases
    'Uptrend': 'rgba(16, 185, 129, 0.75)',
    'Downtrend': 'rgba(239, 68, 68, 0.75)',
    // Macro phases
    'Accumulation': 'rgba(59, 130, 246, 0.75)',
    'Mark-Up': 'rgba(16, 185, 129, 0.75)',
    'Distribution': 'rgba(245, 158, 11, 0.75)',
    'Mark-Down': 'rgba(239, 68, 68, 0.75)',
    // Micro phases - lighter borders
    'Micro-Accumulation': 'rgba(59, 130, 246, 0.40)',
    'Micro-Distribution': 'rgba(245, 158, 11, 0.40)',
    // Legacy support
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
 * @param {Array} swings - Array of swing objects
 * @param {number} index - Phase index (for naming)
 * @param {Object} options - Rendering options
 * @returns {Object|null} Plotly rectangle shape or null if invalid
 */
function createPhaseRectangle(phase, swings, index, options = {}) {
    const {
        paddingPercent = 5,
        borderWidth = 2,
        opacity = 0.3
    } = options;

    const startSwing = swings[phase.startIndex];
    const endSwing = swings[phase.endIndex];

    if (!startSwing || !endSwing || !startSwing.timestamp || !endSwing.timestamp) {
        return null;
    }

    const priceRange = calculatePhasePriceRange(swings, phase.startIndex, phase.endIndex, paddingPercent);
    
    if (priceRange.top === 0 && priceRange.bottom === 0) {
        return null;
    }

    // Use different styling for micro phases
    const isMicro = phase.layer === 'micro' || phase.type?.startsWith('Micro-');
    const baseColor = PHASE_COLORS[phase.type] || 'rgba(128, 128, 128, 0.15)';
    const baseBorderColor = PHASE_BORDER_COLORS[phase.type] || 'rgba(128, 128, 128, 0.6)';
    
    // Micro phases: thinner borders, lighter colors
    const effectiveBorderWidth = isMicro ? Math.max(1, borderWidth * 0.5) : borderWidth;
    const effectiveOpacity = isMicro ? opacity * 0.5 : opacity;
    
    const color = baseColor;
    const borderColor = baseBorderColor;

    return {
        type: 'rect',
        xref: 'x',
        yref: 'y',
        x0: startSwing.timestamp,
        y0: priceRange.bottom,
        x1: endSwing.timestamp,
        y1: priceRange.top,
        fillcolor: color,
        line: {
            color: borderColor,
            width: effectiveBorderWidth
        },
        layer: 'below',
        name: `phase-${index}-${isMicro ? 'micro' : 'macro'}`,
        opacity: effectiveOpacity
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
 * Create a label annotation for a phase (legacy function, kept for compatibility)
 * @param {Object} phase - Phase object with type, startIndex, endIndex
 * @param {Array} swings - Array of swing objects
 * @param {number} index - Phase index (for naming)
 * @param {Object} options - Rendering options
 * @returns {Object|null} Plotly annotation or null if invalid
 */
function createPhaseLabel(phase, swings, index, options = {}) {
    const {
        paddingPercent = 5,
        fontSize = 14,
        fontFamily = 'Arial, sans-serif',
        fontColor = '#ffffff',
        showConfidence = false
    } = options;

    const startSwing = swings[phase.startIndex];
    const endSwing = swings[phase.endIndex];

    if (!startSwing || !endSwing || !startSwing.timestamp || !endSwing.timestamp) {
        return null;
    }

    const priceRange = calculatePhasePriceRange(swings, phase.startIndex, phase.endIndex, paddingPercent);
    
    if (priceRange.top === 0 && priceRange.bottom === 0) {
        return null;
    }

    // Calculate midpoint timestamp and price
    const midTimestamp = new Date(
        (new Date(startSwing.timestamp).getTime() + new Date(endSwing.timestamp).getTime()) / 2
    );
    const midPrice = (priceRange.top + priceRange.bottom) / 2;

    // Build label text
    let labelText = phase.type;
    if (showConfidence && phase.confidence != null) {
        labelText += ` (${(phase.confidence * 100).toFixed(0)}%)`;
    }

    const borderColor = PHASE_BORDER_COLORS[phase.type] || 'rgba(128, 128, 128, 0.6)';
    const bgColor = borderColor.replace('0.75', '0.9'); // Slightly more opaque for label background

    return {
        x: midTimestamp,
        y: midPrice,
        text: labelText,
        showarrow: false,
        bgcolor: bgColor,
        bordercolor: borderColor,
        borderwidth: 2,
        font: {
            color: fontColor,
            size: fontSize,
            family: fontFamily,
            weight: 'bold'
        },
        name: `phase-label-${index}`,
        xref: 'x',
        yref: 'y'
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
 *   Format: [{type: "Accumulation", startIndex: 2, endIndex: 5, confidence: 0.7, layer: "micro"}, ...]
 * @param {Array} swings - Array of swing objects (for timestamp/price lookup)
 * @param {Object} chartLayout - Plotly chart layout object to modify
 * @param {Object} options - Rendering options
 * @param {Object} options.chartData - Chart data with x, high, low, close arrays (for micro phase price points)
 * @param {number} options.paddingPercent - Padding percentage for rectangles (default: 5)
 * @param {number} options.borderWidth - Border width for rectangles (default: 2)
 * @param {number} options.opacity - Rectangle opacity (default: 0.3)
 * @param {number} options.fontSize - Label font size (default: 14)
 * @param {boolean} options.showConfidence - Show confidence percentage in labels (default: false)
 * @param {boolean} options.clearExisting - Clear existing phase drawings first (default: true)
 * 
 * @returns {Object} { rectangles: Array, labels: Array, count: number }
 */
function renderPhases(phases, swings, chartLayout, options = {}) {
    if (!phases || !Array.isArray(phases) || phases.length === 0) {
        return { rectangles: [], labels: [], count: 0 };
    }

    if (!swings || !Array.isArray(swings) || swings.length === 0) {
        console.warn('Cannot render phases: no swings provided');
        return { rectangles: [], labels: [], count: 0 };
    }

    if (!chartLayout) {
        console.warn('Cannot render phases: no chart layout provided');
        return { rectangles: [], labels: [], count: 0 };
    }

    const {
        clearExisting = true,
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

    // Filter to only show micro phases
    const microPhases = phases.filter(phase => phase.layer === 'micro');
    
    if (microPhases.length === 0) {
        console.log('No micro phases to render');
        return { rectangles: [], labels: [], count: 0 };
    }

    // Render each micro phase
    microPhases.forEach((phase, index) => {
        // Validate phase object
        if (!phase.type || phase.startIndex == null || phase.endIndex == null) {
            console.warn(`Skipping invalid phase at index ${index}:`, phase);
            return;
        }

        // Validate swing indices
        if (phase.startIndex < 0 || phase.startIndex >= swings.length ||
            phase.endIndex < 0 || phase.endIndex >= swings.length ||
            phase.startIndex > phase.endIndex) {
            console.warn(`Skipping phase ${index} with invalid swing indices: ${phase.startIndex}-${phase.endIndex}`);
            return;
        }

        const isMicro = phase.layer === 'micro' || phase.type?.startsWith('Micro-');
        
        // Only render micro phases (macro phases are filtered out above)
        if (!isMicro) {
            return; // Skip if somehow not micro
        }

        // Create rectangle for micro phase
        const rectangle = createPhaseRectangle(phase, swings, index, renderOptions);
        if (rectangle) {
            chartLayout.shapes.push(rectangle);
            rectangles.push(rectangle);
            console.log(`  ✅ Created rectangle for ${phase.type} phase: ${phase.startIndex}-${phase.endIndex}`);
        } else {
            console.warn(`  ⚠️ Failed to create rectangle for phase ${index}:`, phase);
        }
    });

    return {
        rectangles,
        labels,
        count: rectangles.length + labels.length,
        microCount: microPhases.length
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
