/**
 * Events Detection Rendering Module
 * Renders trading events (structure breaks, range break attempts, momentum shifts) on the chart
 */

/**
 * Momentum shift label mapping - defensive layer to prevent confusion
 * Maps transition subtypes to human-readable labels with directional arrows
 */
const momentumLabelMap = {
    'to_bullish': 'Momentum Shift ↗ Bullish',
    'to_bearish': 'Momentum Shift ↘ Bearish',
    'to_neutral': 'Momentum Shift → Neutral',
    // Backward compatibility with legacy format
    'bullish': 'Momentum Shift ↗ Bullish',
    'bearish': 'Momentum Shift ↘ Bearish',
    'neutral': 'Momentum Shift → Neutral'
};

/**
 * Event color configuration
 */
const EVENT_COLORS = {
    'structureBreak': {
        'BOS': 'rgba(34, 197, 94, 0.8)',      // Green - Break of Structure
        'CHOCH': 'rgba(239, 68, 68, 0.9)'     // Red - Change of Character
    },
    'rangeBreakAttempt': {
        'bullish': 'rgba(59, 130, 246, 0.8)',  // Blue - Upward break
        'bearish': 'rgba(239, 68, 68, 0.8)'    // Red - Downward break
    },
    'momentumShift': {
        'to_bullish': 'rgba(34, 197, 94, 0.7)',   // Green - Transition to bullish
        'to_bearish': 'rgba(239, 68, 68, 0.7)',   // Red - Transition to bearish
        'to_neutral': 'rgba(156, 163, 175, 0.6)', // Gray - Transition to neutral
        // Backward compatibility
        'bullish': 'rgba(34, 197, 94, 0.7)',
        'bearish': 'rgba(239, 68, 68, 0.7)',
        'neutral': 'rgba(156, 163, 175, 0.6)'
    }
};

/**
 * Create a marker shape for an event
 * @param {Object} event - Event object with index, timestamp, type, subtype, price, etc.
 * @param {Object} chartData - Chart data with x, high, low, close arrays
 * @param {Object} options - Rendering options
 * @returns {Object|null} Plotly shape and annotation or null if invalid
 */
