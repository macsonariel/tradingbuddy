/**
 * Momentum Detection Rendering Module (D3.js Version)
 */
function renderMomentumD3(momentumData, chartData, overlay, xScale, yScale, options = {}) {
    const { clearExisting = true } = options;
    
    if (!momentumData || momentumData.length === 0) return { count: 0 };
    
    if (clearExisting) {
        overlay.selectAll('.momentum-group').remove();
        overlay.selectAll('.momentum-rect').remove();
    }
    
    const momentumGroup = overlay.append('g').attr('class', 'momentum-group');
    
    momentumData.forEach((mom) => {
        if (mom.index < 0 || mom.index >= chartData.x.length) return;
        
        const timestamp = new Date(chartData.x[mom.index]);
        const x = xScale(timestamp);
        const score = mom.score || 0;
        const direction = mom.direction || 'neutral';
        
        let color = 'rgba(156, 163, 175, 0.3)';
        if (direction === 'bullish') color = 'rgba(34, 197, 94, 0.3)';
        else if (direction === 'bearish') color = 'rgba(239, 68, 68, 0.3)';
        
        const height = Math.abs(score) * 20;
        const y = yScale(chartData.close[mom.index]) - (direction === 'bullish' ? height : 0);
        
        momentumGroup.append('rect')
            .attr('class', 'momentum-rect')
            .attr('x', x - 1)
            .attr('y', y)
            .attr('width', 2)
            .attr('height', height)
            .attr('fill', color)
            .style('pointer-events', 'none');
    });
    
    return { count: momentumData.length };
}

if (typeof window !== 'undefined') {
    window.renderMomentumD3 = renderMomentumD3;
}

