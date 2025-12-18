/**
 * Events Detection Rendering Module (D3.js Version - Optimized)
 * 
 * IMPROVEMENTS:
 * - Viewport filtering (only visible events)
 * - Data joins (efficient updates)
 * - Auto-update support
 * - Confidence-based filtering
 * - Configurable styling
 * - Hover tooltips
 * - ATR-based sizing
 * 
 * Version: 2.0 (Production-Ready)
 */

const EVENT_COLORS_D3 = {
    'BOS': 'rgba(34, 197, 94, 0.9)',
    'CHOCH': 'rgba(239, 68, 68, 0.9)',
    'bullish': 'rgba(59, 130, 246, 0.8)',
    'bearish': 'rgba(239, 68, 68, 0.8)',
    'to_bullish': 'rgba(34, 197, 94, 0.7)',
    'to_bearish': 'rgba(239, 68, 68, 0.7)',
    'to_neutral': 'rgba(156, 163, 175, 0.6)'
};

/**
 * Filter events to visible viewport
 */
function filterVisibleEvents(eventsData, chartData, xScale) {
    if (!eventsData || !eventsData.eventDetails || !chartData || !chartData.x) {
        return [];
    }
    
    const xDomain = xScale.domain();
    const xMin = xDomain[0].getTime();
    const xMax = xDomain[1].getTime();
    
    // Add margin
    const xMarginMs = (xMax - xMin) * 0.05;
    
    // Flatten all event types into single array
    const allEvents = [
        ...(eventsData.eventDetails.structureBreaks || []).map(e => ({...e, eventType: 'structureBreak'})),
        ...(eventsData.eventDetails.rangeBreakAttempts || []).map(e => ({...e, eventType: 'rangeBreakAttempt'})),
        ...(eventsData.eventDetails.momentumShifts || []).map(e => ({...e, eventType: 'momentumShift'}))
    ];
    
    // Filter to visible
    return allEvents.filter(event => {
        if (event.index < 0 || event.index >= chartData.x.length) return false;
        
        const timestamp = new Date(chartData.x[event.index]);
        const timeMs = timestamp.getTime();
        
        return timeMs >= (xMin - xMarginMs) && timeMs <= (xMax + xMarginMs);
    });
}

/**
 * Get event styling information
 */
function getEventStyle(event) {
    const eventType = event.eventType || event.event_type;
    const eventSubtype = event.event_subtype || event.subtype;
    
    let color = '#9ca3af';
    let label = '';
    let symbol = 'circle';
    let isBearish = false;
    
    if (eventType === 'structureBreak') {
        if (eventSubtype === 'BOS') {
            color = EVENT_COLORS_D3['BOS'];
            label = 'BOS';
            symbol = 'triangle-up';
        } else if (eventSubtype === 'CHOCH') {
            color = EVENT_COLORS_D3['CHOCH'];
            label = 'CHOCH';
            symbol = 'triangle-down';
            isBearish = true;
        }
    } else if (eventType === 'rangeBreakAttempt') {
        color = EVENT_COLORS_D3[eventSubtype] || EVENT_COLORS_D3['bullish'];
        label = `RNG ${eventSubtype === 'bullish' ? '↑' : '↓'}`;
        isBearish = eventSubtype === 'bearish';
    } else if (eventType === 'momentumShift') {
        color = EVENT_COLORS_D3[eventSubtype] || EVENT_COLORS_D3['to_neutral'];
        const arrow = eventSubtype === 'to_bullish' ? '↗' :
                     eventSubtype === 'to_bearish' ? '↘' : '→';
        label = `MOM ${arrow}`;
        isBearish = eventSubtype === 'to_bearish';
    }
    
    return { color, label, symbol, isBearish };
}

/**
 * Calculate marker size based on ATR
 */
