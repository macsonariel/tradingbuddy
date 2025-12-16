/**
 * Events Detection Rendering Module (D3.js Version)
 */
const EVENT_COLORS_D3 = {
    'BOS': 'rgba(34, 197, 94, 0.8)',
    'CHOCH': 'rgba(239, 68, 68, 0.9)',
    'bullish': 'rgba(59, 130, 246, 0.8)',
    'bearish': 'rgba(239, 68, 68, 0.8)',
    'to_bullish': 'rgba(34, 197, 94, 0.7)',
    'to_bearish': 'rgba(239, 68, 68, 0.7)',
    'to_neutral': 'rgba(156, 163, 175, 0.6)'
};

function renderEventsD3(eventsData, chartData, overlay, xScale, yScale, options = {}) {
    const { 
        clearExisting = true, 
        showLabels = true,
        showStructureBreaks = true,
        showRangeBreakAttempts = true,
        showMomentumShifts = true
    } = options;
    
    if (!eventsData || !eventsData.eventDetails) {
        return { count: 0, structureBreaks: 0, rangeBreakAttempts: 0, momentumShifts: 0 };
    }
    
    if (clearExisting) {
        overlay.selectAll('.events-group').remove();
        overlay.selectAll('.event-marker').remove();
        overlay.selectAll('.event-label').remove();
    }
    
    const eventsGroup = overlay.append('g').attr('class', 'events-group');
    const eventDetails = eventsData.eventDetails;
    let totalCount = 0;
    let structureBreakCount = 0;
    let rangeBreakAttemptCount = 0;
    let momentumShiftCount = 0;
    
    // Helper function to render a single event
    const renderEvent = (event, eventType) => {
        if (event.index < 0 || event.index >= chartData.x.length) return;
        
        const timestamp = new Date(chartData.x[event.index]);
        const x = xScale(timestamp);
        const price = event.price || chartData.close[event.index];
        const y = yScale(price);
        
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
            label = `RANGE BREAK ${eventSubtype === 'bullish' ? '↑' : '↓'}`;
            isBearish = eventSubtype === 'bearish';
        } else if (eventType === 'momentumShift') {
            color = EVENT_COLORS_D3[eventSubtype] || EVENT_COLORS_D3['to_neutral'];
            label = eventSubtype === 'to_bullish' ? 'Momentum Shift ↗ Bullish' :
                   eventSubtype === 'to_bearish' ? 'Momentum Shift ↘ Bearish' :
                   'Momentum Shift → Neutral';
            isBearish = eventSubtype === 'to_bearish';
        }
        
        // Adjust opacity based on confidence
        const confidence = event.confidence || 0.5;
        const isRecent = event.is_recent || event.isRecent || false;
        const baseOpacity = 0.6 + confidence * 0.4;
        const opacity = isRecent ? Math.min(1.0, baseOpacity + 0.2) : baseOpacity;
        
        // Apply opacity to color
        const rgbaMatch = color.match(/rgba\((\d+),\s*(\d+),\s*(\d+),\s*([\d.]+)\)/);
        if (rgbaMatch) {
            color = `rgba(${rgbaMatch[1]}, ${rgbaMatch[2]}, ${rgbaMatch[3]}, ${opacity})`;
        }
        
        // Calculate price range for marker sizing
        const priceRange = chartData.high && chartData.low && event.index < chartData.high.length
            ? (chartData.high[event.index] - chartData.low[event.index]) || (price * 0.01)
            : price * 0.01;
        
        // Draw vertical line marker
        eventsGroup.append('line')
            .attr('class', 'event-marker')
            .attr('x1', x)
            .attr('y1', yScale(price - priceRange * 0.3))
            .attr('x2', x)
            .attr('y2', yScale(price + priceRange * 0.3))
            .attr('stroke', color)
            .attr('stroke-width', 4)
            .style('pointer-events', 'none');
        
        // Draw symbol on top of line
        if (symbol === 'triangle-up') {
            eventsGroup.append('path')
                .attr('class', 'event-symbol')
                .attr('d', `M ${x} ${yScale(price + priceRange * 0.3) - 8} L ${x - 6} ${yScale(price + priceRange * 0.3) + 4} L ${x + 6} ${yScale(price + priceRange * 0.3) + 4} Z`)
                .attr('fill', color)
                .style('pointer-events', 'none');
        } else if (symbol === 'triangle-down') {
            eventsGroup.append('path')
                .attr('class', 'event-symbol')
                .attr('d', `M ${x} ${yScale(price - priceRange * 0.3) + 8} L ${x - 6} ${yScale(price - priceRange * 0.3) - 4} L ${x + 6} ${yScale(price - priceRange * 0.3) - 4} Z`)
                .attr('fill', color)
                .style('pointer-events', 'none');
        } else {
            eventsGroup.append('circle')
                .attr('class', 'event-symbol')
                .attr('cx', x)
                .attr('cy', y)
                .attr('r', 6)
                .attr('fill', color)
                .style('pointer-events', 'none');
        }
        
        if (showLabels && label) {
            const labelY = isBearish
                ? yScale(price - priceRange * 0.5)
                : yScale(price + priceRange * 0.5);
            
            eventsGroup.append('text')
                .attr('class', 'event-label')
                .attr('x', x)
                .attr('y', labelY)
                .attr('text-anchor', 'middle')
                .attr('fill', color)
                .attr('font-size', 10)
                .attr('font-weight', 'bold')
                .style('pointer-events', 'none')
                .text(label);
        }
    };
    
    // Render structure breaks
    if (showStructureBreaks && eventDetails.structureBreaks) {
        eventDetails.structureBreaks.forEach((event) => {
            renderEvent(event, 'structureBreak');
            totalCount++;
            structureBreakCount++;
        });
    }
    
    // Render range break attempts
    if (showRangeBreakAttempts && eventDetails.rangeBreakAttempts) {
        eventDetails.rangeBreakAttempts.forEach((event) => {
            renderEvent(event, 'rangeBreakAttempt');
            totalCount++;
            rangeBreakAttemptCount++;
        });
    }
    
    // Render momentum shifts
    if (showMomentumShifts && eventDetails.momentumShifts) {
        eventDetails.momentumShifts.forEach((event) => {
            renderEvent(event, 'momentumShift');
            totalCount++;
            momentumShiftCount++;
        });
    }
    
    return { 
        count: totalCount,
        structureBreaks: structureBreakCount,
        rangeBreakAttempts: rangeBreakAttemptCount,
        momentumShifts: momentumShiftCount
    };
}

if (typeof window !== 'undefined') {
    window.renderEventsD3 = renderEventsD3;
}