function createEventMarker(event, chartData, options = {}) {
    const {
        markerSize = 12,
        showLabels = true,
        fontSize = 10,
        labelOffset = 0.02
    } = options;

    if (!chartData || !chartData.x || event.index < 0 || event.index >= chartData.x.length) {
        return null;
    }

    const timestamp = new Date(chartData.x[event.index]);
    const eventType = event.event_type || event.eventType;
    const eventSubtype = event.event_subtype || event.subtype;
    
    // Get price - use event price or fallback to close
    let price = event.price;
    if (!price && chartData.close && event.index < chartData.close.length) {
        price = chartData.close[event.index];
    }
    
    if (!price) {
        return null;
    }

    // Determine marker color and label based on event type and subtype
    let markerColor = 'rgba(128, 128, 128, 0.6)';
    let labelText = '';
    let markerSymbol = 'circle';
    
    if (eventType === 'structureBreak') {
        if (eventSubtype === 'BOS') {
            markerColor = EVENT_COLORS['structureBreak']['BOS'];
            labelText = 'BOS';
            markerSymbol = 'triangle-up';
        } else if (eventSubtype === 'CHOCH') {
            markerColor = EVENT_COLORS['structureBreak']['CHOCH'];
            labelText = 'CHOCH';
            markerSymbol = 'triangle-down';
        }
    } else if (eventType === 'rangeBreakAttempt') {
        if (eventSubtype === 'bullish') {
            markerColor = EVENT_COLORS['rangeBreakAttempt']['bullish'];
            labelText = 'RANGE BREAK ↑';
            markerSymbol = 'arrow-up';
        } else if (eventSubtype === 'bearish') {
            markerColor = EVENT_COLORS['rangeBreakAttempt']['bearish'];
            labelText = 'RANGE BREAK ↓';
            markerSymbol = 'arrow-down';
        }
    } else if (eventType === 'momentumShift') {
        // Use defensive mapping layer for labels
        const metadata = event.metadata || {};
        const fromDirection = metadata.from_direction || 'unknown';
        const toDirection = metadata.to_direction || 'unknown';
        
        // Get label from mapping (handles both new and legacy formats)
        labelText = momentumLabelMap[eventSubtype] || `Momentum Shift → ${toDirection}`;
        
        // Determine color and symbol based on subtype
        // Support both new transition format ("to_bullish") and legacy format ("bullish")
        const subtypeKey = eventSubtype || '';
        const isToBullish = subtypeKey === 'to_bullish' || subtypeKey === 'bullish';
        const isToBearish = subtypeKey === 'to_bearish' || subtypeKey === 'bearish';
        const isToNeutral = subtypeKey === 'to_neutral' || subtypeKey === 'neutral';
        
        if (isToBullish) {
            markerColor = EVENT_COLORS['momentumShift']['to_bullish'] || EVENT_COLORS['momentumShift']['bullish'];
            markerSymbol = 'diamond';
        } else if (isToBearish) {
            markerColor = EVENT_COLORS['momentumShift']['to_bearish'] || EVENT_COLORS['momentumShift']['bearish'];
            markerSymbol = 'diamond';
        } else if (isToNeutral) {
            markerColor = EVENT_COLORS['momentumShift']['to_neutral'] || EVENT_COLORS['momentumShift']['neutral'];
            markerSymbol = 'square';
        } else {
            // Fallback for unknown subtypes
            markerColor = EVENT_COLORS['momentumShift']['to_neutral'] || 'rgba(156, 163, 175, 0.6)';
            markerSymbol = 'square';
        }
    }

    // Adjust opacity based on confidence and recency
    const confidence = event.confidence || 0.5;
    const isRecent = event.is_recent || event.isRecent || false;
    const baseOpacity = 0.6 + confidence * 0.4;
    const opacity = isRecent ? Math.min(1.0, baseOpacity + 0.2) : baseOpacity;
    
    const rgbaMatch = markerColor.match(/rgba\((\d+),\s*(\d+),\s*(\d+),\s*([\d.]+)\)/);
    if (rgbaMatch) {
        markerColor = `rgba(${rgbaMatch[1]}, ${rgbaMatch[2]}, ${rgbaMatch[3]}, ${opacity})`;
    }

    // Create marker shape - use a vertical line to mark the event
    // Calculate price range for proper sizing
    const priceRange = chartData.high && chartData.low && event.index < chartData.high.length
        ? (chartData.high[event.index] - chartData.low[event.index]) || (price * 0.01)
        : price * 0.01;
    
    const shape = {
        type: 'line',
        xref: 'x',
        yref: 'y',
        x0: timestamp,
        y0: price - priceRange * 0.3,  // Extend below price
        x1: timestamp,
        y1: price + priceRange * 0.3,  // Extend above price
        line: {
            color: markerColor,
            width: 4  // Thicker line for visibility
        },
        layer: 'above',
        name: `event-${eventType}-${event.index}`,
        opacity: opacity
    };

    // Create label annotation
    const annotations = [];
    if (showLabels && labelText) {
        // Calculate price range for better label positioning
        const priceRange = chartData.high && chartData.low && event.index < chartData.high.length
            ? (chartData.high[event.index] - chartData.low[event.index]) || (price * 0.02)
            : price * 0.02;
        
        // Position label above or below based on event type
        // Handle both new transition format and legacy format for momentum shifts
        const momentumIsBearish = eventType === 'momentumShift' && (
            eventSubtype === 'bearish' || 
            eventSubtype === 'to_bearish' ||
            (event.metadata && event.metadata.to_direction === 'bearish')
        );
        const isBearish = (eventType === 'rangeBreakAttempt' && eventSubtype === 'bearish') ||
                         momentumIsBearish ||
                         (eventType === 'structureBreak' && eventSubtype === 'CHOCH');
        
        const labelY = isBearish
            ? price - priceRange * 0.5  // Below for bearish events
            : price + priceRange * 0.5;  // Above for bullish/other events
        
        annotations.push({
            xref: 'x',
            yref: 'y',
            x: timestamp,
            y: labelY,
            text: labelText,
            showarrow: true,
            arrowhead: 2,
            arrowsize: 1.5,
            arrowwidth: 2,
            arrowcolor: markerColor,
            ax: 0,
            ay: isBearish ? 30 : -30,  // Longer arrow for better visibility
            font: {
                color: markerColor,
                size: fontSize + 1,  // Slightly larger font
                weight: 'bold',
                family: 'Arial, sans-serif'
            },
            bgcolor: 'rgba(255, 255, 255, 0.95)',  // More opaque background
            bordercolor: markerColor,
            borderwidth: 2,
            borderpad: 4,  // More padding
            xanchor: 'center',
            yanchor: isBearish ? 'top' : 'bottom',
            name: `event-label-${eventType}-${event.index}`,
            layer: 'above'  // Ensure labels are above other elements
        });
    }

    return { shape, annotations };
}

