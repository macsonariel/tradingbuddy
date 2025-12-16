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
    const { clearExisting = true, showLabels = true } = options;
    
    if (!eventsData || !eventsData.events || eventsData.events.length === 0) {
        return { count: 0 };
    }
    
    if (clearExisting) {
        overlay.selectAll('.events-group').remove();
        overlay.selectAll('.event-marker').remove();
        overlay.selectAll('.event-label').remove();
    }
    
    const eventsGroup = overlay.append('g').attr('class', 'events-group');
    
    eventsData.events.forEach((event) => {
        if (event.index < 0 || event.index >= chartData.x.length) return;
        
        const timestamp = new Date(chartData.x[event.index]);
        const x = xScale(timestamp);
        const price = event.price || chartData.close[event.index];
        const y = yScale(price);
        
        const eventType = event.event_type || event.eventType;
        const eventSubtype = event.event_subtype || event.subtype;
        
        let color = '#9ca3af';
        let label = '';
        let symbol = 'circle';
        
        if (eventType === 'structureBreak') {
            if (eventSubtype === 'BOS') {
                color = EVENT_COLORS_D3['BOS'];
                label = 'BOS';
                symbol = 'triangle-up';
            } else if (eventSubtype === 'CHOCH') {
                color = EVENT_COLORS_D3['CHOCH'];
                label = 'CHOCH';
                symbol = 'triangle-down';
            }
        } else if (eventType === 'rangeBreakAttempt') {
            color = EVENT_COLORS_D3[eventSubtype] || EVENT_COLORS_D3['bullish'];
            label = `RANGE BREAK ${eventSubtype === 'bullish' ? '↑' : '↓'}`;
        } else if (eventType === 'momentumShift') {
            color = EVENT_COLORS_D3[eventSubtype] || EVENT_COLORS_D3['to_neutral'];
            label = eventSubtype === 'to_bullish' ? 'Momentum Shift ↗ Bullish' :
                   eventSubtype === 'to_bearish' ? 'Momentum Shift ↘ Bearish' :
                   'Momentum Shift → Neutral';
        }
        
        // Draw marker
        if (symbol === 'triangle-up') {
            eventsGroup.append('path')
                .attr('class', 'event-marker')
                .attr('d', `M ${x} ${y - 8} L ${x - 6} ${y + 4} L ${x + 6} ${y + 4} Z`)
                .attr('fill', color)
                .style('pointer-events', 'none');
        } else if (symbol === 'triangle-down') {
            eventsGroup.append('path')
                .attr('class', 'event-marker')
                .attr('d', `M ${x} ${y + 8} L ${x - 6} ${y - 4} L ${x + 6} ${y - 4} Z`)
                .attr('fill', color)
                .style('pointer-events', 'none');
        } else {
            eventsGroup.append('circle')
                .attr('class', 'event-marker')
                .attr('cx', x)
                .attr('cy', y)
                .attr('r', 6)
                .attr('fill', color)
                .style('pointer-events', 'none');
        }
        
        if (showLabels && label) {
            eventsGroup.append('text')
                .attr('class', 'event-label')
                .attr('x', x)
                .attr('y', y - 15)
                .attr('text-anchor', 'middle')
                .attr('fill', color)
                .attr('font-size', 9)
                .attr('font-weight', 'bold')
                .style('pointer-events', 'none')
                .text(label);
        }
    });
    
    return { count: eventsData.events.length };
}

if (typeof window !== 'undefined') {
    window.renderEventsD3 = renderEventsD3;
}