function calculateMarkerSize(chartData, index, baseSize = 1.0) {
    if (!chartData.high || !chartData.low || index >= chartData.high.length) {
        return baseSize;
    }
    
    // Use candle range as proxy for ATR if ATR not available
    const candleRange = chartData.high[index] - chartData.low[index];
    const close = chartData.close[index];
    
    if (close > 0) {
        const rangePercent = candleRange / close;
        // Scale marker based on volatility
        return baseSize * (0.8 + rangePercent * 20);  // Adjust multiplier as needed
    }
    
    return baseSize;
}

/**
 * Optimized events rendering with all enhancements
 */
function renderEventsD3Optimized(eventsData, chartData, overlay, xScale, yScale, options = {}) {
    const {
        clearExisting = false,
        viewportFilter = true,
        showLabels = true,
        showStructureBreaks = true,
        showRangeBreakAttempts = true,
        showMomentumShifts = true,
        minConfidence = 0.0,
        markerSize = 1.0,
        useATRSizing = true,
        showTooltips = false
    } = options;
    
    if (!eventsData || !eventsData.eventDetails) {
        overlay.selectAll('.events-layer').remove();
        return { count: 0 };
    }
    
    // Filter to visible
    let visibleEvents = viewportFilter ?
        filterVisibleEvents(eventsData, chartData, xScale) :
        [
            ...(eventsData.eventDetails.structureBreaks || []).map(e => ({...e, eventType: 'structureBreak'})),
            ...(eventsData.eventDetails.rangeBreakAttempts || []).map(e => ({...e, eventType: 'rangeBreakAttempt'})),
            ...(eventsData.eventDetails.momentumShifts || []).map(e => ({...e, eventType: 'momentumShift'}))
        ];
    
    // Filter by event type
    visibleEvents = visibleEvents.filter(event => {
        const eventType = event.eventType || event.event_type;
        if (eventType === 'structureBreak' && !showStructureBreaks) return false;
        if (eventType === 'rangeBreakAttempt' && !showRangeBreakAttempts) return false;
        if (eventType === 'momentumShift' && !showMomentumShifts) return false;
        return true;
    });
    
    // Filter by confidence
    if (minConfidence > 0) {
        visibleEvents = visibleEvents.filter(e => (e.confidence || 0) >= minConfidence);
    }
    
    if (visibleEvents.length === 0) {
        overlay.selectAll('.events-layer').remove();
        return { count: 0 };
    }
    
    // Create or get layer
    let eventsLayer = overlay.select('.events-layer');
    if (eventsLayer.empty()) {
        eventsLayer = overlay.append('g')
            .attr('class', 'events-layer');
    }
    
    // ========================================
    // DRAW EVENT MARKERS (using data joins)
    // ========================================
    
    const markers = eventsLayer.selectAll('.event-group')
        .data(visibleEvents, d => `${d.eventType || d.event_type}-${d.index}`);
    
    // Exit
    markers.exit().remove();
    
    // Enter
    const markersEnter = markers.enter()
        .append('g')
        .attr('class', 'event-group');
    
    // Add line
    markersEnter.append('line')
        .attr('class', 'event-marker');
    
    // Add symbol
    markersEnter.append('g')
        .attr('class', 'event-symbol-group');
    
    // Add label
    if (showLabels) {
        markersEnter.append('text')
            .attr('class', 'event-label');
    }
    
    // Update (enter + update)
    const markersUpdate = markersEnter.merge(markers);
    
    // Position groups
    markersUpdate.attr('transform', d => {
        const timestamp = new Date(chartData.x[d.index]);
        const x = xScale(timestamp);
        return `translate(${x}, 0)`;
    });
    
    // Update lines
    markersUpdate.select('.event-marker')
        .attr('x1', 0)
        .attr('x2', 0)
        .attr('y1', d => {
            const price = d.price || chartData.close[d.index];
            const size = useATRSizing ? 
                calculateMarkerSize(chartData, d.index, markerSize) : 
                markerSize;
            const range = (chartData.high[d.index] - chartData.low[d.index]) * size;
            return yScale(price - range * 0.3);
        })
        .attr('y2', d => {
            const price = d.price || chartData.close[d.index];
            const size = useATRSizing ? 
                calculateMarkerSize(chartData, d.index, markerSize) : 
                markerSize;
            const range = (chartData.high[d.index] - chartData.low[d.index]) * size;
            return yScale(price + range * 0.3);
        })
        .attr('stroke', d => {
            const style = getEventStyle(d);
            return style.color;
        })
        .attr('stroke-width', d => {
            const confidence = d.confidence || 0.5;
            return 2 + confidence * 2;  // 2-4px based on confidence
        })
        .attr('stroke-opacity', d => {
            const confidence = d.confidence || 0.5;
            const isRecent = d.is_recent || d.isRecent || false;
            return isRecent ? Math.min(1.0, confidence + 0.2) : confidence;
        })
        .style('pointer-events', 'stroke');
    
    // Update symbols
    markersUpdate.select('.event-symbol-group').each(function(d) {
        const symbolGroup = d3.select(this);
        const style = getEventStyle(d);
        const price = d.price || chartData.close[d.index];
        const size = useATRSizing ? 
            calculateMarkerSize(chartData, d.index, markerSize) : 
            markerSize;
        const range = (chartData.high[d.index] - chartData.low[d.index]) * size;
        
        // Clear existing symbol
        symbolGroup.selectAll('*').remove();
        
        // Draw appropriate symbol
        if (style.symbol === 'triangle-up') {
            const y = yScale(price + range * 0.3) - 8;
            symbolGroup.append('path')
                .attr('d', `M 0 ${y} L -6 ${y + 12} L 6 ${y + 12} Z`)
                .attr('fill', style.color)
                .attr('opacity', d.confidence || 0.7)
                .style('pointer-events', 'none');
        } else if (style.symbol === 'triangle-down') {
            const y = yScale(price - range * 0.3) + 8;
            symbolGroup.append('path')
                .attr('d', `M 0 ${y} L -6 ${y - 12} L 6 ${y - 12} Z`)
                .attr('fill', style.color)
                .attr('opacity', d.confidence || 0.7)
                .style('pointer-events', 'none');
        } else {
            const y = yScale(price);
            symbolGroup.append('circle')
                .attr('cx', 0)
                .attr('cy', y)
                .attr('r', 5 * size)
                .attr('fill', style.color)
                .attr('opacity', d.confidence || 0.7)
                .style('pointer-events', 'none');
        }
    });
    
    // Update labels
    if (showLabels) {
        markersUpdate.select('.event-label')
            .attr('x', 0)
            .attr('y', d => {
                const style = getEventStyle(d);
                const price = d.price || chartData.close[d.index];
                const size = useATRSizing ? 
                    calculateMarkerSize(chartData, d.index, markerSize) : 
                    markerSize;
                const range = (chartData.high[d.index] - chartData.low[d.index]) * size;
                
                return style.isBearish ?
                    yScale(price - range * 0.5) :
                    yScale(price + range * 0.5);
            })
            .attr('text-anchor', 'middle')
            .attr('fill', d => getEventStyle(d).color)
            .attr('font-size', 9)
            .attr('font-weight', 'bold')
            .attr('opacity', d => d.confidence || 0.7)
            .style('pointer-events', 'none')
            .text(d => getEventStyle(d).label);
    } else {
        markersUpdate.select('.event-label').remove();
    }
    
    // ========================================
    // TOOLTIPS (optional)
    // ========================================
    if (showTooltips) {
        markersUpdate.on('mouseenter', function(event, d) {
            const tooltip = d3.select('body').append('div')
                .attr('class', 'event-tooltip')
                .style('position', 'absolute')
                .style('background', 'rgba(0, 0, 0, 0.8)')
                .style('color', 'white')
                .style('padding', '8px')
                .style('border-radius', '4px')
                .style('font-size', '12px')
                .style('pointer-events', 'none')
                .style('z-index', '1000');
            
            const style = getEventStyle(d);
            tooltip.html(`
                <strong>${style.label}</strong><br/>
                Confidence: ${((d.confidence || 0) * 100).toFixed(0)}%<br/>
                Strength: ${((d.event_strength || 0) * 100).toFixed(0)}%<br/>
                ${d.bars_ago !== undefined ? `${d.bars_ago} bars ago` : ''}
            `);
            
            tooltip.style('left', (event.pageX + 10) + 'px')
                .style('top', (event.pageY - 10) + 'px');
        })
        .on('mousemove', function(event) {
            d3.select('.event-tooltip')
                .style('left', (event.pageX + 10) + 'px')
                .style('top', (event.pageY - 10) + 'px');
        })
        .on('mouseleave', function() {
            d3.select('.event-tooltip').remove();
        });
    }
    
    return {
        count: visibleEvents.length,
        structureBreaks: visibleEvents.filter(e => (e.eventType || e.event_type) === 'structureBreak').length,
        rangeBreakAttempts: visibleEvents.filter(e => (e.eventType || e.event_type) === 'rangeBreakAttempt').length,
        momentumShifts: visibleEvents.filter(e => (e.eventType || e.event_type) === 'momentumShift').length
    };
}