/**
 * Render events on the chart
 * @param {Object} eventsData - Events data from backend
 * @param {Object} chartData - Chart data with x, high, low, close arrays
 * @param {Object} chartLayout - Plotly chart layout object
 * @param {Object} options - Rendering options
 * @returns {Object} Rendering result with counts and shapes/annotations
 */
function renderEvents(eventsData, chartData, chartLayout, options = {}) {
    const {
        clearExisting = true,
        showStructureBreaks = true,
        showRangeBreakAttempts = true,
        showMomentumShifts = true,
        showLabels = true,
        markerSize = 12,
        fontSize = 10
    } = options;

    if (!eventsData || !eventsData.eventDetails) {
        console.warn('No events data to render');
        return {
            count: 0,
            structureBreaks: 0,
            rangeBreakAttempts: 0,
            momentumShifts: 0,
            shapes: [],
            annotations: []
        };
    }

    let shapes = chartLayout.shapes || [];
    let annotations = chartLayout.annotations || [];

    // Clear existing event shapes and annotations
    if (clearExisting) {
        shapes = shapes.filter(s => !s.name || !s.name.startsWith('event-'));
        annotations = annotations.filter(a => !a.name || !a.name.startsWith('event-label-'));
    }

    const eventDetails = eventsData.eventDetails;
    let totalCount = 0;
    let structureBreakCount = 0;
    let rangeBreakAttemptCount = 0;
    let momentumShiftCount = 0;

    // Render structure breaks
    if (showStructureBreaks && eventDetails.structureBreaks) {
        eventDetails.structureBreaks.forEach((event) => {
            const renderOutput = createEventMarker(
                { ...event, event_type: 'structureBreak' },
                chartData,
                { markerSize, showLabels, fontSize }
            );
            if (renderOutput && renderOutput.shape) {
                shapes.push(renderOutput.shape);
                annotations.push(...(renderOutput.annotations || []));
                totalCount++;
                structureBreakCount++;
            }
        });
    }

    // Render range break attempts
    if (showRangeBreakAttempts && eventDetails.rangeBreakAttempts) {
        eventDetails.rangeBreakAttempts.forEach((event) => {
            const renderOutput = createEventMarker(
                { ...event, event_type: 'rangeBreakAttempt' },
                chartData,
                { markerSize, showLabels, fontSize }
            );
            if (renderOutput && renderOutput.shape) {
                shapes.push(renderOutput.shape);
                annotations.push(...(renderOutput.annotations || []));
                totalCount++;
                rangeBreakAttemptCount++;
            }
        });
    }

    // Render momentum shifts
    if (showMomentumShifts && eventDetails.momentumShifts) {
        eventDetails.momentumShifts.forEach((event) => {
            const renderOutput = createEventMarker(
                { ...event, event_type: 'momentumShift' },
                chartData,
                { markerSize, showLabels, fontSize }
            );
            if (renderOutput && renderOutput.shape) {
                shapes.push(renderOutput.shape);
                annotations.push(...(renderOutput.annotations || []));
                totalCount++;
                momentumShiftCount++;
            }
        });
    }

    chartLayout.shapes = shapes;
    chartLayout.annotations = annotations;

    return {
        count: totalCount,
        structureBreaks: structureBreakCount,
        rangeBreakAttempts: rangeBreakAttemptCount,
        momentumShifts: momentumShiftCount,
        shapes: shapes,
        annotations: annotations
    };
}

// Export functions for use in other modules
if (typeof module !== 'undefined' && module.exports) {
    module.exports = {
        renderEvents
    };
}