/**
 * Setup auto-update for events on zoom/pan
 */
function setupEventsAutoUpdate(eventsData, chartData, overlay, xScale, yScale, zoom, options = {}) {
    let cachedEventsData = eventsData;
    let cachedChartData = chartData;
    let cachedOptions = options;
    
    const update = () => {
        renderEventsD3Optimized(
            cachedEventsData,
            cachedChartData,
            overlay,
            xScale,
            yScale,
            cachedOptions
        );
    };
    
    zoom.on('zoom.events', () => {
        update();
    });
    
    update();
    
    return {
        update: () => update(),
        setData: (newEventsData, newChartData) => {
            cachedEventsData = newEventsData;
            if (newChartData) cachedChartData = newChartData;
            update();
        },
        setOptions: (newOptions) => {
            cachedOptions = { ...cachedOptions, ...newOptions };
            update();
        }
    };
}

/**
 * Filter events by confidence
 */
function filterEventsByConfidence(eventsData, minConfidence) {
    if (!eventsData || !eventsData.eventDetails) return eventsData;
    
    return {
        eventDetails: {
            structureBreaks: (eventsData.eventDetails.structureBreaks || [])
                .filter(e => (e.confidence || 0) >= minConfidence),
            rangeBreakAttempts: (eventsData.eventDetails.rangeBreakAttempts || [])
                .filter(e => (e.confidence || 0) >= minConfidence),
            momentumShifts: (eventsData.eventDetails.momentumShifts || [])
                .filter(e => (e.confidence || 0) >= minConfidence)
        }
    };
}

/**
 * Get recent events
 */
function getRecentEvents(eventsData, maxBarsAgo = 10) {
    if (!eventsData || !eventsData.eventDetails) return [];
    
    const allEvents = [
        ...(eventsData.eventDetails.structureBreaks || []),
        ...(eventsData.eventDetails.rangeBreakAttempts || []),
        ...(eventsData.eventDetails.momentumShifts || [])
    ];
    
    return allEvents
        .filter(e => (e.bars_ago || 0) <= maxBarsAgo)
        .sort((a, b) => (a.bars_ago || 0) - (b.bars_ago || 0));
}

/**
 * Backward compatible wrapper
 */
function renderEventsD3(eventsData, chartData, overlay, xScale, yScale, options = {}) {
    return renderEventsD3Optimized(eventsData, chartData, overlay, xScale, yScale, options);
}

// Export
if (typeof window !== 'undefined') {
    window.renderEventsD3 = renderEventsD3;
    window.renderEventsD3Optimized = renderEventsD3Optimized;
    window.setupEventsAutoUpdate = setupEventsAutoUpdate;
    window.filterEventsByConfidence = filterEventsByConfidence;
    window.getRecentEvents = getRecentEvents;
}

if (typeof module !== 'undefined' && module.exports) {
    module.exports = {
        renderEventsD3,
        renderEventsD3Optimized,
        setupEventsAutoUpdate,
        filterEventsByConfidence,
        getRecentEvents
    };
}
